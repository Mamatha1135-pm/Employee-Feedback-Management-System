from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.contrib.auth import logout
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib import messages
from notifications.models import Notification
from django.contrib.auth import get_user_model
from departments.models import Department
from django.shortcuts import get_object_or_404

User = get_user_model()


def login_view(request):

    if request.method == 'POST':

        email = request.POST.get('email')
        password = request.POST.get('password')
        selected_role = request.POST.get('role')

        user = authenticate(
            request,
            username=email,
            password=password
        )

        if user is not None:

            if user.user_type != selected_role:
                messages.error(
                    request,
                    'Please select the correct account type.'
                )

            else:
                login(request, user)

                if user.user_type == 'Admin':
                    return redirect('admin_dashboard')

                elif user.user_type == 'Employee':
                    return redirect('employee_dashboard')

                elif user.user_type == 'Manager_HR':
                    return redirect('manager_dashboard')

        else:
            messages.error(
                request,
                'Invalid email or password.'
            )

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


@login_required
def add_user(request):

    if request.user.user_type != 'Admin':
        return HttpResponseForbidden(
            'You are not authorized to access this page.'
        )

    departments = Department.objects.filter(status=True)

    if request.method == 'POST':

        username = request.POST.get('username')
        email = request.POST.get('email')
        name = request.POST.get('name')
        mobile = request.POST.get('mobile')
        user_type = request.POST.get('user_type')
        department_id = request.POST.get('department')
        designation = request.POST.get('designation')
        joining_date = request.POST.get('joining_date')
        password = request.POST.get('password')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists.')

        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')

        elif user_type not in ['Employee', 'Manager_HR']:
            messages.error(request, 'Invalid account type.')

        elif not password:
            messages.error(request, 'Password is required.')

        else:
            user = User(
                username=username,
                email=email,
                name=name,
                mobile=mobile,
                user_type=user_type,
                designation=designation,
                joining_date=joining_date or None,
            )

            if department_id:
                user.department_id = department_id

            user.set_password(password)
            user.save()

            messages.success(
                request,
                'User registered successfully!'
            )

            return redirect('view_users')

    return render(
        request,
        'accounts/add_user.html',
        {'departments': departments}
    )

@login_required
def view_users(request):

    if request.user.user_type != 'Admin':
        return HttpResponseForbidden(
            'You are not authorized to access this page.'
        )

    users = User.objects.exclude(
        user_type='Admin'
    ).select_related(
        'department'
    ).order_by('user_type', 'name')

    return render(
        request,
        'accounts/view_users.html',
        {'users': users}
    )

@login_required
def edit_user(request, user_id):

    if request.user.user_type != 'Admin':
        return HttpResponseForbidden(
            'You are not authorized to access this page.'
        )

    user = get_object_or_404(
        User,
        id=user_id
    )

    if user.user_type == 'Admin':
        return HttpResponseForbidden(
            'Admin accounts cannot be edited here.'
        )

    departments = Department.objects.filter(status=True)

    if request.method == 'POST':

        username = request.POST.get('username')
        email = request.POST.get('email')
        name = request.POST.get('name')
        mobile = request.POST.get('mobile')
        user_type = request.POST.get('user_type')
        department_id = request.POST.get('department')
        designation = request.POST.get('designation')
        joining_date = request.POST.get('joining_date')

        if User.objects.filter(
            email=email
        ).exclude(id=user.id).exists():

            messages.error(request, 'Email already exists.')

        elif User.objects.filter(
            username=username
        ).exclude(id=user.id).exists():

            messages.error(request, 'Username already exists.')

        elif user_type not in ['Employee', 'Manager_HR']:

            messages.error(request, 'Invalid account type.')

        else:
            user.username = username
            user.email = email
            user.name = name
            user.mobile = mobile
            user.user_type = user_type
            user.department_id = department_id or None
            user.designation = designation
            user.joining_date = joining_date or None

            user.save()

            messages.success(
                request,
                'User details updated successfully!'
            )

            return redirect('view_users')

    return render(
        request,
        'accounts/edit_user.html',
        {
            'user': user,
            'departments': departments
        }
    )
