"""
Admin configuration for board app.
"""
from django.contrib import admin
from .models import Member, Status, Ticket, Comment, Attachment


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ['name', 'username', 'trello_id']
    search_fields = ['name', 'username']


@admin.register(Status)
class StatusAdmin(admin.ModelAdmin):
    list_display = ['name', 'position']
    list_editable = ['position']
    ordering = ['position', 'name']


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    readonly_fields = ['author', 'text', 'created_date']


class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 0
    readonly_fields = ['name', 'url', 'file_type', 'created_date']


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ['title', 'status', 'created_date', 'email', 'team_name', 'client_name']
    list_filter = ['status', 'created_date', 'team_name']
    search_fields = ['title', 'description', 'email', 'client_name']
    filter_horizontal = ['members']
    readonly_fields = ['trello_id', 'created_date', 'updated_date', 'imported_at']
    inlines = [CommentInline, AttachmentInline]

    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'trello_id', 'status', 'members', 'url')
        }),
        ('Dates', {
            'fields': ('created_date', 'updated_date', 'due_date', 'imported_at')
        }),
        ('Content', {
            'fields': ('description',)
        }),
        ('Parsed Fields', {
            'fields': ('email', 'team_name', 'client_name')
        }),
        ('Metadata', {
            'fields': ('comments_count', 'attachments_count')
        }),
    )


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['ticket', 'author', 'created_date']
    list_filter = ['created_date', 'author']
    search_fields = ['text', 'ticket__title']


@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'ticket', 'file_type', 'created_date']
    list_filter = ['file_type', 'created_date']
    search_fields = ['name', 'ticket__title']
