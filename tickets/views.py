from datetime import date
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.contrib.auth import get_user_model
from .models import Ticket, TicketMessage, TicketStatusHistory
from feedback.models import Feedback, FeedbackCategory
from notifications.models import Notification
from django.db.models import Q
from accounts.models import User

def record_status_change(ticket, user, old_status, new_status, note=''):
    if old_status != new_status:
        TicketStatusHistory.objects.create(
            ticket=ticket, changed_by=user, old_status=old_status,
            new_status=new_status, note=note
        )
        if new_status == 'Resolved':
            ticket.resolved_date = timezone.now()
        if new_status == 'Closed':
            ticket.closed_date = timezone.now()
        ticket.save()
        Notification.objects.create(
            recipient=ticket.employee,
            message=f'Ticket {ticket.ticket_number} status changed to {new_status}.'
        )


@login_required
def raise_ticket(request):
    if request.user.user_type != 'Employee':
        return redirect('login')

    categories = FeedbackCategory.objects.filter(
        status=True
    ).order_by('category_name')

    feedback_id = (
        request.POST.get('feedback_id')
        or request.GET.get('feedback_id')
    )

    feedback = None

    if feedback_id:
        feedback = get_object_or_404(
            Feedback,
            id=feedback_id,
            employee=request.user
        )

    if request.method == 'POST':

        subject = request.POST.get('subject', '').strip()
        description = request.POST.get('description', '').strip()
        priority = request.POST.get('priority', 'Medium')
        category_id = request.POST.get('category') or None
        due_date_value = request.POST.get('due_date') or None
        attachment = request.FILES.get('attachment')

        category = None
        due_date = None

        # Validate category
        if not category_id:
            messages.error(request, 'Please select a category.')
            return render(request, 'tickets/raise_ticket.html', {
                'categories': categories,
                'feedback': feedback
            })

        category = get_object_or_404(
            FeedbackCategory,
            id=category_id,
            status=True
        )

        # Validate due date
        if due_date_value:
            try:
                due_date = date.fromisoformat(due_date_value)
            except ValueError:
                messages.error(request, 'Please enter a valid due date.')
                return render(request, 'tickets/raise_ticket.html', {
                    'categories': categories,
                    'feedback': feedback
                })

            if due_date < date.today():
                messages.error(request, 'Due date cannot be in the past.')
                return render(request, 'tickets/raise_ticket.html', {
                    'categories': categories,
                    'feedback': feedback
                })

        # Validate subject and description
        if not subject or not description:
            messages.error(
                request,
                'Please enter both subject and description.'
            )

        elif priority not in dict(Ticket.PRIORITY_CHOICES):
            messages.error(request, 'Please select a valid priority.')

        else:

            # Check for an existing ticket linked to this feedback
            if feedback:

                existing_ticket = Ticket.objects.filter(
                    feedback=feedback
                ).order_by('-created_date').first()

                if existing_ticket:

                    # Reopen an existing resolved or closed ticket
                    if existing_ticket.status in ['Resolved', 'Closed']:

                        old_status = existing_ticket.status

                        existing_ticket.status = 'Reopened'
                        existing_ticket.employee_confirmed_resolution = False
                        existing_ticket.reopen_reason = (
                            'Employee raised another ticket for the same feedback.'
                        )
                        existing_ticket.resolved_date = None
                        existing_ticket.closed_date = None

                        existing_ticket.save()

                        record_status_change(
                            existing_ticket,
                            request.user,
                            old_status,
                            'Reopened',
                            'Reopened because the same feedback issue was raised again.'
                        )

                        if existing_ticket.assigned_to:
                            Notification.objects.create(
                                recipient=existing_ticket.assigned_to,
                                message=(
                                    f'Ticket {existing_ticket.ticket_number} '
                                    'was reopened because the employee raised '
                                    'the same feedback issue again.'
                                )
                            )

                        messages.success(
                            request,
                            f'Existing ticket {existing_ticket.ticket_number} has been reopened.'
                        )

                        return redirect('my_tickets')

                    # Prevent another active ticket
                    elif existing_ticket.status in [
                        'Open',
                        'In Progress',
                        'Awaiting Employee',
                        'Reopened'
                    ]:
                        messages.info(
                            request,
                            f'A ticket already exists for this feedback: '
                            f'{existing_ticket.ticket_number}.'
                        )
                        return redirect('my_tickets')

            # Find the department manager
            manager = get_user_model().objects.filter(
                user_type='Manager_HR',
                department=request.user.department,
                is_active=True
            ).first()

            # Create a new ticket
            ticket = Ticket.objects.create(
                employee=request.user,
                feedback=feedback,
                assigned_to=manager,
                department=request.user.department,
                category=category,
                subject=subject,
                description=description,
                priority=priority,
                due_date=due_date,
                attachment=attachment
            )

            # Notify manager
            if manager:
                Notification.objects.create(
                    recipient=manager,
                    message=(
                        f'New {priority} priority ticket '
                        f'{ticket.ticket_number} raised: '
                        f'{ticket.subject}'
                    )
                )

            messages.success(
                request,
                f'Ticket {ticket.ticket_number} has been raised successfully!'
            )

            return redirect('my_tickets')

    return render(
        request,
        'tickets/raise_ticket.html',
        {
            'categories': categories,
            'feedback': feedback
        }
    )



