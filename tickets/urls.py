from django.urls import path
from . import views

urlpatterns = [
    path('raise/', views.raise_ticket, name='raise_ticket'),
    path('my-tickets/', views.my_tickets, name='my_tickets'),
    path('manager-tickets/', views.manager_tickets, name='manager_tickets'),
    path(
    'detail/<int:ticket_id>/',
    views.ticket_detail,
    name='ticket_detail'
    
),
    path(
    'employee-detail/<int:ticket_id>/',
    views.employee_ticket_detail,
    name='employee_ticket_detail'
),
    path('admin-tickets/', views.admin_tickets, name='admin_tickets'),
]
