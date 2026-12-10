from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import redirect, render

from tickets.models import Ticket

from .forms import ArticleForm
from .models import Article


@login_required
def article_list(request):
    articles = Article.objects.select_related('author')

    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '')

    if query:
        articles = articles.filter(Q(title__icontains=query) | Q(content__icontains=query))
    if category:
        articles = articles.filter(category=category)

    return render(request, 'article_list.html', {
        'articles': articles,
        'query': query,
        'category': category,
        'category_choices': Ticket.Category.choices,
        'can_write': request.user.role in ('agent', 'admin'),
    })


@login_required
def article_create(request):
    # Only agents and admins can write articles.
    if request.user.role not in ('agent', 'admin'):
        raise PermissionDenied

    if request.method == 'POST':
        form = ArticleForm(request.POST)
        if form.is_valid():
            article = form.save(commit=False)
            article.author = request.user
            article.save()
            messages.success(request, 'Article published.')
            return redirect('support:list')
    else:
        form = ArticleForm()

    return render(request, 'article_form.html', {'form': form})