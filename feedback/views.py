import os
import tempfile
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .transcription import transcribe_audio
import mimetypes
from django.http import FileResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from departments.models import Department
from textblob import TextBlob
from .models import FeedbackCategory, Feedback, VoiceFeedback, SentimentResult, FeedbackReview, FeedbackResponse
from notifications.models import Notification
from django.contrib.auth import get_user_model
from django.db.models import Q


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
        return HttpResponseForbidden(
            'Only employees can submit feedback.'
        )

    categories = FeedbackCategory.objects.filter(status=True)

    if request.method == 'POST':

        import hashlib

        category_id = request.POST.get('category')
        feedback_text = request.POST.get('feedback_text', '').strip()
        title = request.POST.get('title', '').strip() or 'Employee Feedback'
        input_type = request.POST.get('input_type', 'Text')
        anonymous = request.POST.get('is_anonymous') == 'on'

        audio_file = request.FILES.get('audio_file')

        if not category_id or not feedback_text:
            messages.error(request, 'Select a category and provide feedback.')

        elif input_type not in ['Text', 'Voice']:
            messages.error(request, 'Invalid feedback input type.')

        elif input_type == 'Voice' and not audio_file:
            messages.error(request, 'Please record or upload your audio.')

        elif input_type == 'Voice' and request.POST.get('transcript_confirmed') != 'on':
            messages.error(request, 'Please confirm your voice transcript before submitting.')

        else:

            category = get_object_or_404(
                FeedbackCategory,
                id=category_id,
                status=True
            )

            if input_type == 'Voice':

                try:
                    duration = int(request.POST.get('duration_seconds', 0))
                except (TypeError, ValueError):
                    duration = 0

                audio_file.seek(0)
                audio_hash = hashlib.sha256(audio_file.read()).hexdigest()
                audio_file.seek(0)

                saved_hash = request.session.get('verified_audio_hash')
                verified_transcript = request.session.get('verified_voice_transcript')

                if duration <= 0:
                    messages.error(request, 'Please provide a valid audio recording.')

                elif not saved_hash or saved_hash != audio_hash or not verified_transcript:
                    messages.error(
                        request,
                        'Please transcribe your current audio again before submitting.'
                    )

                else:

                    feedback = Feedback.objects.create(
                        employee=request.user,
                        category=category,
                        department=request.user.department,
                        title=title,
                        feedback_text=feedback_text,
                        input_type=input_type,
                        is_anonymous=anonymous
                    )

                    VoiceFeedback.objects.create(
                        feedback=feedback,
                        audio_file=audio_file,
                        transcription_text=feedback_text,
                        transcription_status='Completed',
                        duration_seconds=duration
                    )

                    analyze_feedback(feedback)

                    

                    managers = get_user_model().objects.filter(
                        user_type='Manager_HR',
                        department_id=feedback.department_id
                    )

                    Notification.objects.bulk_create([
                        Notification(
                            recipient=manager,
                            message=f'New employee feedback #{feedback.id} has been submitted.'
                        )
                        for manager in managers
                    ])
                    request.session.pop('verified_audio_hash', None)
                    request.session.pop('verified_voice_transcript', None)

                    messages.success(
                        request,
                        'Voice feedback submitted successfully.'
                    )

                    return redirect('feedback_history')

            else:

                feedback = Feedback.objects.create(
                    employee=request.user,
                    category=category,
                    department=request.user.department,
                    title=title,
                    feedback_text=feedback_text,
                    input_type=input_type,
                    is_anonymous=anonymous
                )

                analyze_feedback(feedback)
             

                managers = get_user_model().objects.filter(
                    user_type='Manager_HR',
                    department_id=feedback.department_id
                )

                Notification.objects.bulk_create([
                    Notification(
                        recipient=manager,
                        message=f'New employee feedback #{feedback.id} has been submitted.'
                    )
                    for manager in managers
                ])

                return redirect('feedback_history')

    return render(
        request,
        'feedback/submit_feedback.html',
        {'categories': categories}
    )

@login_required
def feedback_history(request):

    if request.user.user_type != 'Employee':
        return HttpResponseForbidden(
            'Only employees can view this page.'
        )

    feedbacks = Feedback.objects.filter(
        employee=request.user
    ).select_related(
        'category'
    ).prefetch_related(
        'voice_record'
    ).order_by('-submitted_date')

    status_filter = request.GET.get('status')

    if status_filter:
        feedbacks = feedbacks.filter(status=status_filter)

    return render(
        request,
        'feedback/feedback_history.html',
        {'feedbacks': feedbacks}
    )


