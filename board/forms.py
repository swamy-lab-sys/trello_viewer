"""
Forms for filtering and searching tickets.
"""
from django import forms
from .models import Status, Member


class JSONUploadForm(forms.Form):
    """Form for uploading Trello JSON export."""

    json_file = forms.FileField(
        label='Trello JSON Export File',
        help_text='Upload your Trello board JSON export file',
        widget=forms.FileInput(attrs={
            'accept': '.json',
            'class': 'block w-full text-sm text-gray-900 border border-gray-300 rounded-lg cursor-pointer bg-gray-50 focus:outline-none'
        })
    )

    clear_existing_data = forms.BooleanField(
        required=False,
        initial=True,
        label='Clear existing data before import',
        help_text='This will remove all current tickets and import fresh data',
        widget=forms.CheckboxInput(attrs={
            'class': 'w-4 h-4 text-blue-600 bg-gray-100 border-gray-300 rounded focus:ring-blue-500'
        })
    )


class TicketFilterForm(forms.Form):
    """Form for filtering tickets with search and filters."""

    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
            'placeholder': 'Search title or description...'
        })
    )

    status = forms.ModelChoiceField(
        queryset=Status.objects.all(),
        required=False,
        empty_label='All Statuses',
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500'
        })
    )

    member = forms.ModelChoiceField(
        queryset=Member.objects.all(),
        required=False,
        empty_label='All Members',
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500'
        })
    )

    created_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
            'type': 'date'
        })
    )

    created_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
            'type': 'date'
        })
    )

    team_name = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
            'placeholder': 'Filter by team name...'
        })
    )

    client_name = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
            'placeholder': 'Filter by client name...'
        })
    )
