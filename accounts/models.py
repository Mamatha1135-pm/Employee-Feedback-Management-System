from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):

    USER_TYPES = [
        ('Admin', 'Admin'),
        ('Employee', 'Employee'),
        ('Manager_HR', 'Manager / HR'),
    ]

    email = models.EmailField(unique=True)

    name = models.CharField(max_length=150)

    mobile = models.CharField(max_length=15)

    user_type = models.CharField(
        max_length=20,
        choices=USER_TYPES,
        default='Employee'
    )

    department = models.ForeignKey(
        'departments.Department',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    designation = models.CharField(
        max_length=100,
        blank=True
    )

    joining_date = models.DateField(
        null=True,
        blank=True
    )

    registered_date = models.DateTimeField(
        auto_now_add=True
    )

    admin_approval_status = models.CharField(
        max_length=20,
        choices=[
            ('Not Required', 'Not Required'),
            ('Pending', 'Pending'),
            ('Approved', 'Approved'),
            ('Rejected', 'Rejected'),
        ],
        default='Not Required'
    )

    USERNAME_FIELD = 'email'

    REQUIRED_FIELDS = ['username', 'name', 'mobile']

    def __str__(self):
        return self.email