@login_required
def play_feedback_audio(request, feedback_id):

    feedback = get_object_or_404(
        Feedback,
        id=feedback_id
    )

    # Employee can access only their own recording.
    allowed = (
        request.user.user_type == 'Employee'
        and feedback.employee_id == request.user.id
    )

    # Admin can access all recordings.
    if request.user.user_type == 'Admin':
        allowed = True

    # Manager can access recordings from their department.
    elif request.user.user_type == 'Manager_HR':
        allowed = (
            feedback.department_id == request.user.department_id
        )

    if not allowed:
        return HttpResponseForbidden(
            'You are not authorized to access this recording.'
        )

    voice = get_object_or_404(
        VoiceFeedback,
        feedback=feedback
    )

    if not voice.audio_file:
        return HttpResponseForbidden(
            'Audio recording is not available.'
        )

    content_type, _ = mimetypes.guess_type(
        voice.audio_file.name
    )

    return FileResponse(
        voice.audio_file.open('rb'),
        content_type=content_type or 'application/octet-stream'
    )

@login_required
def manager_feedback(request):

    if request.user.user_type != 'Manager_HR':
        return HttpResponseForbidden(
            'Only managers can access department feedback.'
        )

    feedbacks = Feedback.objects.filter(
        department=request.user.department
    ).select_related(
        'category', 'employee'
    ).prefetch_related(
        'sentiment_results',
        'reviews__reviewer'
    ).order_by('-submitted_date')

    categories = FeedbackCategory.objects.filter(status=True)

    category_id = request.GET.get('category', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    input_type = request.GET.get('input_type', '')
    sentiment = request.GET.get('sentiment', '')
    status = request.GET.get('status', '')

    if category_id:
        feedbacks = feedbacks.filter(category_id=category_id)

    if date_from:
        feedbacks = feedbacks.filter(
            submitted_date__date__gte=date_from
        )

    if date_to:
        feedbacks = feedbacks.filter(
            submitted_date__date__lte=date_to
        )

    if input_type in ['Text', 'Voice']:
        feedbacks = feedbacks.filter(input_type=input_type)

    if sentiment in ['Positive', 'Negative', 'Neutral', 'Pending']:
        feedbacks = feedbacks.filter(sentiment=sentiment)

    if status in ['Submitted', 'Reviewed', 'Revision_Required', 'Resolved']:
        feedbacks = feedbacks.filter(status=status)

    return render(
        request,
        'feedback/manager_feedback.html',
        {
            'feedbacks': feedbacks,
            'categories': categories,
            'selected_category': category_id,
            'date_from': date_from,
            'date_to': date_to,
            'selected_input_type': input_type,
            'selected_sentiment': sentiment,
            'selected_status': status,
        }
    )



@login_required
def feedback_review(request, feedback_id):

    if request.user.user_type != 'Manager_HR':
        return HttpResponseForbidden(
            'Only managers can review feedback.'
        )

    feedback = get_object_or_404(
        Feedback,
        id=feedback_id,
        department=request.user.department
    )

    if request.method == 'POST':

        action = request.POST.get('action')
        review_status = request.POST.get('review_status')
        comments = request.POST.get('comments', '').strip()

        valid_actions = [
            'No_Action',
            'Follow_Up',
            'Escalated',
            'Resolved'
        ]

        valid_statuses = [
            'Reviewed',
            'Revision_Required',
            'Resolved'
        ]

        if action not in valid_actions or review_status not in valid_statuses or not comments:

            messages.error(
                request,
                'Select a valid action, review status and enter comments.'
            )

        else:

            FeedbackReview.objects.create(
                feedback=feedback,
                reviewer=request.user,
                comments=comments,
                action=action,
                review_status=review_status
            )

            FeedbackResponse.objects.create(
                feedback=feedback,
                sender=request.user,
                message=comments
            )

            feedback.status = review_status
            feedback.save(
                update_fields=['status', 'updated_date']
            )

            Notification.objects.create(
                recipient=feedback.employee,
                message=f'Your feedback #{feedback.id} review status was updated: {review_status}.'
            )

            messages.success(
                request,
                'Feedback review and action saved successfully.'
            )

            return redirect('manager_feedback')

    reviews = feedback.reviews.select_related(
        'reviewer'
    ).order_by('-created_date')

    return render(
        request,
        'feedback/feedback_review.html',
        {
            'feedback': feedback,
            'reviews': reviews
        }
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


@login_required
def admin_feedback(request):

    if request.user.user_type != 'Admin':
        return HttpResponseForbidden(
            'Only admins can access feedback monitoring.'
        )

    feedbacks = Feedback.objects.select_related(
        'employee',
        'category',
        'department'
    ).prefetch_related(
        'reviews__reviewer'
    ).order_by('-submitted_date')

    # Get filter values
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    search = request.GET.get('search', '').strip()
    department_id = request.GET.get('department', '')
    category_id = request.GET.get('category', '')
    input_type = request.GET.get('input_type', '')
    sentiment = request.GET.get('sentiment', '')
    status = request.GET.get('status', '')

    # Filter by date
    if date_from:
        feedbacks = feedbacks.filter(
            submitted_date__date__gte=date_from
        )

    if date_to:
        feedbacks = feedbacks.filter(
            submitted_date__date__lte=date_to
        )

    # Search employee without exposing anonymous identities
    if search:
        feedbacks = feedbacks.filter(
            is_anonymous=False
        ).filter(
            Q(employee__name__icontains=search) |
            Q(employee__username__icontains=search) |
            Q(employee__email__icontains=search)
        )

    # Filter by department
    if department_id:
        feedbacks = feedbacks.filter(
            department_id=department_id
        )

    # Filter by category
    if category_id:
        feedbacks = feedbacks.filter(
            category_id=category_id
        )

    # Filter by input type
    if input_type in ['Text', 'Voice']:
        feedbacks = feedbacks.filter(
            input_type=input_type
        )

    # Filter by sentiment
    if sentiment in ['Positive', 'Negative', 'Neutral', 'Pending']:
        feedbacks = feedbacks.filter(
            sentiment=sentiment
        )

    # Filter by feedback status
    if status in [
        'Submitted',
        'Reviewed',
        'Revision_Required',
        'Resolved'
    ]:
        feedbacks = feedbacks.filter(
            status=status
        )

    # Dropdown data
    departments = Department.objects.filter(status=True)
    categories = FeedbackCategory.objects.all()

    return render(
        request,
        'feedback/admin_feedback.html',
        {
            'feedbacks': feedbacks,
            'date_from': date_from,
            'date_to': date_to,
            'search': search,
            'departments': departments,
            'categories': categories,
            'selected_department': department_id,
            'selected_category': category_id,
            'selected_input_type': input_type,
            'selected_sentiment': sentiment,
            'selected_status': status,
        }
    )


@login_required
def analyze_pending_feedback(request, feedback_id):

    if request.user.user_type not in ['Admin', 'Manager_HR']:
        return HttpResponseForbidden(
            'You are not authorized to analyze feedback.'
        )

    feedback = get_object_or_404(Feedback, id=feedback_id)

    if request.user.user_type == 'Manager_HR':
        if feedback.department_id != request.user.department_id:
            return HttpResponseForbidden(
                'You cannot analyze feedback outside your department.'
            )

    if feedback.sentiment != 'Pending':
        messages.info(request, 'This feedback has already been analyzed.')
        return redirect('manager_feedback')

    analyze_feedback(feedback)

    messages.success(request, 'Sentiment analysis completed successfully.')

    if request.user.user_type == 'Admin':
        return redirect('admin_feedback')

    return redirect('manager_feedback')


@login_required
@require_POST
def transcribe_audio_view(request):

    if request.user.user_type != 'Employee':
        return JsonResponse(
            {'error': 'Only employees can transcribe feedback audio.'},
            status=403
        )

    audio_file = request.FILES.get('audio_file')

    if not audio_file:
        return JsonResponse(
            {'error': 'Please upload an audio file.'},
            status=400
        )

    import hashlib

    temp_path = None

    try:
        audio_file.seek(0)
        audio_bytes = audio_file.read()
        audio_file.seek(0)

        audio_hash = hashlib.sha256(audio_bytes).hexdigest()

        suffix = os.path.splitext(audio_file.name)[1] or '.audio'

        with tempfile.NamedTemporaryFile(
            suffix=suffix,
            delete=False
        ) as temp_file:

            temp_file.write(audio_bytes)
            temp_path = temp_file.name

        transcript = transcribe_audio(temp_path)

        if not transcript:
            return JsonResponse(
                {'error': 'No speech was detected. Please try again.'},
                status=400
            )

        request.session['verified_voice_transcript'] = transcript
        request.session['verified_audio_hash'] = audio_hash

        return JsonResponse({
            'transcript': transcript,
            'status': 'Completed'
        })

    except Exception as error:

        print("GROQ TRANSCRIPTION ERROR:", repr(error))

        return JsonResponse(
            {'error': 'Audio transcription failed. Please check the server terminal.'},
            status=500
        )

    finally:

        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
