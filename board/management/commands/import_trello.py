"""
Management command to import Trello board data from JSON export.

Usage:
    python manage.py import_trello --file=export.json
"""
import json
import re
from datetime import datetime
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from board.models import Member, Status, Ticket, Comment, Attachment


class Command(BaseCommand):
    help = 'Import Trello board data from JSON export file'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            type=str,
            required=True,
            help='Path to Trello JSON export file'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before import'
        )

    def handle(self, *args, **options):
        file_path = options['file']

        self.stdout.write(self.style.SUCCESS(f'Starting import from {file_path}...'))

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except FileNotFoundError:
            raise CommandError(f'File not found: {file_path}')
        except json.JSONDecodeError as e:
            raise CommandError(f'Invalid JSON file: {e}')

        # Clear existing data if requested
        if options['clear']:
            self.stdout.write('Clearing existing data...')
            Ticket.objects.all().delete()
            Member.objects.all().delete()
            Status.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('Existing data cleared'))

        # Import members
        self.stdout.write('Importing members...')
        members_map = {}
        for member_data in data.get('members', []):
            member, created = Member.objects.get_or_create(
                trello_id=member_data['id'],
                defaults={
                    'name': member_data.get('fullName', member_data.get('username', 'Unknown')),
                    'username': member_data.get('username', '')
                }
            )
            members_map[member_data['id']] = member
            if created:
                self.stdout.write(f'  Created member: {member.name}')

        # Import lists (statuses)
        self.stdout.write('Importing lists/statuses...')
        lists_map = {}
        for idx, list_data in enumerate(data.get('lists', [])):
            status, created = Status.objects.get_or_create(
                trello_id=list_data['id'],
                defaults={
                    'name': list_data['name'],
                    'position': idx
                }
            )
            lists_map[list_data['id']] = status
            if created:
                self.stdout.write(f'  Created status: {status.name}')

        # Import cards (tickets)
        self.stdout.write('Importing cards/tickets...')
        tickets_created = 0
        tickets_updated = 0

        for card_data in data.get('cards', []):
            # Skip archived cards if desired
            if card_data.get('closed', False):
                continue

            # Parse description to extract fields
            description = card_data.get('desc', '')
            parsed_data = self.parse_description(description)

            # Get or create ticket
            trello_id = card_data['id']
            defaults = {
                'title': card_data['name'],
                'description': description,
                'email': parsed_data.get('email'),
                'team_name': parsed_data.get('team_name'),
                'client_name': parsed_data.get('client_name'),
                'url': card_data.get('shortUrl', ''),
            }

            # Handle created date
            if 'dateLastActivity' in card_data:
                defaults['created_date'] = self.parse_date(card_data['dateLastActivity'])
            elif parsed_data.get('created_date'):
                defaults['created_date'] = parsed_data['created_date']

            # Handle due date
            if card_data.get('due'):
                defaults['due_date'] = self.parse_date(card_data['due'])

            # Get status
            if card_data.get('idList') in lists_map:
                defaults['status'] = lists_map[card_data['idList']]

            ticket, created = Ticket.objects.update_or_create(
                trello_id=trello_id,
                defaults=defaults
            )

            if created:
                tickets_created += 1
            else:
                tickets_updated += 1

            # Add members
            ticket.members.clear()
            for member_id in card_data.get('idMembers', []):
                if member_id in members_map:
                    ticket.members.add(members_map[member_id])

            # Count and import comments
            actions = card_data.get('actions', [])
            comment_actions = [a for a in actions if a.get('type') == 'commentCard']
            ticket.comments_count = len(comment_actions)

            # Import comments
            for action in comment_actions:
                comment_text = action.get('data', {}).get('text', '')
                comment_date = self.parse_date(action.get('date'))
                member_id = action.get('idMemberCreator')

                Comment.objects.get_or_create(
                    ticket=ticket,
                    created_date=comment_date,
                    defaults={
                        'text': comment_text,
                        'author': members_map.get(member_id)
                    }
                )

            # Count and import attachments
            attachments = card_data.get('attachments', [])
            ticket.attachments_count = len(attachments)

            for attachment_data in attachments:
                Attachment.objects.get_or_create(
                    ticket=ticket,
                    url=attachment_data['url'],
                    defaults={
                        'name': attachment_data.get('name', 'Unnamed'),
                        'file_type': attachment_data.get('mimeType', ''),
                        'created_date': self.parse_date(attachment_data.get('date', datetime.now().isoformat()))
                    }
                )

            ticket.save()

            self.stdout.write(f'  Processed: {ticket.title[:50]}...')

        self.stdout.write(self.style.SUCCESS(
            f'\nImport completed successfully!\n'
            f'  Members: {len(members_map)}\n'
            f'  Statuses: {len(lists_map)}\n'
            f'  Tickets created: {tickets_created}\n'
            f'  Tickets updated: {tickets_updated}'
        ))

    def parse_description(self, description):
        """
        Parse description field to extract email, team name, client name, etc.

        Expected format (flexible):
        Email: user@example.com
        Team: Engineering
        Client: Acme Corp
        Created: 2024-01-15
        """
        parsed = {}

        if not description:
            return parsed

        # Extract email
        email_pattern = r'(?:Email|E-mail|Contact):\s*([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
        email_match = re.search(email_pattern, description, re.IGNORECASE)
        if email_match:
            parsed['email'] = email_match.group(1)

        # Extract team name
        team_pattern = r'(?:Team|Department|Group):\s*([^\n\r]+)'
        team_match = re.search(team_pattern, description, re.IGNORECASE)
        if team_match:
            parsed['team_name'] = team_match.group(1).strip()

        # Extract client name
        client_pattern = r'(?:Client|Customer|Company):\s*([^\n\r]+)'
        client_match = re.search(client_pattern, description, re.IGNORECASE)
        if client_match:
            parsed['client_name'] = client_match.group(1).strip()

        # Extract created date
        date_pattern = r'(?:Created|Date|Requested):\s*(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})'
        date_match = re.search(date_pattern, description, re.IGNORECASE)
        if date_match:
            try:
                date_str = date_match.group(1)
                # Try different date formats
                for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y']:
                    try:
                        parsed['created_date'] = datetime.strptime(date_str, fmt)
                        parsed['created_date'] = timezone.make_aware(parsed['created_date'])
                        break
                    except ValueError:
                        continue
            except Exception:
                pass

        return parsed

    def parse_date(self, date_string):
        """Parse ISO date string to datetime object."""
        if not date_string:
            return timezone.now()

        try:
            # Handle ISO format with timezone
            if isinstance(date_string, str):
                # Remove microseconds if present
                date_string = re.sub(r'\.\d+', '', date_string)
                dt = datetime.fromisoformat(date_string.replace('Z', '+00:00'))
                if timezone.is_naive(dt):
                    dt = timezone.make_aware(dt)
                return dt
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'Failed to parse date {date_string}: {e}'))
            return timezone.now()

        return timezone.now()
