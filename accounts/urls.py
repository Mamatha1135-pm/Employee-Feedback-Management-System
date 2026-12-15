from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='home'),
    path('login/', views.login_view, name='login'),

    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),

    path('employee-dashboard/', views.employee_dashboard, name='employee_dashboard'),

    path('manager-dashboard/', views.manager_dashboard, name='manager_dashboard'),

    # User Management
    path('user-management/add-user/', views.add_user, name='add_user'),
    path('user-management/users/', views.view_users, name='view_users'),
    path('user-management/edit-user/<int:user_id>/', views.edit_user, name='edit_user'),

    path('logout/', views.logout_view, name='logout'),
]
