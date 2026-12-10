from django.conf import settings
from django.db import models

from tickets.models import Ticket


class Article(models.Model):
    title = models.CharField(max_length=200)
    category = models.CharField(
        max_length=20,
        choices=Ticket.Category.choices,
        default=Ticket.Category.OTHER,
    )
    content = models.TextField()
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='articles',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title