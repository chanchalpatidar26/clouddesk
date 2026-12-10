from .models import Notification


def notify(users, ticket, message, actor):
    """Create a notification for each user, except the person who did the action."""
    seen = set()
    for user in users:
        if user is None or user == actor or user.pk in seen:
            continue
        seen.add(user.pk)
        Notification.objects.create(user=user, ticket=ticket, message=message)