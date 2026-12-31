
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.contrib.auth import logout
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib import messages
from notifications.models import Notification
from django.contrib.auth import get_user_model
from departments.models import Department
from feedback.models import Feedback
from django.shortcuts import get_object_or_404
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils.dateparse import parse_date
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.db.models import Q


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

    unread_count = Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).count()

    pending_admins = User.objects.filter(
        user_type='Admin',
        is_active=False
    ).order_by('-registered_date')

    return render(
        request,
        'accounts/admin_dashboard.html',
        {
            'unread_count': unread_count,
            'pending_admins': pending_admins
        }
    )
def admin_dashboard(request):

    if request.user.user_type != 'Admin':
        return HttpResponseForbidden(
            'You are not authorized to access this page.'
        )

    unread_count = Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).count()

    pending_admins = User.objects.filter(
        user_type='Admin',
        is_active=False
    ).order_by('-registered_date')

    return render(
        request,
        'accounts/admin_dashboard.html',
        {
            'unread_count': unread_count,
            'pending_admins': pending_admins
        }
    )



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
    )

    # Search by name or username
    search_query = request.GET.get('search', '').strip()

    if search_query:
        users = users.filter(
            Q(name__icontains=search_query) |
            Q(username__icontains=search_query)
        )

    # Filter by department
    department_id = request.GET.get('department', '')

    if department_id:
        users = users.filter(
            department_id=department_id
        )

    # Filter by active/inactive status
    status = request.GET.get('status', '')

    if status == 'active':
        users = users.filter(is_active=True)
    elif status == 'inactive':
        users = users.filter(is_active=False)

    users = users.order_by('user_type', 'name')

    departments = Department.objects.all()

    return render(
        request,
        'accounts/view_users.html',
        {
            'users': users,
            'departments': departments,
            'search_query': search_query,
            'selected_department': department_id,
            'selected_status': status,
        }
    )