@login_required
def my_tickets(request):
    if request.user.user_type != 'Employee':
        return redirect('login')
    tickets = Ticket.objects.filter(employee=request.user).select_related('category', 'assigned_to').order_by('-created_date')
    return render(request, 'tickets/my_tickets.html', {'tickets': tickets})


@login_required
def manager_tickets(request):
    if request.user.user_type != 'Manager_HR':
        return redirect('login')

    tickets = Ticket.objects.filter(
        assigned_to=request.user
    ).select_related(
        'employee', 'category'
    ).order_by('-created_date')

    # Search by ticket number or subject
    search_query = request.GET.get('search', '').strip()

    if search_query:
        tickets = tickets.filter(
            Q(ticket_number__icontains=search_query) |
            Q(subject__icontains=search_query)
        )

    # Filter by status
    selected_status = request.GET.get('status', '')

    if selected_status:
        tickets = tickets.filter(status=selected_status)

    # Filter by priority
    selected_priority = request.GET.get('priority', '')

    if selected_priority:
        tickets = tickets.filter(priority=selected_priority)

    context = {
        'tickets': tickets,
        'search_query': search_query,
        'selected_status': selected_status,
        'selected_priority': selected_priority,
        'status_choices': Ticket.STATUS_CHOICES,
        'priority_choices': Ticket.PRIORITY_CHOICES,
    }

    return render(
        request,
        'tickets/manager_tickets.html',
        context
    )

@login_required
def admin_tickets(request):
    if request.user.user_type != 'Admin':
        return redirect('login')

    tickets = Ticket.objects.select_related(
        'employee',
        'assigned_to',
        'category',
        'department',
        'feedback'
    ).order_by('-created_date')

    search_query = request.GET.get('search', '').strip()
    selected_status = request.GET.get('status', '')
    selected_priority = request.GET.get('priority', '')

    if search_query:
        tickets = tickets.filter(
            Q(ticket_number__icontains=search_query) |
            Q(subject__icontains=search_query)
        )

    if selected_status:
        tickets = tickets.filter(status=selected_status)

    if selected_priority:
        tickets = tickets.filter(priority=selected_priority)

    context = {
        'tickets': tickets,
        'search_query': search_query,
        'selected_status': selected_status,
        'selected_priority': selected_priority,
        'status_choices': Ticket.STATUS_CHOICES,
        'priority_choices': Ticket.PRIORITY_CHOICES,
    }

    return render(
        request,
        'tickets/admin_tickets.html',
        context
    )

