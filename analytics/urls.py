from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='analytics_dashboard'),

    path(
        'export/feedback/',
        views.export_feedback_csv,
        name='export_feedback_csv'
    ),

    path(
        'export/sentiment/',
        views.export_sentiment_csv,
        name='export_sentiment_csv'
    ),

    path(
        'export/tickets/',
        views.export_tickets_csv,
        name='export_tickets_csv'
    ),
]