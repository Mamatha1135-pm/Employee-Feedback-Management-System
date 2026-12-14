from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import render
from django.http import HttpResponseForbidden
from feedback.models import Feedback
from tickets.models import Ticket

@login_required
def dashboard(request):
    user = request.user
    if user.user_type not in ['Admin', 'Manager_HR']:
        return HttpResponseForbidden('You are not authorized to view analytics.')

    feedback_qs = Feedback.objects.all()
    ticket_qs = Ticket.objects.all()
    if user.user_type == 'Manager_HR':
        feedback_qs = feedback_qs.filter(department=user.department)
        ticket_qs = ticket_qs.filter(assigned_to=user)

    sentiment_counts = list(feedback_qs.values('sentiment').annotate(total=Count('id')).order_by('sentiment'))
    ticket_status_counts = list(ticket_qs.values('status').annotate(total=Count('id')).order_by('status'))
    department_feedback = list(feedback_qs.values('department__department_name').annotate(total=Count('id')).order_by('department__department_name'))

    context = {
        'feedback_total': feedback_qs.count(),
        'ticket_total': ticket_qs.count(),
        'positive_count': feedback_qs.filter(sentiment='Positive').count(),
        'negative_count': feedback_qs.filter(sentiment='Negative').count(),
        'neutral_count': feedback_qs.filter(sentiment='Neutral').count(),
        'open_ticket_count': ticket_qs.exclude(status__in=['Resolved', 'Closed']).count(),
        'resolved_ticket_count': ticket_qs.filter(status='Resolved').count(),
        'sentiment_counts': sentiment_counts,
        'ticket_status_counts': ticket_status_counts,
        'department_feedback': department_feedback,
    }
    return render(request, 'analytics/dashboard.html', context)
