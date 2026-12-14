from django.db import models

#from django.db import models


class Department(models.Model):

    department_name = models.CharField(max_length=100)

    description = models.TextField(blank=True, null=True)

    created_date = models.DateTimeField(auto_now_add=True)

    status = models.BooleanField(default=True)

    def __str__(self):
        return self.department_name
