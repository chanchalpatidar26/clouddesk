from django.test import TestCase, override_settings
from django.urls import reverse

from .models import User

VALID = {
    'username': 'newuser',
    'first_name': 'New',
    'last_name': 'User',
    'email': 'new@example.com',
    'password1': 'S7rong-Pass!42',
    'password2': 'S7rong-Pass!42',
}


class RegistrationTests(TestCase):
    def test_register_creates_employee(self):
        response = self.client.post(reverse('accounts:register'), VALID)
        self.assertRedirects(response, reverse('dashboard:home'))
        self.assertEqual(User.objects.get(username='newuser').role, 'employee')

    def test_role_cannot_be_chosen_during_signup(self):
        self.client.post(reverse('accounts:register'), dict(VALID, role='admin'))
        self.assertEqual(User.objects.get(username='newuser').role, 'employee')

    @override_settings(ALLOWED_EMAIL_DOMAIN='company.com')
    def test_email_domain_is_enforced(self):
        response = self.client.post(reverse('accounts:register'), VALID)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='newuser').exists())

    def test_duplicate_email_is_rejected(self):
        User.objects.create_user(username='old', email='new@example.com', password='x12345678')
        response = self.client.post(reverse('accounts:register'), VALID)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='newuser').exists())


class UserManagementTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username='boss', password='pass12345', role='admin')
        self.emp = User.objects.create_user(username='emp', password='pass12345', role='employee')
        self.url = reverse('accounts:users')

    def test_login_required(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)

    def test_employee_is_forbidden(self):
        self.client.login(username='emp', password='pass12345')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_admin_can_see_users(self):
        self.client.login(username='boss', password='pass12345')
        response = self.client.get(self.url)
        self.assertContains(response, 'emp')

    def test_admin_can_promote_employee_to_agent(self):
        self.client.login(username='boss', password='pass12345')
        response = self.client.post(self.url, {'user_id': self.emp.pk, 'role': 'agent'})
        self.assertRedirects(response, self.url)
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.role, 'agent')

    def test_admin_cannot_change_own_role(self):
        self.client.login(username='boss', password='pass12345')
        self.client.post(self.url, {'user_id': self.admin.pk, 'role': 'employee'})
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, 'admin')

    def test_invalid_role_is_ignored(self):
        self.client.login(username='boss', password='pass12345')
        self.client.post(self.url, {'user_id': self.emp.pk, 'role': 'superhero'})
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.role, 'employee')

    def test_non_admin_cannot_change_roles(self):
        self.client.login(username='emp', password='pass12345')
        response = self.client.post(self.url, {'user_id': self.emp.pk, 'role': 'admin'})
        self.assertEqual(response.status_code, 403)
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.role, 'employee')

        

class SettingsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='emp', password='OldPass-123!', email='emp@example.com', role='employee',
        )
        User.objects.create_user(username='other', password='x12345678', email='other@example.com')
        self.url = reverse('accounts:settings')

    def test_login_required(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)

    def test_user_can_update_profile(self):
        self.client.login(username='emp', password='OldPass-123!')
        response = self.client.post(self.url, {
            'save_profile': '1',
            'first_name': 'Emp',
            'last_name': 'Loyee',
            'email': 'new@example.com',
        })
        self.assertRedirects(response, self.url)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Emp')
        self.assertEqual(self.user.email, 'new@example.com')

    def test_email_used_by_someone_else_is_rejected(self):
        self.client.login(username='emp', password='OldPass-123!')
        response = self.client.post(self.url, {
            'save_profile': '1',
            'first_name': 'Emp',
            'last_name': 'Loyee',
            'email': 'other@example.com',
        })
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'emp@example.com')

    def test_role_cannot_be_changed_here(self):
        self.client.login(username='emp', password='OldPass-123!')
        self.client.post(self.url, {
            'save_profile': '1',
            'first_name': 'Emp',
            'last_name': 'Loyee',
            'email': 'emp@example.com',
            'role': 'admin',
        })
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, 'employee')

    def test_user_can_change_password(self):
        self.client.login(username='emp', password='OldPass-123!')
        response = self.client.post(self.url, {
            'change_password': '1',
            'old_password': 'OldPass-123!',
            'new_password1': 'N3w-Strong-Pass!',
            'new_password2': 'N3w-Strong-Pass!',
        })
        self.assertRedirects(response, self.url)
        self.client.logout()
        self.assertTrue(self.client.login(username='emp', password='N3w-Strong-Pass!'))

    def test_wrong_old_password_is_rejected(self):
        self.client.login(username='emp', password='OldPass-123!')
        response = self.client.post(self.url, {
            'change_password': '1',
            'old_password': 'not-my-password',
            'new_password1': 'N3w-Strong-Pass!',
            'new_password2': 'N3w-Strong-Pass!',
        })
        self.assertEqual(response.status_code, 200)
        self.client.logout()
        self.assertTrue(self.client.login(username='emp', password='OldPass-123!'))