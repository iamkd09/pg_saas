from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from organizations.models import Organization

User = get_user_model()


class LoginTests(TestCase):

    def setUp(self):
        self.org = Organization.objects.create(name='Test Org')
        self.user = User.objects.create_user(
            username='owner_user',
            email='owner.user@yopmail.com',
            password='SecurePass123',
            phone_number='9000000001',
            role='OWNER',
            organization=self.org,
        )
        self.client = APIClient()

    def test_login_with_username(self):
        response = self.client.post(
            '/api/login/',
            {'username': 'owner_user', 'password': 'SecurePass123'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_login_with_email_field(self):
        response = self.client.post(
            '/api/login/',
            {'email': 'owner.user@yopmail.com', 'password': 'SecurePass123'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)

    def test_login_with_email_in_username_field(self):
        response = self.client.post(
            '/api/login/',
            {'username': 'owner.user@yopmail.com', 'password': 'SecurePass123'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)

    def test_login_with_wrong_password_fails(self):
        response = self.client.post(
            '/api/login/',
            {'username': 'owner_user', 'password': 'wrong'},
            format='json',
        )
        self.assertEqual(response.status_code, 401)

    def test_login_without_username_or_email_fails(self):
        response = self.client.post(
            '/api/login/',
            {'password': 'SecurePass123'},
            format='json',
        )
        self.assertEqual(response.status_code, 400)
