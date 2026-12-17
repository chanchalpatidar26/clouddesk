from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from accounts.models import User
from support.models import Article
from tickets.models import Notification, Ticket


def run_seed(*args):
    call_command('seed_demo', *args, stdout=StringIO())


class SeedDemoTests(TestCase):
    def test_creates_demo_users_tickets_and_articles(self):
        run_seed()
        self.assertEqual(User.objects.filter(username__startswith='demo_').count(), 6)
        self.assertEqual(Ticket.objects.count(), 12)
        self.assertEqual(Article.objects.count(), 5)
        self.assertEqual(User.objects.get(username='demo_agent1').role, 'agent')

    def test_running_twice_does_not_duplicate(self):
        run_seed()
        run_seed()
        self.assertEqual(Ticket.objects.count(), 12)

    def test_reset_rebuilds_the_demo_data(self):
        run_seed()
        run_seed('--reset')
        self.assertEqual(User.objects.filter(username__startswith='demo_').count(), 6)
        self.assertEqual(Ticket.objects.count(), 12)
        self.assertEqual(Article.objects.count(), 5)

    def test_demo_password_can_be_chosen(self):
        run_seed('--password', 'Chosen-Pass-77!')
        self.assertTrue(self.client.login(username='demo_emp1', password='Chosen-Pass-77!'))

    def test_resolved_tickets_notify_their_requester(self):
        run_seed()
        self.assertGreater(Notification.objects.filter(is_read=False).count(), 0)