@login_required
def ticket_detail(request, ticket_id):
    if request.user.user_type != 'Manager_HR':
        return redirect('login')

    ticket = get_object_or_404(
        Ticket,
        id=ticket_id,
        assigned_to=request.user
    )

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'reassign_ticket':
            manager_id = request.POST.get('assigned_to')

            new_manager = get_object_or_404(
                User,
                id=manager_id,
                user_type='Manager_HR',
                department=ticket.department,
                is_active=True
            )

            old_manager = ticket.assigned_to

            ticket.assigned_to = new_manager
            ticket.save()

            Notification.objects.create(
                recipient=new_manager,
                message=f'Ticket {ticket.ticket_number} has been assigned to you.'
            )

            messages.success(
                request,
                f'Ticket reassigned to {new_manager.name}.'
            )

            return redirect('manager_tickets')

        if action == 'send_reply':
            message_text = request.POST.get('message', '').strip()

            if message_text:
                TicketMessage.objects.create(
                    ticket=ticket,
                    sender=request.user,
                    message=message_text
                )

                Notification.objects.create(
                    recipient=ticket.employee,
                    message=f'Manager replied to ticket {ticket.ticket_number}.'
                )

                messages.success(request, 'Reply sent successfully.')
            else:
                messages.error(request, 'Please enter a reply.')

            return redirect('ticket_detail', ticket_id=ticket.id)

        elif action == 'update_details':
            new_priority = request.POST.get('priority', '').strip()
            new_due_date = request.POST.get('due_date', '').strip()

            if new_priority not in dict(Ticket.PRIORITY_CHOICES):
                messages.error(request, 'Please select a valid priority.')
            else:
                ticket.priority = new_priority
                ticket.due_date = new_due_date or None
                ticket.save()

                messages.success(
                    request,
                    'Ticket priority and due date updated successfully.'
                )

            return redirect('ticket_detail', ticket_id=ticket.id)

        elif action == 'update_status':
            new_status = request.POST.get('status', '').strip()
            resolution_details = request.POST.get(
                'resolution_details', ''
            ).strip()
            status_note = request.POST.get('status_note', '').strip()

            if new_status not in dict(Ticket.STATUS_CHOICES):
                messages.error(request, 'Please select a valid status.')
            else:
                old_status = ticket.status

                ticket.resolution_details = (
                    resolution_details or ticket.resolution_details
                )

                if new_status == 'Reopened':
                    ticket.employee_confirmed_resolution = False

                ticket.status = new_status
                ticket.save()

                record_status_change(
                    ticket,
                    request.user,
                    old_status,
                    new_status,
                    status_note
                )

                messages.success(request, 'Ticket updated successfully.')

            return redirect('ticket_detail', ticket_id=ticket.id)

    ticket_messages = list(
        ticket.messages.select_related('sender').order_by('created_date')
    )

    anonymous = bool(
        ticket.feedback and ticket.feedback.is_anonymous
    )

    for item in ticket_messages:
        item.display_sender = (
            'Anonymous'
            if anonymous and item.sender_id == ticket.employee_id
            else item.sender.name
        )


    available_managers = User.objects.filter(
        user_type='Manager_HR',
        department=ticket.department,
        is_active=True
    )

    return render(
    request,
    'tickets/ticket_detail.html',
    {
        'ticket': ticket,
        'ticket_messages': ticket_messages,
        'status_choices': Ticket.STATUS_CHOICES,
        'priority_choices': Ticket.PRIORITY_CHOICES,
        'available_managers': available_managers,
        'status_history': ticket.status_history.select_related(
            'changed_by'
        ).all(),
    }
)



@login_required
def employee_ticket_detail(request, ticket_id):
    if request.user.user_type != 'Employee':
        return redirect('login')
    ticket = get_object_or_404(Ticket, id=ticket_id, employee=request.user)
    if request.method == 'POST':
        message_text = request.POST.get('message', '').strip()
        action = request.POST.get('action', '')
        if message_text:
            TicketMessage.objects.create(ticket=ticket, sender=request.user, message=message_text)
            if ticket.assigned_to:
                Notification.objects.create(recipient=ticket.assigned_to, message=f'Employee replied to ticket {ticket.ticket_number}.')
            messages.success(request, 'Your reply has been sent.')
            return redirect('employee_ticket_detail', ticket_id=ticket.id)
        elif action == 'confirm_resolution' and ticket.status == 'Resolved':
            old_status = ticket.status
            ticket.employee_confirmed_resolution = True
            ticket.status = 'Closed'
            ticket.save()

            record_status_change(
                ticket,
                request.user,
                old_status,
                'Closed',
                'Employee confirmed resolution'
            )

            # Notify the assigned manager
            if ticket.assigned_to:
                Notification.objects.create(
                    recipient=ticket.assigned_to,
                    message=(
                        f'Employee confirmed resolution of ticket '
                        f'{ticket.ticket_number}. The ticket is now Closed.'
                    )
                )

            messages.success(request, 'Resolution confirmed. Ticket closed.')
            return redirect('employee_ticket_detail', ticket_id=ticket.id)
        elif action == 'reopen':
            reason = request.POST.get('reopen_reason', '').strip()
            if not reason:
                messages.error(request, 'Please explain why the ticket needs to be reopened.')
            else:
                old_status = ticket.status
                ticket.reopen_reason = reason
                ticket.employee_confirmed_resolution = False
                ticket.status = 'Reopened'
                ticket.save()
                record_status_change(ticket, request.user, old_status, 'Reopened', reason)
                if ticket.assigned_to:
                    Notification.objects.create(recipient=ticket.assigned_to, message=f'Ticket {ticket.ticket_number} was reopened by the employee.')
                messages.success(request, 'Ticket reopened successfully.')
                return redirect('employee_ticket_detail', ticket_id=ticket.id)
        else:
            messages.error(request, 'Please enter a reply or choose a valid action.')
    ticket_messages = ticket.messages.select_related('sender').order_by('created_date')
    return render(request, 'tickets/employee_ticket_detail.html', {
        'ticket': ticket, 'ticket_messages': ticket_messages,
        'status_history': ticket.status_history.select_related('changed_by'),
    })
