"""
Tests for board application.
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from .models import Member, Status, Ticket


class TicketModelTest(TestCase):
    """Test cases for Ticket model."""

    def setUp(self):
        self.status = Status.objects.create(name='Backlog', position=1)
        self.member = Member.objects.create(name='Test User')

    def test_ticket_creation(self):
        """Test creating a ticket."""
        ticket = Ticket.objects.create(
            title='Test Ticket',
            trello_id='test123',
            status=self.status,
            description='Test description',
            email='test@example.com',
            team_name='Engineering',
            client_name='Test Client'
        )

        self.assertEqual(ticket.title, 'Test Ticket')
        self.assertEqual(ticket.status.name, 'Backlog')
        self.assertEqual(ticket.email, 'test@example.com')

    def test_short_description(self):
        """Test short_description property."""
        long_desc = 'x' * 250
        ticket = Ticket.objects.create(
            title='Test',
            trello_id='test456',
            description=long_desc
        )

        self.assertEqual(len(ticket.short_description), 203)  # 200 + '...'
        self.assertTrue(ticket.short_description.endswith('...'))


class TicketListViewTest(TestCase):
    """Test cases for ticket listing view."""

    def setUp(self):
        self.client = Client()
        self.status = Status.objects.create(name='To-Do', position=1)

        # Create test tickets
        for i in range(30):
            Ticket.objects.create(
                title=f'Ticket {i}',
                trello_id=f'ticket{i}',
                status=self.status
            )

    def test_ticket_list_view(self):
        """Test ticket list view loads."""
        response = self.client.get(reverse('board:tickets'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'board/tickets.html')

    def test_pagination(self):
        """Test pagination shows 25 items per page."""
        response = self.client.get(reverse('board:tickets'))
        self.assertEqual(len(response.context['tickets']), 25)

    def test_search_filter(self):
        """Test search filtering."""
        Ticket.objects.create(
            title='Unique Search Term',
            trello_id='unique123',
            status=self.status
        )

        response = self.client.get(reverse('board:tickets'), {'search': 'Unique Search'})
        self.assertEqual(response.context['tickets'].paginator.count, 1)

    def test_status_filter(self):
        """Test status filtering."""
        response = self.client.get(reverse('board:tickets'), {'status': self.status.id})
        self.assertGreater(response.context['tickets'].paginator.count, 0)


class ImportCommandTest(TestCase):
    """Test cases for import management command."""

    def test_parse_description(self):
        """Test description parsing logic."""
        from board.management.commands.import_trello import Command

        cmd = Command()
        desc = """
        Email: test@example.com
        Team: Engineering Team
        Client: Acme Corporation
        Created: 2024-01-15

        This is the actual description.
        """

        parsed = cmd.parse_description(desc)

        self.assertEqual(parsed['email'], 'test@example.com')
        self.assertEqual(parsed['team_name'], 'Engineering Team')
        self.assertEqual(parsed['client_name'], 'Acme Corporation')
