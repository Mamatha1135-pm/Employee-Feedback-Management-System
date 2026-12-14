from django.contrib import admin
from .models import Ticket, TicketMessage, TicketStatusHistory


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('ticket_number', 'employee', 'subject', 'priority', 'assigned_to', 'status', 'due_date', 'created_date')
    search_fields = ('ticket_number', 'employee__email', 'subject', 'description')
    list_filter = ('status', 'priority', 'department', 'category', 'assigned_to', 'created_date')
    list_editable = ('priority', 'assigned_to', 'status')
    readonly_fields = ('ticket_number', 'created_date', 'updated_date', 'resolved_date', 'closed_date')


@admin.register(TicketMessage)
class TicketMessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'ticket', 'sender', 'created_date')
    search_fields = ('message', 'sender__email', 'ticket__ticket_number')


@admin.register(TicketStatusHistory)
class TicketStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ('ticket', 'old_status', 'new_status', 'changed_by', 'changed_date')
    list_filter = ('new_status', 'changed_date')
    search_fields = ('ticket__ticket_number', 'note')
