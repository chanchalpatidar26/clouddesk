from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from support.models import Article
from tickets.models import Comment, Notification, Ticket

# username, first name, last name, role
DEMO_USERS = [
    ('demo_admin', 'Anita', 'Rao', 'admin'),
    ('demo_agent1', 'Rahul', 'Verma', 'agent'),
    ('demo_agent2', 'Priya', 'Sharma', 'agent'),
    ('demo_emp1', 'Amit', 'Singh', 'employee'),
    ('demo_emp2', 'Neha', 'Gupta', 'employee'),
    ('demo_emp3', 'Karan', 'Mehta', 'employee'),
]

TICKETS = [
    {
        'title': 'VPN not connecting',
        'description': 'The company VPN client fails with "Authentication failed" since this morning. '
                       'I am working from home and cannot reach the internal servers.',
        'category': 'network', 'priority': 'critical', 'status': 'progress',
        'requester': 'demo_emp1', 'assignee': 'demo_agent1', 'days_ago': 1,
        'comments': [
            ('demo_agent1', 'Your account was locked after failed sign-ins. I have unlocked it, please try again in five minutes.'),
            ('demo_emp1', 'Thanks, trying now.'),
        ],
    },
    {
        'title': 'Laptop not starting',
        'description': 'My laptop shows a black screen when I press the power button. '
                       'The power light is on but nothing appears on the display.',
        'category': 'hardware', 'priority': 'high', 'status': 'open',
        'requester': 'demo_emp2', 'assignee': None, 'days_ago': 0,
        'comments': [],
    },
    {
        'title': 'Email password reset',
        'description': 'My email account is locked after three wrong attempts. Please reset my password.',
        'category': 'access', 'priority': 'low', 'status': 'resolved',
        'requester': 'demo_emp3', 'assignee': 'demo_agent2', 'days_ago': 4,
        'comments': [
            ('demo_agent2', 'Password reset link sent to your registered mobile. Please confirm it works.'),
        ],
    },
    {
        'title': 'Printer offline on floor 2',
        'description': 'The shared printer near reception shows Offline on all computers in our team. '
                       'Print jobs are stuck in the queue.',
        'category': 'hardware', 'priority': 'medium', 'status': 'pending',
        'requester': 'demo_emp1', 'assignee': 'demo_agent2', 'days_ago': 3,
        'comments': [
            ('demo_agent2', 'Waiting for the vendor to replace the network card. Expected by Friday.'),
        ],
    },
    {
        'title': 'Request for Office license',
        'description': 'I joined the finance team and need Microsoft Office installed on my workstation. '
                       'My manager has approved this.',
        'category': 'software', 'priority': 'low', 'status': 'closed',
        'requester': 'demo_emp2', 'assignee': 'demo_agent1', 'days_ago': 9,
        'comments': [
            ('demo_agent1', 'License assigned and Office installed. Closing this ticket.'),
        ],
    },
    {
        'title': 'Outlook keeps crashing on startup',
        'description': 'Outlook closes by itself a few seconds after opening since the last update.',
        'category': 'software', 'priority': 'high', 'status': 'progress',
        'requester': 'demo_emp3', 'assignee': 'demo_agent1', 'days_ago': 2,
        'comments': [
            ('demo_agent1', 'Please send the exact error message if one appears. I am trying a repair of the installation.'),
        ],
    },
    {
        'title': 'Wi-Fi drops in meeting room B',
        'description': 'The Wi-Fi disconnects every 10 to 15 minutes during video calls in meeting room B.',
        'category': 'network', 'priority': 'medium', 'status': 'open',
        'requester': 'demo_emp1', 'assignee': None, 'days_ago': 1,
        'comments': [],
    },
    {
        'title': 'Need access to the shared finance folder',
        'description': 'Please give me read access to the shared Finance folder for the monthly reports.',
        'category': 'access', 'priority': 'medium', 'status': 'resolved',
        'requester': 'demo_emp2', 'assignee': 'demo_agent2', 'days_ago': 6,
        'comments': [
            ('demo_agent2', 'Access granted after manager approval. Please check and confirm.'),
        ],
    },
    {
        'title': 'Monitor flickering',
        'description': 'My second monitor flickers every few minutes. The cable looks fine.',
        'category': 'hardware', 'priority': 'low', 'status': 'open',
        'requester': 'demo_emp3', 'assignee': None, 'days_ago': 0,
        'comments': [],
    },
    {
        'title': 'Cannot receive emails from external senders',
        'description': 'I am not receiving emails from outside the company since yesterday, '
                       'but internal emails work.',
        'category': 'email', 'priority': 'critical', 'status': 'open',
        'requester': 'demo_emp2', 'assignee': 'demo_agent1', 'days_ago': 0,
        'comments': [
            ('demo_agent1', 'Looking into the mail filter rules now.'),
        ],
    },
    {
        'title': 'Install Python on my workstation',
        'description': 'I need Python 3.12 installed for the data team scripts.',
        'category': 'software', 'priority': 'low', 'status': 'resolved',
        'requester': 'demo_emp1', 'assignee': 'demo_agent1', 'days_ago': 12,
        'comments': [
            ('demo_agent1', 'Python 3.12 installed. Please confirm it works for you.'),
        ],
    },
    {
        'title': 'Keyboard keys not working',
        'description': 'Several keys on my keyboard have stopped responding.',
        'category': 'hardware', 'priority': 'medium', 'status': 'closed',
        'requester': 'demo_emp3', 'assignee': 'demo_agent2', 'days_ago': 15,
        'comments': [
            ('demo_agent2', 'Replacement keyboard handed over at the IT desk.'),
        ],
    },
]

