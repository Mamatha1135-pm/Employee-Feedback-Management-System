from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.shortcuts import render
from django.http import HttpResponseForbidden
from django.utils import timezone
from django.db.models import Avg, F, ExpressionWrapper, DurationField
from feedback.models import Feedback, VoiceFeedback
from tickets.models import Ticket
from datetime import datetime
import csv
from django.http import HttpResponse


@login_required
def dashboard(request):
    user = request.user

    if user.user_type not in ['Admin', 'Manager_HR']:
        return HttpResponseForbidden(
            'You are not authorized to view analytics.'
        )

    feedback_qs = Feedback.objects.all()
    ticket_qs = Ticket.objects.all()

    if user.user_type == 'Manager_HR':
        feedback_qs = feedback_qs.filter(
            department=user.department
        )
        ticket_qs = ticket_qs.filter(
            assigned_to=user
        )

    # Feedback counts
    text_feedback_count = feedback_qs.filter(
        input_type='Text'
    ).count()

    voice_feedback_count = feedback_qs.filter(
        input_type='Voice'
    ).count()

    # Sentiment counts
    sentiment_counts = list(
        feedback_qs.values('sentiment')
        .annotate(total=Count('id'))
        .order_by('sentiment')
    )

    # Ticket status counts
    ticket_status_counts = list(
        ticket_qs.values('status')
        .annotate(total=Count('id'))
        .order_by('status')
    )

    # Overdue tickets
    overdue_ticket_count = ticket_qs.filter(
        due_date__lt=timezone.localdate()
    ).exclude(
        status__in=['Resolved', 'Closed']
    ).count()


    # Average ticket resolution time
    resolved_tickets = ticket_qs.filter(
        resolved_date__isnull=False
    )

    average_duration = resolved_tickets.aggregate(
        average=Avg(
            ExpressionWrapper(
                F('resolved_date') - F('created_date'),
                output_field=DurationField()
            )
        )
    )['average']

    if average_duration:
        average_resolution_days = round(
            average_duration.total_seconds() / 86400,
            1
        )
    else:
        average_resolution_days = 0

    # Department feedback counts
    department_feedback = list(
        feedback_qs.values(
            'department__department_name'
        )
        .annotate(total=Count('id'))
        .order_by('department__department_name')
    )

    # Category-wise sentiment
    category_sentiment = list(
        feedback_qs.values(
            'category__category_name',
            'sentiment'
        )
        .annotate(total=Count('id'))
        .order_by(
            'category__category_name',
            'sentiment'
        )
    )

    # Monthly feedback trends
    selected_month = request.GET.get('month', '')

    monthly_queryset = feedback_qs

    if selected_month:
        try:
            selected_date = datetime.strptime(
                selected_month,
                '%Y-%m'
            )

            monthly_queryset = monthly_queryset.filter(
                submitted_date__year=selected_date.year,
                submitted_date__month=selected_date.month
            )
        except ValueError:
            selected_month = ''

    selected_month_feedback_count = monthly_queryset.count()
    
    monthly_feedback = list(
        monthly_queryset.annotate(
            month=TruncMonth('submitted_date')
        )
        .values('month')
        .annotate(total=Count('id'))
        .order_by('month')
    )



    # Monthly sentiment trends
    monthly_sentiment = list(
        feedback_qs.annotate(
            month=TruncMonth('submitted_date')
        )
        .values('month', 'sentiment')
        .annotate(total=Count('id'))
        .order_by('month', 'sentiment')
    )


    
    # Frequently reported categories
    frequent_categories = list(
        feedback_qs.values(
            'category__category_name'
        )
        .annotate(total=Count('id'))
        .order_by('-total')[:5]
    )

    # Voice transcription status
    voice_status_counts = list(
        VoiceFeedback.objects.filter(
            feedback__in=feedback_qs
        )
        .values('transcription_status')
        .annotate(total=Count('id'))
        .order_by('transcription_status')
    )

    context = {
        'feedback_total': feedback_qs.count(),
        'ticket_total': ticket_qs.count(),

        'text_feedback_count': text_feedback_count,
        'voice_feedback_count': voice_feedback_count,

        'positive_count': feedback_qs.filter(
            sentiment='Positive'
        ).count(),

        'negative_count': feedback_qs.filter(
            sentiment='Negative'
        ).count(),

        'neutral_count': feedback_qs.filter(
            sentiment='Neutral'
        ).count(),

        'pending_count': feedback_qs.filter(
            sentiment='Pending'
        ).count(),

        'open_ticket_count': ticket_qs.exclude(
            status__in=['Resolved', 'Closed']
        ).count(),

        'resolved_ticket_count': ticket_qs.filter(
            status='Resolved'
        ).count(),

        'overdue_ticket_count': overdue_ticket_count,
        'average_resolution_days': average_resolution_days,

        'sentiment_counts': sentiment_counts,
        'ticket_status_counts': ticket_status_counts,
        'department_feedback': department_feedback,
        'category_sentiment': category_sentiment,
        'monthly_feedback': monthly_feedback,
        'frequent_categories': frequent_categories,
        'voice_status_counts': voice_status_counts,
        'selected_month': selected_month,
        'monthly_sentiment': monthly_sentiment,
        'selected_month_feedback_count': selected_month_feedback_count,
       
    }

    return render(
        request,
        'analytics/dashboard.html',
        context
    )

