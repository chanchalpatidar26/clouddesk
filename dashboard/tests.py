from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from tickets.models import Ticket


class DashboardAccessTests(TestCase):
    def test_anonymous_user_is_sent_to_login(self):
        response = self.client.get(reverse('dashboard:home'))
        expected = f"{reverse('accounts:login')}?next={reverse('dashboard:home')}"
        self.assertRedirects(response, expected)

    def test_logged_in_user_sees_dashboard(self):
        User.objects.create_user(username='emp', password='pass12345')
        self.client.login(username='emp', password='pass12345')
        response = self.client.get(reverse('dashboard:home'))
        self.assertEqual(response.status_code, 200)


class DashboardCountTests(TestCase):
    def setUp(self):
        self.emp1 = User.objects.create_user(username='emp1', password='pass12345', role='employee')
        self.emp2 = User.objects.create_user(username='emp2', password='pass12345', role='employee')
        self.agent = User.objects.create_user(username='agent', password='pass12345', role='agent')
        Ticket.objects.create(title='A', description='x', requester=self.emp1)
        Ticket.objects.create(title='B', description='x', requester=self.emp2)

    def test_employee_counts_only_own_tickets(self):
        self.client.login(username='emp1', password='pass12345')
        response = self.client.get(reverse('dashboard:home'))
        self.assertEqual(response.context['total'], 1)

    def test_agent_counts_all_tickets(self):
        self.client.login(username='agent', password='pass12345')
        response = self.client.get(reverse('dashboard:home'))
        self.assertEqual(response.context['total'], 2)


class ReportsTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username='boss', password='pass12345', role='admin')
        self.agent = User.objects.create_user(username='agent', password='pass12345', role='agent')
        self.emp = User.objects.create_user(username='emp', password='pass12345', role='employee')
        Ticket.objects.create(
            title='A', description='x', requester=self.emp,
            priority=Ticket.Priority.CRITICAL,
        )
        Ticket.objects.create(
            title='B', description='x', requester=self.emp,
            status=Ticket.Status.RESOLVED, assigned_to=self.agent,
        )
        self.url = reverse('dashboard:reports')

    def test_login_required(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)

    def test_agent_and_employee_are_forbidden(self):
        for username in ('agent', 'emp'):
            self.client.login(username=username, password='pass12345')
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 403)

    def test_admin_sees_report_numbers(self):
        self.client.login(username='boss', password='pass12345')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total'], 2)
        self.assertEqual(response.context['active'], 1)
        self.assertEqual(response.context['unassigned'], 1)
        self.assertEqual(response.context['critical'], 1)