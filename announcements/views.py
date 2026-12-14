from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from .models import Announcement

@login_required
def announcement_list(request):
    user = request.user
    announcements = Announcement.objects.filter(is_published=True).filter(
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
    announcement = get_object_or_404(Announcement, id=announcement_id, is_published=True)
    if request.user.user_type != 'Admin':
        if announcement.audience not in ['All', request.user.user_type]:
            from django.http import HttpResponseForbidden
            return HttpResponseForbidden('You cannot view this announcement.')
        if announcement.department_id and announcement.department_id != request.user.department_id:
            from django.http import HttpResponseForbidden
            return HttpResponseForbidden('You cannot view this announcement.')
    return render(request, 'announcements/announcement_detail.html', {'announcement': announcement})