@login_required
def export_feedback_csv(request):
    if request.user.user_type not in ['Admin', 'Manager_HR']:
        return HttpResponseForbidden('You are not authorized.')

    feedback_qs = Feedback.objects.all().select_related(
        'employee', 'department', 'category'
    )

    if request.user.user_type == 'Manager_HR':
        feedback_qs = feedback_qs.filter(
            department=request.user.department
        )

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="feedback_report.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'ID', 'Title', 'Employee', 'Department', 'Category',
        'Input Type', 'Sentiment', 'Sentiment Score',
        'Status', 'Submitted Date'
    ])

    for feedback in feedback_qs:
        employee_name = (
            'Anonymous' if feedback.is_anonymous
            else feedback.employee.name
        )

        writer.writerow([
            feedback.id,
            feedback.title,
            employee_name,
            feedback.department,
            feedback.category,
            feedback.input_type,
            feedback.sentiment,
            feedback.sentiment_score,
            feedback.status,
            feedback.submitted_date,
        ])

    return response


@login_required
def export_sentiment_csv(request):
    if request.user.user_type not in ['Admin', 'Manager_HR']:
        return HttpResponseForbidden('You are not authorized.')

    feedback_qs = Feedback.objects.all().select_related(
        'department', 'category'
    )

    if request.user.user_type == 'Manager_HR':
        feedback_qs = feedback_qs.filter(
            department=request.user.department
        )

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="sentiment_report.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'ID', 'Department', 'Category',
        'Sentiment', 'Sentiment Score', 'Submitted Date'
    ])

    for feedback in feedback_qs:
        writer.writerow([
            feedback.id,
            feedback.department,
            feedback.category,
            feedback.sentiment,
            feedback.sentiment_score,
            feedback.submitted_date,
        ])

    return response


@login_required
def export_tickets_csv(request):
    if request.user.user_type not in ['Admin', 'Manager_HR']:
        return HttpResponseForbidden('You are not authorized.')

    ticket_qs = Ticket.objects.all().select_related(
        'employee', 'department', 'category', 'feedback'
    )

    if request.user.user_type == 'Manager_HR':
        ticket_qs = ticket_qs.filter(assigned_to=request.user)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="ticket_report.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Ticket Number', 'Subject', 'Employee', 'Department',
        'Category', 'Priority', 'Status', 'Due Date',
        'Created Date', 'Resolved Date'
    ])

    for ticket in ticket_qs:
        employee_name = (
            'Anonymous'
            if request.user.user_type == 'Manager_HR'
            and ticket.feedback
            and ticket.feedback.is_anonymous
            else ticket.employee.name
        )

        writer.writerow([
            ticket.ticket_number,
            ticket.subject,
            employee_name,
            ticket.department,
            ticket.category,
            ticket.priority,
            ticket.status,
            ticket.due_date,
            ticket.created_date,
            ticket.resolved_date,
        ])

    return response