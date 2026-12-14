from django.contrib import admin
from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'recipient',
        'message',
        'is_read',
        'created_date',
    )

    list_filter = (
        'is_read',
        'created_date',
    )

    search_fields = (
        'recipient__email',
        'message',
    )
