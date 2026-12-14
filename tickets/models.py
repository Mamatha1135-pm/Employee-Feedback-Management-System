from django.db import models
from django.conf import settings


class Ticket(models.Model):
    STATUS_CHOICES = [
        ('Open', 'Open'),
        ('In Progress', 'In Progress'),
        ('Awaiting Employee', 'Awaiting Employee'),
        ('Resolved', 'Resolved'),
        ('Closed', 'Closed'),
        ('Reopened', 'Reopened'),
    ]
    PRIORITY_CHOICES = [
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
        ('Urgent', 'Urgent'),
    ]

    ticket_number = models.CharField(max_length=20, unique=True, null=True, blank=True)
    employee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tickets')
    feedback = models.ForeignKey('feedback.Feedback', on_delete=models.SET_NULL, null=True, blank=True)
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tickets')
    department = models.ForeignKey('departments.Department', on_delete=models.SET_NULL, null=True, blank=True)
    category = models.ForeignKey('feedback.FeedbackCategory', on_delete=models.SET_NULL, null=True, blank=True)
    subject = models.CharField(max_length=200)
    description = models.TextField()
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='Medium')
    due_date = models.DateField(null=True, blank=True)
    attachment = models.FileField(upload_to='ticket_attachments/', null=True, blank=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='Open')
    resolution_details = models.TextField(blank=True)
    resolved_date = models.DateTimeField(null=True, blank=True)
    closed_date = models.DateTimeField(null=True, blank=True)
    employee_confirmed_resolution = models.BooleanField(default=False)
    reopen_reason = models.TextField(blank=True)
    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        creating = self.pk is None
        super().save(*args, **kwargs)
        if not self.ticket_number:
            self.ticket_number = f'TKT-{self.pk:05d}'
            super().save(update_fields=['ticket_number'])
        if creating:
            TicketStatusHistory.objects.create(
                ticket=self, changed_by=self.employee,
                old_status='', new_status=self.status,
                note='Ticket created'
            )

    def __str__(self):
        return f'{self.ticket_number or self.pk} - {self.subject}'


class TicketMessage(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    message = models.TextField()
    created_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Message for {self.ticket.ticket_number or self.ticket_id}'


class TicketStatusHistory(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='status_history')
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    old_status = models.CharField(max_length=30, blank=True)
    new_status = models.CharField(max_length=30)
    note = models.TextField(blank=True)
    changed_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-changed_date']

    def __str__(self):
        return f'{self.ticket} - {self.new_status}'
