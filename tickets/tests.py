from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from .models import Ticket


class TicketModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='emp', password='pass12345')

    def make_ticket(self):
        return Ticket.objects.create(
            title='Laptop not starting',
            description='Black screen on boot.',
            requester=self.user,
        )

    def test_new_ticket_defaults(self):
        ticket = self.make_ticket()
        self.assertEqual(ticket.status, Ticket.Status.OPEN)
        self.assertEqual(ticket.priority, Ticket.Priority.MEDIUM)
        self.assertIsNone(ticket.assigned_to)

    def test_ticket_number_format(self):
        ticket = self.make_ticket()
        self.assertEqual(ticket.ticket_number, f'CD-{1000 + ticket.pk}')


class TicketListTests(TestCase):
    def setUp(self):
        self.emp1 = User.objects.create_user(username='emp1', password='pass12345', role='employee')
        self.emp2 = User.objects.create_user(username='emp2', password='pass12345', role='employee')
        self.agent = User.objects.create_user(username='agent', password='pass12345', role='agent')
        Ticket.objects.create(title='Emp1 ticket', description='x', requester=self.emp1)
        Ticket.objects.create(
            title='Emp2 resolved ticket', description='x',
            requester=self.emp2, status=Ticket.Status.RESOLVED,
        )

    def test_login_required(self):
        response = self.client.get(reverse('tickets:list'))
        self.assertEqual(response.status_code, 302)

    def test_employee_sees_only_own_tickets(self):
        self.client.login(username='emp1', password='pass12345')
        response = self.client.get(reverse('tickets:list'))
        self.assertContains(response, 'Emp1 ticket')
        self.assertNotContains(response, 'Emp2 resolved ticket')

    def test_agent_sees_all_tickets(self):
        self.client.login(username='agent', password='pass12345')
        response = self.client.get(reverse('tickets:list'))
        self.assertContains(response, 'Emp1 ticket')
        self.assertContains(response, 'Emp2 resolved ticket')

    def test_status_filter(self):
        self.client.login(username='agent', password='pass12345')
        response = self.client.get(reverse('tickets:list'), {'status': 'resolved'})
        self.assertContains(response, 'Emp2 resolved ticket')
        self.assertNotContains(response, 'Emp1 ticket')


class TicketCreateTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='emp', password='pass12345', role='employee')

    def test_login_required(self):
        response = self.client.get(reverse('tickets:create'))
        self.assertEqual(response.status_code, 302)

    def test_create_ticket_sets_requester_and_status(self):
        self.client.login(username='emp', password='pass12345')
        response = self.client.post(reverse('tickets:create'), {
            'title': 'Mouse not working',
            'description': 'The USB mouse is not detected.',
            'category': 'hardware',
            'priority': 'low',
        })
        self.assertRedirects(response, reverse('tickets:list'))
        ticket = Ticket.objects.get()
        self.assertEqual(ticket.requester, self.user)
        self.assertEqual(ticket.status, Ticket.Status.OPEN)

    def test_title_is_required(self):
        self.client.login(username='emp', password='pass12345')
        response = self.client.post(reverse('tickets:create'), {
            'title': '',
            'description': 'No title given.',
            'category': 'other',
            'priority': 'medium',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Ticket.objects.count(), 0)


        

class TicketDetailTests(TestCase):
    def setUp(self):
        self.emp1 = User.objects.create_user(username='emp1', password='pass12345', role='employee')
        self.emp2 = User.objects.create_user(username='emp2', password='pass12345', role='employee')
        self.agent = User.objects.create_user(username='agent', password='pass12345', role='agent')
        self.ticket = Ticket.objects.create(
            title='Emp1 ticket', description='Details here', requester=self.emp1,
        )
        self.url = reverse('tickets:detail', args=[self.ticket.pk])

    def test_login_required(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)

    def test_owner_can_view_ticket(self):
        self.client.login(username='emp1', password='pass12345')
        response = self.client.get(self.url)
        self.assertContains(response, 'Emp1 ticket')

    def test_other_employee_gets_404(self):
        self.client.login(username='emp2', password='pass12345')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 404)

    def test_agent_can_view_any_ticket(self):
        self.client.login(username='agent', password='pass12345')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

        

