from django.db import models
from django.conf import settings


class FeedbackCategory(models.Model):
    category_name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    status = models.BooleanField(default=True)
    created_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.category_name


class Feedback(models.Model):
    SENTIMENT_CHOICES = [('Positive', 'Positive'), ('Negative', 'Negative'), ('Neutral', 'Neutral'), ('Pending', 'Pending')]
    STATUS_CHOICES = [('Submitted', 'Submitted'), ('Reviewed', 'Reviewed'), ('Revision_Required', 'Revision Required'), ('Resolved', 'Resolved')]
    INPUT_CHOICES = [('Text', 'Text'), ('Voice', 'Voice')]

    employee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='feedbacks')
    category = models.ForeignKey(FeedbackCategory, on_delete=models.SET_NULL, null=True)
    department = models.ForeignKey('departments.Department', on_delete=models.SET_NULL, null=True)
    title = models.CharField(max_length=200, default='Employee Feedback')
    feedback_text = models.TextField()
    input_type = models.CharField(max_length=10, choices=INPUT_CHOICES, default='Text')
    is_anonymous = models.BooleanField(default=False)
    sentiment = models.CharField(max_length=20, choices=SENTIMENT_CHOICES, default='Pending')
    sentiment_score = models.FloatField(default=0)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='Submitted')
    submitted_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Feedback #{self.id} - {self.title}'


class VoiceFeedback(models.Model):
    TRANSCRIPTION_CHOICES = [('Pending', 'Pending'), ('Completed', 'Completed'), ('Failed', 'Failed')]
    feedback = models.OneToOneField(Feedback, on_delete=models.CASCADE, related_name='voice_record')
    audio_file = models.FileField(upload_to='voice_feedback/', blank=True, null=True)
    duration_seconds = models.PositiveIntegerField(default=0)
    transcription_text = models.TextField(blank=True)
    transcription_status = models.CharField(max_length=20, choices=TRANSCRIPTION_CHOICES, default='Pending')
    uploaded_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Voice feedback for #{self.feedback_id}'


class SentimentResult(models.Model):
    feedback = models.ForeignKey(Feedback, on_delete=models.CASCADE, related_name='sentiment_results')
    label = models.CharField(max_length=20)
    score = models.FloatField(default=0)
    analysis_method = models.CharField(max_length=50, default='TextBlob')
    analyzed_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.label} ({self.score}) - Feedback #{self.feedback_id}'


class FeedbackReview(models.Model):
    feedback = models.ForeignKey(
        Feedback,
        on_delete=models.CASCADE,
        related_name='reviews'
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    comments = models.TextField()

    action = models.CharField(
        max_length=30,
        choices=[
            ('No_Action', 'No Action'),
            ('Follow_Up', 'Follow Up'),
            ('Escalated', 'Escalated'),
            ('Resolved', 'Resolved')
        ]
    )

    review_status = models.CharField(
        max_length=30,
        choices=[
            ('Reviewed', 'Reviewed'),
            ('Revision_Required', 'Revision Required'),
            ('Resolved', 'Resolved')
        ],
        default='Reviewed'
    )

    created_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Review for feedback #{self.feedback_id}'


class FeedbackResponse(models.Model):
    feedback = models.ForeignKey(Feedback, on_delete=models.CASCADE, related_name='responses')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    message = models.TextField()
    created_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Response for feedback #{self.feedback_id}'