@login_required
def edit_user(request, user_id):

    if request.user.user_type != 'Admin':
        return HttpResponseForbidden(
            'You are not authorized to access this page.'
        )

    user = get_object_or_404(User, id=user_id)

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

        new_password = request.POST.get('new_password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()

        if User.objects.filter(email=email).exclude(id=user.id).exists():

            messages.error(request, 'Email already exists.')

        elif User.objects.filter(username=username).exclude(id=user.id).exists():

            messages.error(request, 'Username already exists.')

        elif user_type not in ['Employee', 'Manager_HR']:

            messages.error(request, 'Invalid account type.')

        elif new_password and new_password != confirm_password:

            messages.error(request, 'Passwords do not match.')

        else:

            if new_password:
                try:
                    validate_password(new_password, user=user)
                except ValidationError as error:
                    for message in error.messages:
                        messages.error(request, message)
                    return render(
                        request,
                        'accounts/edit_user.html',
                        {'user': user, 'departments': departments}
                    )

            user.username = username
            user.email = email
            user.name = name
            user.mobile = mobile
            user.user_type = user_type
            user.department_id = department_id or None
            user.designation = designation
            user.joining_date = joining_date or None

            if new_password:
                user.set_password(new_password)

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



def employee_register(request):

    departments = Department.objects.filter(status=True)

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        name = request.POST.get('name', '').strip()
        mobile = request.POST.get('mobile', '').strip()
        department_id = request.POST.get('department')
        designation = request.POST.get('designation', '').strip()
        joining_date = request.POST.get('joining_date')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if not all([username, email, name, mobile, password, confirm_password]):
            messages.error(request, 'Please fill in all required fields.')

        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')

        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists.')

        elif password != confirm_password:
            messages.error(request, 'Passwords do not match.')

        else:
            try:
                validate_password(password)

                department = None

                if department_id:
                    department = get_object_or_404(
                        departments,
                        id=department_id
                    )

                user = User(
                    username=username,
                    email=email,
                    name=name,
                    mobile=mobile,
                    user_type='Employee',
                    department=department,
                    designation=designation,
                    joining_date=parse_date(joining_date) if joining_date else None
                )

                user.set_password(password)
                user.save()

                messages.success(
                    request,
                    'Registration successful! Please log in.'
                )

                return redirect('login')

            except ValidationError as error:
                for message in error.messages:
                    messages.error(request, message)

    return render(
        request,
        'accounts/employee_register.html',
        {'departments': departments}
    )

def admin_register(request):

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        name = request.POST.get('name', '').strip()
        mobile = request.POST.get('mobile', '').strip()
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if not all([username, email, name, mobile, password, confirm_password]):
            messages.error(request, 'Please fill in all required fields.')

        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')

        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists.')

        elif password != confirm_password:
            messages.error(request, 'Passwords do not match.')

        else:
            try:
                validate_password(password)

                user = User(
                    username=username,
                    email=email,
                    name=name,
                    mobile=mobile,
                    user_type='Admin',
                    is_active=False,
                    admin_approval_status='Pending'
                )

                user.set_password(password)
                user.save()

                messages.success(
                    request,
                    'Admin registration request submitted. '
                    'Please wait for approval.'
                )

                return redirect('login')

            except ValidationError as error:
                for message in error.messages:
                    messages.error(request, message)

    return render(request, 'accounts/admin_register.html')


@login_required
def employee_profile(request):

    if request.user.user_type != 'Employee':
        return HttpResponseForbidden(
            'You are not authorized to access this page.'
        )

    if request.method == 'POST':

        name = request.POST.get('name', '').strip()
        mobile = request.POST.get('mobile', '').strip()
        designation = request.POST.get('designation', '').strip()

        if not name or not mobile:
            messages.error(
                request,
                'Name and mobile number are required.'
            )

        else:
            request.user.name = name
            request.user.mobile = mobile
            request.user.designation = designation

            request.user.save()

            messages.success(
                request,
                'Profile updated successfully!'
            )

            return redirect('employee_profile')

    return render(
        request,
        'accounts/employee_profile.html',
        {'user': request.user}
    )


@login_required
def manager_profile(request):

    if request.user.user_type != 'Manager_HR':
        return HttpResponseForbidden(
            'You are not authorized to access this page.'
        )

    if request.method == 'POST':

        name = request.POST.get('name', '').strip()
        mobile = request.POST.get('mobile', '').strip()

        if not name or not mobile:
            messages.error(
                request,
                'Name and mobile number are required.'
            )

        else:
            request.user.name = name
            request.user.mobile = mobile
            request.user.save()

            messages.success(
                request,
                'Profile updated successfully!'
            )

            return redirect('manager_profile')

    return render(
        request,
        'accounts/manager_profile.html',
        {'user': request.user}
    )


@login_required
def change_password(request):

    if request.user.user_type not in ['Admin', 'Employee', 'Manager_HR']:
        return HttpResponseForbidden(
            'You are not authorized to access this page.'
        )

    if request.method == 'POST':
        form = PasswordChangeForm(
            request.user,
            request.POST
        )

        if form.is_valid():
            user = form.save()

            update_session_auth_hash(request, user)

            messages.success(
                request,
                'Your password was changed successfully!'
            )

            return redirect('change_password')

    else:
        form = PasswordChangeForm(request.user)

    return render(
        request,
        'accounts/change_password.html',
        {'form': form}
    )


@login_required
def admin_reset_password(request, user_id):

    if request.user.user_type != 'Admin':
        return HttpResponseForbidden(
            'You are not authorized to access this page.'
        )

    user = get_object_or_404(
        User.objects.exclude(user_type='Admin'),
        id=user_id
    )

    if request.method == 'POST':

        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if not password or not confirm_password:
            messages.error(
                request,
                'Please enter and confirm the new password.'
            )

        elif password != confirm_password:
            messages.error(
                request,
                'Passwords do not match.'
            )

        else:
            try:
                validate_password(password, user)

                user.set_password(password)
                user.save()

                messages.success(
                    request,
                    'User password reset successfully!'
                )

                return redirect('view_users')

            except ValidationError as error:
                for message in error.messages:
                    messages.error(request, message)

    return render(
        request,
        'accounts/admin_reset_password.html',
        {'user': user}
    )


@login_required
def manager_employee_directory(request):

    if request.user.user_type != 'Manager_HR':
        return HttpResponseForbidden(
            'You are not authorized to access this page.'
        )

    employees = User.objects.filter(
        user_type='Employee',
        department=request.user.department
    ).select_related(
        'department'
    ).order_by('name')

    search_query = request.GET.get('search', '').strip()

    if search_query:
        employees = employees.filter(
            Q(name__icontains=search_query) |
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(designation__icontains=search_query)
        )

    return render(
        request,
        'accounts/manager_employee_directory.html',
        {
            'employees': employees,
            'search_query': search_query
        }
    )


@login_required
def manager_employee_details(request, employee_id):

    if request.user.user_type != 'Manager_HR':
        return HttpResponseForbidden(
            'You are not authorized to access this page.'
        )

    employee = get_object_or_404(
        User.objects.filter(
            user_type='Employee',
            department=request.user.department
        ),
        id=employee_id
    )

    feedbacks = Feedback.objects.filter(
        employee=employee,
        is_anonymous=False
    ).select_related(
        'category'
    ).order_by('-submitted_date')

    return render(
        request,
        'accounts/manager_employee_details.html',
        {
            'employee': employee,
            'feedbacks': feedbacks
        }
    )


@login_required
def pending_admin_requests(request):

    if request.user.user_type != 'Admin':
        return HttpResponseForbidden(
            'Only admins can access this page.'
        )

    if request.method == 'POST':

        admin_id = request.POST.get('admin_id')
        action = request.POST.get('action')

        new_admin = get_object_or_404(
            User,
            id=admin_id,
            user_type='Admin',
            admin_approval_status='Pending'
        )

        if action == 'approve':
            new_admin.admin_approval_status = 'Approved'
            new_admin.is_active = True
            new_admin.save()

            Notification.objects.create(
                recipient=new_admin,
                message='Your Admin registration has been approved. You can now log in.'
            )

            messages.success(request, 'Admin registration approved.')

        elif action == 'reject':
            new_admin.admin_approval_status = 'Rejected'
            new_admin.is_active = False
            new_admin.save()

            Notification.objects.create(
                recipient=new_admin,
                message='Your Admin registration request has been rejected.'
            )

            messages.success(request, 'Admin registration rejected.')

        return redirect('pending_admin_requests')

    pending_admins = User.objects.filter(
        user_type='Admin',
        admin_approval_status='Pending'
    ).order_by('-registered_date')

    return render(
        request,
        'accounts/pending_admin_requests.html',
        {'pending_admins': pending_admins}
    )
