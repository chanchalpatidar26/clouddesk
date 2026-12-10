from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CommentForm, TicketForm, TicketUpdateForm
from .models import Notification, Ticket
from .notifications import notify

# Text shown to the requester when the status changes to these values.
STATUS_MESSAGES = {
    'resolved': 'has been resolved. Please check the fix and tell us if the problem continues.',
    'closed': 'has been closed.',
}


@login_required
def ticket_list(request):
    tickets = Ticket.objects.select_related('requester', 'assigned_to')

    # Employees see only their own tickets. Agents and admins see all.
    if request.user.role == 'employee':
        tickets = tickets.filter(requester=request.user)

    status = request.GET.get('status', '')
    priority = request.GET.get('priority', '')
    query = request.GET.get('q', '').strip()
    assigned = 'me' if request.GET.get('assigned') == 'me' else ''

    # "Assigned to Me" shows only tickets assigned to the logged-in user.
    if assigned:
        tickets = tickets.filter(assigned_to=request.user)
    if status:
        tickets = tickets.filter(status=status)
    if priority:
        tickets = tickets.filter(priority=priority)
    if query:
        tickets = tickets.filter(Q(title__icontains=query) | Q(description__icontains=query))

    paginator = Paginator(tickets, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    # Keep the filters in the Next / Previous links
    params = request.GET.copy()
    params.pop('page', None)

    return render(request, 'ticket_list.html', {
        'page_obj': page_obj,
        'status': status,
        'priority': priority,
        'query': query,
        'assigned': assigned,
        'status_choices': Ticket.Status.choices,
        'priority_choices': Ticket.Priority.choices,
        'querystring': params.urlencode(),
    })


@login_required
def ticket_create(request):
    if request.method == 'POST':
        form = TicketForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.requester = request.user   # the logged-in user
            ticket.save()
            messages.success(request, f'Ticket {ticket.ticket_number} created successfully.')
            return redirect('tickets:list')
    else:
        form = TicketForm()

    return render(request, 'ticket_form.html', {'form': form})


@login_required
def ticket_detail(request, pk):
    tickets = Ticket.objects.select_related('requester', 'assigned_to')

    # An employee can open only their own tickets (others show "not found").
    if request.user.role == 'employee':
        tickets = tickets.filter(requester=request.user)

    ticket = get_object_or_404(tickets, pk=pk)

    # Only agents and admins can change status, priority and assignee.
    can_manage = request.user.role in ('agent', 'admin')

    form = TicketUpdateForm(instance=ticket) if can_manage else None
    comment_form = CommentForm()

    if request.method == 'POST':
        if 'add_comment' in request.POST:
            # Anyone who can open the ticket can comment on it.
            comment_form = CommentForm(request.POST)
            if comment_form.is_valid():
                comment = comment_form.save(commit=False)
                comment.ticket = ticket
                comment.author = request.user
                comment.save()

                # Tell the requester and the assignee (but not the commenter).
                name = request.user.get_full_name() or request.user.username
                notify(
                    [ticket.requester, ticket.assigned_to], ticket,
                    f'{name} commented on {ticket.ticket_number}.', request.user,
                )
                messages.success(request, 'Comment added.')
                return redirect('tickets:detail', pk=ticket.pk)
        else:
            if not can_manage:
                raise PermissionDenied

            # Remember the old values so we can tell what changed.
            old_status = ticket.status
            old_assignee_id = ticket.assigned_to_id

            form = TicketUpdateForm(request.POST, instance=ticket)
            if form.is_valid():
                form.save()

                if ticket.status != old_status:
                    text = STATUS_MESSAGES.get(ticket.status, f'is now {ticket.get_status_display()}.')
                    notify([ticket.requester], ticket, f'Your ticket {ticket.ticket_number} {text}', request.user)

                if ticket.assigned_to_id != old_assignee_id:
                    notify(
                        [ticket.assigned_to], ticket,
                        f'Ticket {ticket.ticket_number} has been assigned to you.', request.user,
                    )

                messages.success(request, f'Ticket {ticket.ticket_number} updated.')
                return redirect('tickets:detail', pk=ticket.pk)

    return render(request, 'ticket_detail.html', {
        'ticket': ticket,
        'form': form,
        'can_manage': can_manage,
        'comment_form': comment_form,
        'comments': ticket.comments.select_related('author'),
    })


@login_required
def notification_list(request):
    if request.method == 'POST':
        # "Mark all as read" button
        request.user.notifications.filter(is_read=False).update(is_read=True)
        return redirect('tickets:notifications')

    notifications = request.user.notifications.select_related('ticket')
    paginator = Paginator(notifications, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'notifications.html', {'page_obj': page_obj})


@login_required
def notification_open(request, pk):
    # Mark one notification as read and go to its ticket.
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    notification.is_read = True
    notification.save(update_fields=['is_read'])
    return redirect('tickets:detail', pk=notification.ticket_id)