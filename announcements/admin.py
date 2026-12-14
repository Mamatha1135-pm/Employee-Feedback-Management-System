from django.contrib import admin
from .models import Announcement

@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'audience', 'department', 'is_published', 'created_date')
    list_filter = ('audience', 'department', 'is_published', 'created_date')
    search_fields = ('title', 'content')
    readonly_fields = ('created_date', 'updated_date')
