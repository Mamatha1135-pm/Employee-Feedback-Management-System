from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from textblob import TextBlob
from .models import FeedbackCategory, Feedback, VoiceFeedback, SentimentResult, FeedbackReview, FeedbackResponse
from notifications.models import Notification
from django.contrib.auth import get_user_model


def analyze_feedback(feedback):
    result = TextBlob(feedback.feedback_text).sentiment
    polarity = float(result.polarity)
    label = 'Positive' if polarity > 0 else 'Negative' if polarity < 0 else 'Neutral'
    feedback.sentiment = label
    feedback.sentiment_score = polarity
    feedback.save(update_fields=['sentiment', 'sentiment_score', 'updated_date'])
    SentimentResult.objects.create(feedback=feedback, label=label, score=polarity, analysis_method='TextBlob')
    return label


@login_required
def submit_feedback(request):
    if request.user.user_type != 'Employee':
        return HttpResponseForbidden('Only employees can submit feedback.')
    categories = FeedbackCategory.objects.filter(status=True)
    if request.method == 'POST':
        category_id = request.POST.get('category')
        feedback_text = request.POST.get('feedback_text', '').strip()
        title = request.POST.get('title', '').strip() or 'Employee Feedback'
        input_type = request.POST.get('input_type', 'Text')
        anonymous = request.POST.get('is_anonymous') == 'on'
        if not category_id or not feedback_text:
            messages.error(request, 'Select a category and provide feedback or a voice transcription.')
        else:
            category = get_object_or_404(FeedbackCategory, id=category_id, status=True)
            feedback = Feedback.objects.create(employee=request.user, category=category, department=request.user.department,
                title=title, feedback_text=feedback_text, input_type=input_type, is_anonymous=anonymous)
            analyze_feedback(feedback)
            if input_type == 'Voice':
                voice = VoiceFeedback.objects.create(feedback=feedback, transcription_text=feedback_text,
                    transcription_status='Completed', duration_seconds=int(request.POST.get('duration_seconds') or 0))
                if request.FILES.get('audio_file'):
                    voice.audio_file = request.FILES['audio_file']
                    voice.save()
            messages.success(request, 'Feedback submitted and sentiment analyzed successfully.')
            return redirect('feedback_history')
    return render(request, 'feedback/submit_feedback.html', {'categories': categories})


@login_required
def feedback_history(request):
    if request.user.user_type != 'Employee':
        return HttpResponseForbidden('Only employees can view this page.')
    feedbacks = Feedback.objects.filter(employee=request.user).order_by('-submitted_date')
    status_filter = request.GET.get('status')
    if status_filter:
        feedbacks = feedbacks.filter(status=status_filter)
    return render(request, 'feedback/feedback_history.html', {'feedbacks': feedbacks})


@login_required
def manager_feedback(request):
    if request.user.user_type != 'Manager_HR':
        return HttpResponseForbidden('Only managers can access department feedback.')
    feedbacks = Feedback.objects.filter(department=request.user.department).select_related('category', 'employee').order_by('-submitted_date')
    return render(request, 'feedback/manager_feedback.html', {'feedbacks': feedbacks})


@login_required
def feedback_review(request, feedback_id):
    if request.user.user_type != 'Manager_HR':
        return HttpResponseForbidden('Only managers can review feedback.')

    feedback = get_object_or_404(
        Feedback,
        id=feedback_id,
        department=request.user.department
    )

    if request.method == 'POST':
        action = request.POST.get('action')
        comments = request.POST.get('comments', '').strip()

        if action not in ['Reviewed', 'Revision_Required', 'Resolved'] or not comments:
            messages.error(request, 'Choose an action and enter review comments.')

        else:
            # Save manager review
            FeedbackReview.objects.create(
                feedback=feedback,
                reviewer=request.user,
                comments=comments,
                action=action
            )

            # Save manager response in conversation
            FeedbackResponse.objects.create(
                feedback=feedback,
                sender=request.user,
                message=comments
            )

            # Update feedback status
            feedback.status = action
            feedback.save(update_fields=['status', 'updated_date'])

            # Notify employee
            Notification.objects.create(
                recipient=feedback.employee,
                message=f'Your feedback #{feedback.id} was updated: {action}.'
            )

            messages.success(
                request,
                'Feedback review and response saved successfully.'
            )

            return redirect('manager_feedback')

    return render(
        request,
        'feedback/feedback_review.html',
        {'feedback': feedback}
    )



@login_required
def feedback_respond(request, feedback_id):
    feedback = get_object_or_404(Feedback, id=feedback_id)

    is_employee = (
        request.user.user_type == 'Employee'
        and feedback.employee_id == request.user.id
    )

    is_manager = (
        request.user.user_type == 'Manager_HR'
        and feedback.department_id == request.user.department_id
    )

    if not (is_employee or is_manager):
        return HttpResponseForbidden(
            'You are not allowed to view this feedback.'
        )

    manager_has_replied = feedback.responses.filter(
        sender__user_type='Manager_HR'
    ).exists()

    can_reply = is_manager or (
        is_employee and manager_has_replied
    )

    if request.method == 'POST':

        if not can_reply:
            messages.error(
                request,
                'You can reply only after the manager responds.'
            )
            return redirect(
                'feedback_respond',
                feedback_id=feedback.id
            )

        message = request.POST.get('message', '').strip()

        if message:
            FeedbackResponse.objects.create(
                feedback=feedback,
                sender=request.user,
                message=message
            )

            if is_manager and not feedback.is_anonymous:
                Notification.objects.create(
                    recipient=feedback.employee,
                    message=f'New response on feedback #{feedback.id}.'
                )

            elif is_employee:
                User = get_user_model()

                managers = User.objects.filter(
                    user_type='Manager_HR',
                    department=feedback.department
                )

                for manager in managers:
                    Notification.objects.create(
                        recipient=manager,
                        message=f'New response on feedback #{feedback.id}.'
                    )

            messages.success(
                request,
                'Response added successfully.'
            )

        return redirect(
            'feedback_respond',
            feedback_id=feedback.id
        )

    responses = feedback.responses.select_related(
        'sender'
    ).order_by('created_date')

    return render(
        request,
        'feedback/feedback_responses.html',
        {
            'feedback': feedback,
            'responses': responses,
            'can_reply': can_reply,
            'manager_has_replied': manager_has_replied,
        }
    )



@login_required
def revise_feedback(request, feedback_id):
    if request.user.user_type != 'Employee':
        return HttpResponseForbidden('Only employees can revise feedback.')
    feedback = get_object_or_404(Feedback, id=feedback_id, employee=request.user, status='Revision_Required')
    if request.method == 'POST':
        revised_text = request.POST.get('feedback_text', '').strip()
        if revised_text:
            feedback.feedback_text = revised_text
            feedback.status = 'Submitted'
            feedback.save()
            analyze_feedback(feedback)
            messages.success(request, 'Revised feedback submitted and reanalyzed.')
            return redirect('feedback_history')
    return render(request, 'feedback/revise_feedback.html', {'feedback': feedback})
