"""
Management command to scrape Trello board data using HTML scraping with cookie.

Usage:
    python manage.py scrape_trello --cookie="YOUR_TRELLO_COOKIE"
    python manage.py scrape_trello --cookie="YOUR_TRELLO_COOKIE" --board-url="https://trello.com/b/xxxxx/board-name"
"""
import re
import requests
from datetime import datetime
from bs4 import BeautifulSoup
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from board.models import Member, Status, Ticket


class Command(BaseCommand):
    help = 'Scrape Trello board data using HTML scraping with authentication cookie'

    def add_arguments(self, parser):
        parser.add_argument(
            '--cookie',
            type=str,
            required=True,
            help='Trello authentication cookie value'
        )
        parser.add_argument(
            '--board-url',
            type=str,
            default='https://trello.com/b/engineering-requests',
            help='URL of the Trello board to scrape'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before import'
        )

    def handle(self, *args, **options):
        cookie = options['cookie']
        board_url = options['board_url']

        self.stdout.write(self.style.SUCCESS(f'Starting scrape from {board_url}...'))

        # Clear existing data if requested
        if options['clear']:
            self.stdout.write('Clearing existing data...')
            Ticket.objects.all().delete()
            Member.objects.all().delete()
            Status.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('Existing data cleared'))

        # Setup session with cookie
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Cookie': cookie
        })

        try:
            # Fetch the board page
            self.stdout.write('Fetching board page...')
            response = session.get(board_url)
            response.raise_for_status()

            if 'login' in response.url.lower():
                raise CommandError('Authentication failed. Cookie may be invalid or expired.')

            soup = BeautifulSoup(response.text, 'html.parser')

            # Try to extract JSON data from script tags (Trello often embeds data)
            board_data = self.extract_board_data_from_scripts(soup)

            if board_data:
                self.stdout.write(self.style.SUCCESS('Found embedded board data!'))
                self.process_board_data(board_data)
            else:
                # Fallback to HTML parsing
                self.stdout.write('Using HTML parsing fallback...')
                self.parse_html_board(soup)

            self.stdout.write(self.style.SUCCESS('Scraping completed successfully!'))

        except requests.RequestException as e:
            raise CommandError(f'Failed to fetch board: {e}')
        except Exception as e:
            raise CommandError(f'Scraping error: {e}')

    def extract_board_data_from_scripts(self, soup):
        """
        Extract board data from embedded JavaScript/JSON in the page.
        Trello often includes board data in script tags.
        """
        scripts = soup.find_all('script')

        for script in scripts:
            if script.string and 'boardData' in script.string or 'cardsData' in script.string:
                # Try to extract JSON data
                script_content = script.string

                # Look for patterns like: var boardData = {...}
                patterns = [
                    r'var\s+boardData\s*=\s*(\{.*?\});',
                    r'window\.INITIAL_DATA\s*=\s*(\{.*?\});',
                    r'"cards"\s*:\s*\[(.*?)\]',
                ]

                for pattern in patterns:
                    match = re.search(pattern, script_content, re.DOTALL)
                    if match:
                        try:
                            import json
                            data = json.loads(match.group(1))
                            return data
                        except:
                            continue

        return None

    def process_board_data(self, board_data):
        """Process extracted board data (similar to JSON import)."""
        # Import lists
        lists_map = {}
        for idx, list_data in enumerate(board_data.get('lists', [])):
            status, created = Status.objects.get_or_create(
                name=list_data.get('name', f'List {idx}'),
                defaults={'position': idx}
            )
            lists_map[list_data.get('id', idx)] = status
            if created:
                self.stdout.write(f'  Created status: {status.name}')

        # Import cards
        cards = board_data.get('cards', [])
        for card in cards:
            if card.get('closed'):
                continue

            title = card.get('name', 'Untitled')
            description = card.get('desc', '')
            parsed_data = self.parse_description(description)

            ticket, created = Ticket.objects.update_or_create(
                trello_id=card.get('id', f'scraped-{hash(title)}'),
                defaults={
                    'title': title,
                    'description': description,
                    'email': parsed_data.get('email'),
                    'team_name': parsed_data.get('team_name'),
                    'client_name': parsed_data.get('client_name'),
                    'status': lists_map.get(card.get('idList')),
                    'url': card.get('shortUrl', ''),
                }
            )

            if created:
                self.stdout.write(f'  Created ticket: {title[:50]}...')

    def parse_html_board(self, soup):
        """
        Fallback HTML parsing if embedded data not found.
        This is a best-effort approach as Trello's HTML structure may change.
        """
        self.stdout.write('Parsing HTML structure...')

        # Try to find lists/columns
        lists = soup.find_all('div', class_=re.compile(r'list|js-list'))

        if not lists:
            # Try alternative selectors
            lists = soup.find_all(['div', 'section'], attrs={'data-testid': re.compile(r'list')})

        status_position = 0
        for list_elem in lists:
            # Extract list name
            list_name_elem = list_elem.find(['h2', 'h3', 'div'], class_=re.compile(r'list-header|list-name'))
            if list_name_elem:
                list_name = list_name_elem.get_text(strip=True)
            else:
                list_name = f'List {status_position}'

            status, _ = Status.objects.get_or_create(
                name=list_name,
                defaults={'position': status_position}
            )
            status_position += 1

            # Find cards in this list
            cards = list_elem.find_all(['div', 'a'], class_=re.compile(r'list-card|card'))

            for card in cards:
                # Extract card title
                title_elem = card.find(['div', 'span'], class_=re.compile(r'card-name|list-card-title'))
                if title_elem:
                    title = title_elem.get_text(strip=True)
                else:
                    title = card.get_text(strip=True)[:100]

                if not title:
                    continue

                # Try to get card URL
                card_url = ''
                if card.name == 'a' and card.get('href'):
                    card_url = 'https://trello.com' + card['href']

                # Create ticket
                ticket, created = Ticket.objects.update_or_create(
                    trello_id=f'scraped-{hash(title + list_name)}',
                    defaults={
                        'title': title,
                        'status': status,
                        'url': card_url,
                    }
                )

                if created:
                    self.stdout.write(f'  Created ticket: {title[:50]}...')

        self.stdout.write(self.style.SUCCESS(f'Parsed {status_position} lists'))

    def parse_description(self, description):
        """
        Parse description field to extract email, team name, client name, etc.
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

        return parsed
