from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.contrib.auth import logout
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib import messages
from notifications.models import Notification


def login_view(request):

    if request.method == 'POST':

        email = request.POST.get('email')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=email,
            password=password
        )

        if user is not None:

            login(request, user)

            if user.user_type == 'Admin':
                return redirect('admin_dashboard')

            elif user.user_type == 'Employee':
                return redirect('employee_dashboard')

            elif user.user_type == 'Manager_HR':
                return redirect('manager_dashboard')

        else:
            messages.error(request, 'Invalid email or password.')

    return render(request, 'accounts/login.html')


@login_required
def admin_dashboard(request):

    if request.user.user_type != 'Admin':
        return HttpResponseForbidden(
            'You are not authorized to access this page.'
        )

    return render(request, 'accounts/admin_dashboard.html')


@login_required
def employee_dashboard(request):

    if request.user.user_type != 'Employee':
        return HttpResponseForbidden(
            'You are not authorized to access this page.'
        )

    unread_count = Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).count()

    return render(
        request,
        'accounts/employee_dashboard.html',
        {'unread_count': unread_count}
    )

@login_required
def manager_dashboard(request):

    if request.user.user_type != 'Manager_HR':
        return HttpResponseForbidden(
            'You are not authorized to access this page.'
        )

    unread_count = Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).count()


    return render(
        request,
        'accounts/manager_dashboard.html',
        {'unread_count': unread_count}
    )

def logout_view(request):

    logout(request)

    return redirect('login')