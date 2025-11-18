"""
Models for Trello ticket listing system.
"""
from django.db import models
from django.utils import timezone


class Member(models.Model):
    """Trello board member."""
    name = models.CharField(max_length=255, unique=True)
    trello_id = models.CharField(max_length=255, blank=True, null=True)
    username = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']


class Status(models.Model):
    """Trello list/status (Backlog, To-Do, In Progress, etc.)."""
    name = models.CharField(max_length=255, unique=True)
    trello_id = models.CharField(max_length=255, blank=True, null=True)
    position = models.IntegerField(default=0)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['position', 'name']
        verbose_name_plural = 'Statuses'


class Ticket(models.Model):
    """Trello card/ticket."""
    # Basic fields
    title = models.CharField(max_length=500)
    trello_id = models.CharField(max_length=255, unique=True)

    # Status and assignment
    status = models.ForeignKey(
        Status,
        on_delete=models.SET_NULL,
        null=True,
        related_name='tickets'
    )
    members = models.ManyToManyField(Member, related_name='tickets', blank=True)

    # Dates
    created_date = models.DateTimeField(default=timezone.now)
    updated_date = models.DateTimeField(auto_now=True)
    due_date = models.DateTimeField(blank=True, null=True)

    # Description and parsed fields
    description = models.TextField(blank=True)
    email = models.EmailField(blank=True, null=True)
    team_name = models.CharField(max_length=255, blank=True, null=True)
    client_name = models.CharField(max_length=255, blank=True, null=True)

    # Additional fields
    comments_count = models.IntegerField(default=0)
    attachments_count = models.IntegerField(default=0)
    url = models.URLField(blank=True, null=True)

    # Metadata
    imported_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    @property
    def short_description(self):
        """Return truncated description."""
        if len(self.description) > 200:
            return self.description[:200] + '...'
        return self.description

    def parse_structured_description(self):
        """Parse structured description fields."""
        import re
        desc = self.description
        fields = {}

        # Parse all possible fields
        patterns = {
            'timestamp': r'####\s*Timestamp:\s*`([^`]+)`',
            'email': r'####\s*Email\s*address:\s*`([^`]+)`',
            'team_name': r'####\s*Team\s*name:\s*`([^`]+)`',
            'client_name': r'####\s*Client\s*name:\s*`([^`]+)`',
            'type_of_request': r'####\s*Type\s*of\s*request:\s*`([^`]+)`',
            'severity': r'####\s*Severity.*?:\s*`([^`]+)`',
            'title': r'####\s*Title:\s*`([^`]+)`',
            'description': r'####\s*Description:\s*```([^`]+)```',
            'steps': r'####\s*Steps.*?:\s*`([^`]+)`',
            'requirement': r'####\s*Requirement.*?:\s*`([^`]+)`',
            'approved_by': r'####\s*Request\s*approved\s*by:\s*`([^`]+)`',
            'request_date': r'####\s*Request\s*date:\s*`([^`]+)`',
        }

        for key, pattern in patterns.items():
            match = re.search(pattern, desc, re.IGNORECASE | re.MULTILINE)
            if match:
                fields[key] = match.group(1).strip()

        return fields

    class Meta:
        ordering = ['-created_date']
        indexes = [
            models.Index(fields=['created_date']),
            models.Index(fields=['title']),
            models.Index(fields=['trello_id']),
        ]


class Comment(models.Model):
    """Trello card comment."""
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name='comments'
    )
    author = models.ForeignKey(
        Member,
        on_delete=models.SET_NULL,
        null=True,
        related_name='comments'
    )
    text = models.TextField()
    created_date = models.DateTimeField()

    def __str__(self):
        return f"Comment on {self.ticket.title}"

    class Meta:
        ordering = ['created_date']


class Attachment(models.Model):
    """Trello card attachment."""
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name='attachments'
    )
    name = models.CharField(max_length=500)
    url = models.URLField()
    file_type = models.CharField(max_length=100, blank=True)
    created_date = models.DateTimeField()

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['created_date']
