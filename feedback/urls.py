from django.urls import path
from . import views

urlpatterns = [
    path('submit/', views.submit_feedback, name='submit_feedback'),
    path(
        'transcribe-audio/',
        views.transcribe_audio_view,
        name='transcribe_audio'
    ),
    path('history/', views.feedback_history, name='feedback_history'),
    path('manager/', views.manager_feedback, name='manager_feedback'),
    path('admin/', views.admin_feedback, name='admin_feedback'),
    path('manager/<int:feedback_id>/review/', views.feedback_review, name='feedback_review'),
    path('<int:feedback_id>/responses/', views.feedback_respond, name='feedback_respond'),
    path('<int:feedback_id>/revise/', views.revise_feedback, name='revise_feedback'),path(
        'analyze-pending/<int:feedback_id>/',
        views.analyze_pending_feedback,
        name='analyze_pending_feedback'
    ),
    path(
        'audio/<int:feedback_id>/',
        views.play_feedback_audio,
        name='play_feedback_audio'
    ),
]
