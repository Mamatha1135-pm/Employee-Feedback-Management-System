from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django import forms
from django.http import HttpResponseForbidden
from django.shortcuts import render, get_object_or_404, redirect

from .models import Announcement


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = [
            'title',
            'content',
            'audience',
            'department',
            'is_published',
        ]


def admin_required(request):
    return request.user.user_type == 'Admin'


@login_required
def announcement_list(request):
    user = request.user

    announcements = Announcement.objects.filter(
        is_published=True,
        audience__in=['All', user.user_type]
    )

    if user.user_type != 'Admin':
        announcements = announcements.filter(
            models_q_department(user.department)
        )

    return render(request, 'announcements/announcement_list.html', {
        'announcements': announcements,
    })


def models_q_department(department):
    from django.db.models import Q
    return Q(department__isnull=True) | Q(department=department)


@login_required
def announcement_detail(request, announcement_id):
    announcement = get_object_or_404(
        Announcement,
        id=announcement_id,
        is_published=True
    )

    if request.user.user_type != 'Admin':
        if announcement.audience not in ['All', request.user.user_type]:
            return HttpResponseForbidden('You cannot view this announcement.')

        if announcement.department_id and announcement.department_id != request.user.department_id:
            return HttpResponseForbidden('You cannot view this announcement.')

    return render(request, 'announcements/announcement_detail.html', {
        'announcement': announcement
    })


@login_required
def announcement_manage(request):
    if not admin_required(request):
        return HttpResponseForbidden('Admin access only.')

    announcements = Announcement.objects.all()

    return render(request, 'announcements/announcement_manage.html', {
        'announcements': announcements
    })


@login_required
def announcement_create(request):
    if not admin_required(request):
        return HttpResponseForbidden('Admin access only.')

    form = AnnouncementForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        announcement = form.save(commit=False)
        announcement.created_by = request.user
        announcement.save()

        messages.success(request, 'Announcement created successfully.')
        return redirect('announcement_manage')

    return render(request, 'announcements/announcement_form.html', {
        'form': form,
        'page_title': 'Create Announcement'
    })


@login_required
def announcement_edit(request, announcement_id):
    if not admin_required(request):
        return HttpResponseForbidden('Admin access only.')

    announcement = get_object_or_404(Announcement, id=announcement_id)
    form = AnnouncementForm(request.POST or None, instance=announcement)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Announcement updated successfully.')
        return redirect('announcement_manage')

    return render(request, 'announcements/announcement_form.html', {
        'form': form,
        'page_title': 'Edit Announcement'
    })


@login_required
def announcement_toggle_publish(request, announcement_id):
    if not admin_required(request):
        return HttpResponseForbidden('Admin access only.')

    if request.method != 'POST':
        return HttpResponseForbidden('Invalid request.')

    announcement = get_object_or_404(Announcement, id=announcement_id)
    announcement.is_published = not announcement.is_published
    announcement.save()

    messages.success(request, 'Announcement publication status updated.')
    return redirect('announcement_manage')


@login_required
def announcement_delete(request, announcement_id):
    if not admin_required(request):
        return HttpResponseForbidden('Admin access only.')

    announcement = get_object_or_404(Announcement, id=announcement_id)

    if request.method == 'POST':
        announcement.delete()
        messages.success(request, 'Announcement deleted successfully.')
        return redirect('announcement_manage')

    return render(request, 'announcements/announcement_confirm_delete.html', {
        'announcement': announcement
    })