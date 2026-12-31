
from django.urls import path
from . import views

urlpatterns = [
    path('', views.announcement_list, name='announcement_list'),
    path('<int:announcement_id>/', views.announcement_detail, name='announcement_detail'),

    path('manage/', views.announcement_manage, name='announcement_manage'),
    path('create/', views.announcement_create, name='announcement_create'),
    path('edit/<int:announcement_id>/', views.announcement_edit, name='announcement_edit'),
    path('toggle/<int:announcement_id>/', views.announcement_toggle_publish, name='announcement_toggle_publish'),
    path('delete/<int:announcement_id>/', views.announcement_delete, name='announcement_delete'),
]