ARTICLES = [
    {
        'title': 'How to reset your VPN password',
        'category': 'network',
        'content': '1. Open the CloudDesk self-service portal in your browser.\n'
                   '2. Click "Forgot password" below the sign-in button.\n'
                   '3. Enter your work email and the verification code sent to you.\n'
                   '4. Choose a new password with at least 12 characters, then reconnect the VPN client.\n\n'
                   'If it still fails, raise a ticket with the error message.',
    },
    {
        'title': 'Printer shows offline: quick fixes',
        'category': 'hardware',
        'content': '1. Check that the printer is switched on and shows no error on its display.\n'
                   '2. Make sure the printer cable or Wi-Fi connection is working.\n'
                   '3. On your computer, open Printers & scanners and clear any stuck print jobs.\n'
                   '4. Restart the printer, wait one minute, then print a test page.\n\n'
                   'If the printer is still offline, raise a ticket with the printer name and floor.',
    },
    {
        'title': 'How to request new software',
        'category': 'software',
        'content': '1. Check the Software Centre first. Many approved apps can be installed directly.\n'
                   '2. If the app is not listed, get approval from your manager by email.\n'
                   '3. Raise a ticket in the Software category and attach the approval email.\n'
                   '4. The IT team will install the app and update the ticket once it is done.',
    },
    {
        'title': 'Wi-Fi keeps disconnecting: what to try',
        'category': 'network',
        'content': '1. Turn Wi-Fi off and on again on your laptop.\n'
                   '2. Forget the office network and connect again with your work account.\n'
                   '3. Move closer to an access point and check if the problem continues.\n'
                   '4. Restart your laptop to refresh the network driver.\n\n'
                   'If it keeps happening, raise a ticket and mention the room or floor.',
    },
    {
        'title': 'How to set up company email on your phone',
        'category': 'email',
        'content': '1. Install the Outlook app from your phone store.\n'
                   '2. Tap Add account and enter your work email address.\n'
                   '3. Sign in with your work password and approve the security prompt.\n'
                   '4. Allow the app to manage your calendar and contacts if you want them synced.',
    },
]


class Command(BaseCommand):
    help = 'Create demo users, tickets, comments, notifications and Knowledge Base articles.'

    def add_arguments(self, parser):
        parser.add_argument('--password', default='Demo@12345', help='Password for all demo users.')
        parser.add_argument('--reset', action='store_true', help='Delete the existing demo data first.')

    @transaction.atomic
    def handle(self, *args, **options):
        usernames = [row[0] for row in DEMO_USERS]

        if options['reset']:
            # Deleting a demo user also deletes their tickets, comments and notifications.
            Article.objects.filter(title__in=[a['title'] for a in ARTICLES]).delete()
            User.objects.filter(username__in=usernames).delete()
            self.stdout.write('Old demo data removed.')
        elif User.objects.filter(username__in=usernames).exists():
            self.stdout.write(self.style.WARNING('Demo data already exists. Use --reset to rebuild it.'))
            return

        users = {}
        for username, first_name, last_name, role in DEMO_USERS:
            users[username] = User.objects.create_user(
                username=username,
                password=options['password'],
                first_name=first_name,
                last_name=last_name,
                email=f'{username}@example.com',
                role=role,
            )

        now = timezone.now()

        for row in TICKETS:
            ticket = Ticket.objects.create(
                title=row['title'],
                description=row['description'],
                category=row['category'],
                priority=row['priority'],
                status=row['status'],
                requester=users[row['requester']],
                assigned_to=users.get(row['assignee']),
            )

            # Spread the tickets over the past weeks so the dashboard looks real.
            created = now - timedelta(days=row['days_ago'], hours=2)
            finished = row['status'] in ('resolved', 'closed')
            updated = min(now, created + timedelta(days=1)) if finished else created
            Ticket.objects.filter(pk=ticket.pk).update(created_at=created, updated_at=updated)

            for index, (author, body) in enumerate(row['comments'], start=1):
                comment = Comment.objects.create(ticket=ticket, author=users[author], body=body)
                Comment.objects.filter(pk=comment.pk).update(created_at=created + timedelta(hours=index))

            if row['status'] == 'resolved':
                Notification.objects.create(
                    user=users[row['requester']],
                    ticket=ticket,
                    message=f'Your ticket {ticket.ticket_number} has been resolved. '
                            'Please check the fix and tell us if the problem continues.',
                )

        for item in ARTICLES:
            Article.objects.create(
                title=item['title'],
                category=item['category'],
                content=item['content'],
                author=users['demo_agent1'],
            )

        self.stdout.write(self.style.SUCCESS('Demo data created.'))
        self.stdout.write(f"Password for every demo user: {options['password']}")
        for username, first_name, last_name, role in DEMO_USERS:
            self.stdout.write(f'  {username:<12} {role:<9} {first_name} {last_name}')