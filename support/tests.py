from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from .models import Article


class KnowledgeBaseTests(TestCase):
    def setUp(self):
        self.emp = User.objects.create_user(username='emp', password='pass12345', role='employee')
        self.agent = User.objects.create_user(username='agent', password='pass12345', role='agent')
        Article.objects.create(
            title='Reset your VPN password',
            content='Open the portal and click Forgot password.',
            category='network',
            author=self.agent,
        )
        Article.objects.create(
            title='Install Office',
            content='Use the software centre.',
            category='software',
            author=self.agent,
        )

    def test_login_required(self):
        response = self.client.get(reverse('support:list'))
        self.assertEqual(response.status_code, 302)

    def test_employee_can_read_articles(self):
        self.client.login(username='emp', password='pass12345')
        response = self.client.get(reverse('support:list'))
        self.assertContains(response, 'Reset your VPN password')

    def test_search_filters_articles(self):
        self.client.login(username='emp', password='pass12345')
        response = self.client.get(reverse('support:list'), {'q': 'VPN'})
        self.assertContains(response, 'Reset your VPN password')
        self.assertNotContains(response, 'Install Office')

    def test_employee_cannot_create_article(self):
        self.client.login(username='emp', password='pass12345')
        response = self.client.get(reverse('support:create'))
        self.assertEqual(response.status_code, 403)

    def test_agent_can_create_article(self):
        self.client.login(username='agent', password='pass12345')
        response = self.client.post(reverse('support:create'), {
            'title': 'New guide',
            'category': 'email',
            'content': 'Step one. Step two.',
        })
        self.assertRedirects(response, reverse('support:list'))
        article = Article.objects.get(title='New guide')
        self.assertEqual(article.author, self.agent)