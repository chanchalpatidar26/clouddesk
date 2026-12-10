def notifications(request):
    """Makes the unread notification count available in every template."""
    if request.user.is_authenticated:
        return {'unread_count': request.user.notifications.filter(is_read=False).count()}
    return {'unread_count': 0}