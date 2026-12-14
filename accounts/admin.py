from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import User


class CustomUserCreationForm(UserCreationForm):

    class Meta:
        model = User
        fields = (
            'username',
            'email',
            'name',
            'mobile',
            'user_type',
            'department',
            'designation',
            'joining_date',
        )


class CustomUserChangeForm(UserChangeForm):

    class Meta:
        model = User
        fields = '__all__'


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    model = User
    add_form = CustomUserCreationForm
    form = CustomUserChangeForm

    list_display = (
        'username',
        'email',
        'name',
        'mobile',
        'user_type',
        'department',
        'is_active'
    )

    list_filter = (
        'user_type',
        'is_active',
        'department'
    )

    search_fields = (
        'username',
        'email',
        'name',
        'mobile'
    )

    fieldsets = UserAdmin.fieldsets + (
        ('Employee Details', {
            'fields': (
                'name',
                'mobile',
                'user_type',
                'department',
                'designation',
                'joining_date',
            )
        }),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'username',
                'email',
                'name',
                'mobile',
                'user_type',
                'department',
                'designation',
                'joining_date',
                'password1',
                'password2',
            ),
        }),
    )
