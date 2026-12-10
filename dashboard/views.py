from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import render

from tickets.models import Ticket

User = get_user_model()

ACTIVE_STATUSES = [Ticket.Status.OPEN, Ticket.Status.PROGRESS, Ticket.Status.PENDING]
DONE_STATUSES = [Ticket.Status.RESOLVED, Ticket.Status.CLOSED]


@login_required
def home(request):
    tickets = Ticket.objects.select_related('requester', 'assigned_to')

    # Employees see numbers for their own tickets only.
    if request.user.role == 'employee':
        tickets = tickets.filter(requester=request.user)

    context = {
        'total': tickets.count(),
        'open_count': tickets.filter(status=Ticket.Status.OPEN).count(),
        'progress_count': tickets.filter(status=Ticket.Status.PROGRESS).count(),
        'resolved_count': tickets.filter(status=Ticket.Status.RESOLVED).count(),
        'recent_tickets': tickets[:5],
    }
    return render(request, 'home.html', context)


def build_rows(field, choices, total):
    """Count tickets for each choice of a field and add a percent for the bars."""
    counts = dict(Ticket.objects.order_by().values_list(field).annotate(n=Count('id')))
    rows = []
    for value, label in choices:
        n = counts.get(value, 0)
        percent = round(n * 100 / total) if total else 0
        rows.append({'label': label, 'count': n, 'percent': percent})
    return rows


@login_required
def reports(request):
    # Only admins can see reports.
    if request.user.role != 'admin':
        raise PermissionDenied

    total = Ticket.objects.count()
    active = Ticket.objects.filter(status__in=ACTIVE_STATUSES)

    agents = User.objects.filter(role__in=['agent', 'admin']).annotate(
        assigned=Count('tickets_assigned'),
        active_count=Count('tickets_assigned', filter=Q(tickets_assigned__status__in=ACTIVE_STATUSES)),
        done_count=Count('tickets_assigned', filter=Q(tickets_assigned__status__in=DONE_STATUSES)),
    ).order_by('-assigned', 'username')

    return render(request, 'reports.html', {
        'total': total,
        'active': active.count(),
        'unassigned': active.filter(assigned_to__isnull=True).count(),
        'critical': active.filter(priority=Ticket.Priority.CRITICAL).count(),
        'status_rows': build_rows('status', Ticket.Status.choices, total),
        'priority_rows': build_rows('priority', Ticket.Priority.choices, total),
        'category_rows': build_rows('category', Ticket.Category.choices, total),
        'agents': agents,
    })