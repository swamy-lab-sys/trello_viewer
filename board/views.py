"""
Views for ticket listing with search, filters, and pagination.
"""
from django.shortcuts import render, redirect
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q, Count
from django.contrib import messages
from .models import Ticket, Status, Member
from .forms import TicketFilterForm, JSONUploadForm


def ticket_list(request):
    """
    Main view for listing tickets with search, filters, and pagination.
    """
    # Get all tickets
    tickets = Ticket.objects.all().select_related('status').prefetch_related('members')

    # Check for dashboard filter (clicked on status card)
    dashboard_filter = request.GET.get('dashboard_status')

    # Initialize filter form
    form = TicketFilterForm(request.GET or None)

    # Apply dashboard filter first
    if dashboard_filter:
        if dashboard_filter == 'todo':
            tickets = tickets.filter(status__name='To-Do')
        elif dashboard_filter == 'dev_in_progress':
            tickets = tickets.filter(status__name='Development - In Progress')
        elif dashboard_filter == 'dev_completed':
            tickets = tickets.filter(status__name='Development Completed')
        elif dashboard_filter == 'qa_in_progress':
            tickets = tickets.filter(status__name__in=['QA - In Progress', 'QA Inprogress'])
        elif dashboard_filter == 'qa_completed':
            tickets = tickets.filter(status__name='QA Completed')
        elif dashboard_filter == 'uat':
            tickets = tickets.filter(status__name='UAT')
        elif dashboard_filter == 'prod_to_move':
            tickets = tickets.filter(status__name='Production to Move')
        elif dashboard_filter == 'completed':
            tickets = tickets.filter(status__name='Completed')

    # Apply filters
    if form.is_valid():
        # Search in title and description
        search = form.cleaned_data.get('search')
        if search:
            tickets = tickets.filter(
                Q(title__icontains=search) | Q(description__icontains=search)
            )

        # Filter by status
        status = form.cleaned_data.get('status')
        if status:
            tickets = tickets.filter(status=status)

        # Filter by member
        member = form.cleaned_data.get('member')
        if member:
            tickets = tickets.filter(members=member)

        # Filter by created date range
        created_from = form.cleaned_data.get('created_from')
        if created_from:
            tickets = tickets.filter(created_date__gte=created_from)

        created_to = form.cleaned_data.get('created_to')
        if created_to:
            # Include the entire day
            from datetime import datetime, time
            created_to_end = datetime.combine(created_to, time.max)
            tickets = tickets.filter(created_date__lte=created_to_end)

        # Filter by team name
        team_name = form.cleaned_data.get('team_name')
        if team_name:
            tickets = tickets.filter(team_name__icontains=team_name)

        # Filter by client name
        client_name = form.cleaned_data.get('client_name')
        if client_name:
            tickets = tickets.filter(client_name__icontains=client_name)

    # Get statistics
    total_tickets = tickets.count()

    # Pagination - 25 items per page
    paginator = Paginator(tickets, 25)
    page = request.GET.get('page', 1)

    try:
        tickets_page = paginator.page(page)
    except PageNotAnInteger:
        tickets_page = paginator.page(1)
    except EmptyPage:
        tickets_page = paginator.page(paginator.num_pages)

    # Get all statuses and members for stats
    status_counts = Ticket.objects.values('status__name').annotate(count=Count('id')).order_by('-count')
    member_counts = Member.objects.annotate(ticket_count=Count('tickets')).order_by('-ticket_count')

    # Get specific status counts for dashboard
    dashboard_stats = {
        'todo': Ticket.objects.filter(status__name='To-Do').count(),
        'dev_in_progress': Ticket.objects.filter(status__name='Development - In Progress').count(),
        'dev_completed': Ticket.objects.filter(status__name='Development Completed').count(),
        'qa_in_progress': Ticket.objects.filter(status__name__in=['QA - In Progress', 'QA Inprogress']).count(),
        'qa_completed': Ticket.objects.filter(status__name='QA Completed').count(),
        'uat': Ticket.objects.filter(status__name='UAT').count(),
        'prod_to_move': Ticket.objects.filter(status__name='Production to Move').count(),
        'completed': Ticket.objects.filter(status__name='Completed').count(),
    }

    context = {
        'tickets': tickets_page,
        'form': form,
        'total_tickets': total_tickets,
        'status_counts': status_counts,
        'member_counts': member_counts,
        'dashboard_stats': dashboard_stats,
        'has_filters': any([
            form.cleaned_data.get('search'),
            form.cleaned_data.get('status'),
            form.cleaned_data.get('member'),
            form.cleaned_data.get('created_from'),
            form.cleaned_data.get('created_to'),
            form.cleaned_data.get('team_name'),
            form.cleaned_data.get('client_name'),
        ]) if form.is_valid() else False
    }

    return render(request, 'board/tickets.html', context)


def ticket_detail(request, ticket_id):
    """
    Detail view for a single ticket.
    """
    from django.shortcuts import get_object_or_404

    ticket = get_object_or_404(
        Ticket.objects.select_related('status').prefetch_related(
            'members', 'comments__author', 'attachments'
        ),
        pk=ticket_id
    )

    context = {
        'ticket': ticket,
    }

    return render(request, 'board/ticket_detail.html', context)


def upload_json(request):
    """
    View for uploading and importing Trello JSON file.
    """
    if request.method == 'POST':
        form = JSONUploadForm(request.POST, request.FILES)
        if form.is_valid():
            json_file = request.FILES['json_file']
            clear_data = form.cleaned_data.get('clear_existing_data', False)

            try:
                # Save uploaded file temporarily
                import tempfile
                import os
                import json
                from django.core.management import call_command

                # Read and validate JSON
                content = json_file.read()
                json_data = json.loads(content)

                # Save to temporary file
                with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as temp_file:
                    json.dump(json_data, temp_file)
                    temp_file_path = temp_file.name

                try:
                    # Call import command
                    if clear_data:
                        call_command('import_trello', file=temp_file_path, clear=True)
                        messages.success(request, f'Successfully imported {json_data.get("name", "Trello board")} data! Old data cleared.')
                    else:
                        call_command('import_trello', file=temp_file_path)
                        messages.success(request, f'Successfully imported {json_data.get("name", "Trello board")} data!')
                finally:
                    # Clean up temporary file
                    os.unlink(temp_file_path)

                return redirect('board:tickets')

            except json.JSONDecodeError:
                messages.error(request, 'Invalid JSON file. Please upload a valid Trello export.')
            except Exception as e:
                messages.error(request, f'Error importing data: {str(e)}')
    else:
        form = JSONUploadForm()

    context = {
        'form': form,
        'total_tickets': Ticket.objects.count(),
        'total_members': Member.objects.count(),
        'total_statuses': Status.objects.count(),
    }

    return render(request, 'board/upload.html', context)
