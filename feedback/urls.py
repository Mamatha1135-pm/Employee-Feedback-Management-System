from django.urls import path
from . import views

urlpatterns = [
    path('submit/', views.submit_feedback, name='submit_feedback'),
    path('history/', views.feedback_history, name='feedback_history'),
    path('manager/', views.manager_feedback, name='manager_feedback'),
    path('manager/<int:feedback_id>/review/', views.feedback_review, name='feedback_review'),
    path('<int:feedback_id>/responses/', views.feedback_respond, name='feedback_respond'),
    path('<int:feedback_id>/revise/', views.revise_feedback, name='revise_feedback'),
]