class TicketManageTests(TestCase):
    def setUp(self):
        self.emp = User.objects.create_user(username='emp', password='pass12345', role='employee')
        self.agent = User.objects.create_user(username='agent', password='pass12345', role='agent')
        self.ticket = Ticket.objects.create(title='Printer jam', description='x', requester=self.emp)
        self.url = reverse('tickets:detail', args=[self.ticket.pk])

    def test_agent_can_update_status_priority_and_assignee(self):
        self.client.login(username='agent', password='pass12345')
        response = self.client.post(self.url, {
            'status': 'progress',
            'priority': 'high',
            'assigned_to': self.agent.pk,
        })
        self.assertRedirects(response, self.url)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, 'progress')
        self.assertEqual(self.ticket.priority, 'high')
        self.assertEqual(self.ticket.assigned_to, self.agent)

    def test_employee_cannot_update_ticket(self):
        self.client.login(username='emp', password='pass12345')
        response = self.client.post(self.url, {
            'status': 'closed',
            'priority': 'low',
            'assigned_to': '',
        })
        self.assertEqual(response.status_code, 403)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, 'open')

    def test_ticket_cannot_be_assigned_to_an_employee(self):
        self.client.login(username='agent', password='pass12345')
        response = self.client.post(self.url, {
            'status': 'open',
            'priority': 'medium',
            'assigned_to': self.emp.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertIsNone(self.ticket.assigned_to)


        

class TicketCommentTests(TestCase):
    def setUp(self):
        self.emp1 = User.objects.create_user(username='emp1', password='pass12345', role='employee')
        self.emp2 = User.objects.create_user(username='emp2', password='pass12345', role='employee')
        self.agent = User.objects.create_user(username='agent', password='pass12345', role='agent')
        self.ticket = Ticket.objects.create(title='Printer jam', description='x', requester=self.emp1)
        self.url = reverse('tickets:detail', args=[self.ticket.pk])

    def test_owner_can_add_comment(self):
        self.client.login(username='emp1', password='pass12345')
        response = self.client.post(self.url, {'add_comment': '1', 'body': 'Any update on this?'})
        self.assertRedirects(response, self.url)
        comment = self.ticket.comments.get()
        self.assertEqual(comment.author, self.emp1)
        self.assertEqual(comment.body, 'Any update on this?')

    def test_agent_comment_is_shown_on_the_page(self):
        self.client.login(username='agent', password='pass12345')
        self.client.post(self.url, {'add_comment': '1', 'body': 'We are checking the printer.'})
        response = self.client.get(self.url)
        self.assertContains(response, 'We are checking the printer.')

    def test_other_employee_cannot_comment(self):
        self.client.login(username='emp2', password='pass12345')
        response = self.client.post(self.url, {'add_comment': '1', 'body': 'Sneaky comment'})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.ticket.comments.count(), 0)

    def test_empty_comment_is_rejected(self):
        self.client.login(username='emp1', password='pass12345')
        response = self.client.post(self.url, {'add_comment': '1', 'body': ''})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.ticket.comments.count(), 0)


        

class AssignedToMeTests(TestCase):
    def setUp(self):
        self.emp = User.objects.create_user(username='emp', password='pass12345', role='employee')
        self.agent1 = User.objects.create_user(username='agent1', password='pass12345', role='agent')
        self.agent2 = User.objects.create_user(username='agent2', password='pass12345', role='agent')
        Ticket.objects.create(title='Mine one', description='x', requester=self.emp, assigned_to=self.agent1)
        Ticket.objects.create(title='Theirs one', description='x', requester=self.emp, assigned_to=self.agent2)
        Ticket.objects.create(title='Nobody yet', description='x', requester=self.emp)

    def test_agent_sees_only_assigned_tickets(self):
        self.client.login(username='agent1', password='pass12345')
        response = self.client.get(reverse('tickets:list'), {'assigned': 'me'})
        self.assertContains(response, 'Mine one')
        self.assertNotContains(response, 'Theirs one')
        self.assertNotContains(response, 'Nobody yet')

    def test_all_tickets_still_shows_everything(self):
        self.client.login(username='agent1', password='pass12345')
        response = self.client.get(reverse('tickets:list'))
        self.assertContains(response, 'Mine one')
        self.assertContains(response, 'Theirs one')
        self.assertContains(response, 'Nobody yet')


        

class NotificationTests(TestCase):
    def setUp(self):
        self.emp = User.objects.create_user(username='emp', password='pass12345', role='employee')
        self.agent = User.objects.create_user(username='agent', password='pass12345', role='agent')
        self.boss = User.objects.create_user(username='boss', password='pass12345', role='admin')
        self.ticket = Ticket.objects.create(title='Printer jam', description='x', requester=self.emp)
        self.url = reverse('tickets:detail', args=[self.ticket.pk])

    def test_requester_is_notified_when_ticket_is_resolved(self):
        self.client.login(username='agent', password='pass12345')
        self.client.post(self.url, {'status': 'resolved', 'priority': 'medium', 'assigned_to': ''})
        note = self.emp.notifications.get()
        self.assertIn('resolved', note.message)
        self.assertFalse(note.is_read)

    def test_assignee_is_notified_when_ticket_is_assigned(self):
        self.client.login(username='boss', password='pass12345')
        self.client.post(self.url, {'status': 'open', 'priority': 'medium', 'assigned_to': self.agent.pk})
        note = self.agent.notifications.get()
        self.assertIn('assigned to you', note.message)

    def test_comment_notifies_the_other_person_only(self):
        self.client.login(username='agent', password='pass12345')
        self.client.post(self.url, {'add_comment': '1', 'body': 'We are on it.'})
        self.assertEqual(self.emp.notifications.count(), 1)
        self.assertEqual(self.agent.notifications.count(), 0)

    def test_opening_a_notification_marks_it_read(self):
        note = self.emp.notifications.create(ticket=self.ticket, message='Hello')
        self.client.login(username='emp', password='pass12345')
        response = self.client.get(reverse('tickets:notification_open', args=[note.pk]))
        self.assertRedirects(response, self.url)
        note.refresh_from_db()
        self.assertTrue(note.is_read)

    def test_cannot_open_someone_elses_notification(self):
        note = self.emp.notifications.create(ticket=self.ticket, message='Hello')
        self.client.login(username='agent', password='pass12345')
        response = self.client.get(reverse('tickets:notification_open', args=[note.pk]))
        self.assertEqual(response.status_code, 404)

    def test_mark_all_as_read(self):
        self.emp.notifications.create(ticket=self.ticket, message='One')
        self.emp.notifications.create(ticket=self.ticket, message='Two')
        self.client.login(username='emp', password='pass12345')
        self.client.post(reverse('tickets:notifications'))
        self.assertEqual(self.emp.notifications.filter(is_read=False).count(), 0)