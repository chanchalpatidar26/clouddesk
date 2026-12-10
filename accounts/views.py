from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ProfileForm, RegisterForm, StyledPasswordChangeForm
from .models import User


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard:home')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)   # sign the new employee in straight away
            messages.success(request, 'Welcome to CloudDesk! Your account has been created.')
            return redirect('dashboard:home')
    else:
        form = RegisterForm()

    return render(request, 'register.html', {'form': form})


@login_required
def user_list(request):
    # Only admins can see users and change roles.
    if request.user.role != 'admin':
        raise PermissionDenied

    if request.method == 'POST':
        target = get_object_or_404(User, pk=request.POST.get('user_id'))
        role = request.POST.get('role')

        if target == request.user:
            messages.error(request, 'You cannot change your own role.')
        elif role not in User.Role.values:
            messages.error(request, 'Invalid role.')
        else:
            target.role = role
            target.save()
            name = target.get_full_name() or target.username
            messages.success(request, f'{name} is now {target.get_role_display()}.')
        return redirect('accounts:users')

    users = User.objects.annotate(ticket_count=Count('tickets_created')).order_by('username')

    query = request.GET.get('q', '').strip()
    role_filter = request.GET.get('role', '')

    if query:
        users = users.filter(
            Q(username__icontains=query) | Q(first_name__icontains=query)
            | Q(last_name__icontains=query) | Q(email__icontains=query)
        )
    if role_filter:
        users = users.filter(role=role_filter)

    paginator = Paginator(users, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)

    return render(request, 'users.html', {
        'page_obj': page_obj,
        'query': query,
        'role_filter': role_filter,
        'role_choices': User.Role.choices,
        'querystring': params.urlencode(),
    })


@login_required
def settings_page(request):
    profile_form = ProfileForm(instance=request.user)
    password_form = StyledPasswordChangeForm(request.user)

    if request.method == 'POST':
        if 'save_profile' in request.POST:
            profile_form = ProfileForm(request.POST, instance=request.user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, 'Your profile has been updated.')
                return redirect('accounts:settings')
        elif 'change_password' in request.POST:
            password_form = StyledPasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)   # keep the user signed in
                messages.success(request, 'Your password has been changed.')
                return redirect('accounts:settings')

    return render(request, 'settings.html', {
        'profile_form': profile_form,
        'password_form': password_form,
    })