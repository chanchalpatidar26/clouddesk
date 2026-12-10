from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """CloudDesk user. Django's normal user + a role field."""

    class Role(models.TextChoices):
        EMPLOYEE = 'employee', 'Employee'
        AGENT = 'agent', 'IT Support Agent'
        ADMIN = 'admin', 'Admin / Manager'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.EMPLOYEE,
    )

    def save(self, *args, **kwargs):
        # A superuser is always an Admin, so the sidebar shows admin menus.
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    def __str__(self):
        return self.get_full_name() or self.username
