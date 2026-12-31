from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='home'),
    path('login/', views.login_view, name='login'),
    path('register/', views.employee_register, name='employee_register'),
    path('admin-register/', views.admin_register, name='admin_register'),
    path('employee-profile/', views.employee_profile, name='employee_profile'),
    path('manager-profile/', views.manager_profile, name='manager_profile'),
    path('change-password/', views.change_password, name='change_password'),

    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),

    path('employee-dashboard/', views.employee_dashboard, name='employee_dashboard'),

    path('manager-dashboard/', views.manager_dashboard, name='manager_dashboard'),
    path('manager/employees/', views.manager_employee_directory, name='manager_employee_directory'),
    path('manager/employees/<int:employee_id>/', views.manager_employee_details, name='manager_employee_details'),

    # User Management
    path('user-management/add-user/', views.add_user, name='add_user'),
    path('user-management/users/', views.view_users, name='view_users'),
    path('user-management/edit-user/<int:user_id>/', views.edit_user, name='edit_user'),
    path('user-management/reset-password/<int:user_id>/', views.admin_reset_password, name='admin_reset_password'),
    path(
            'pending-admin-requests/',
            views.pending_admin_requests,
            name='pending_admin_requests'
        ),

    path('logout/', views.logout_view, name='logout'),
]
