from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from organizations.models import Notice, Organization
from tenants.models import Tenant

User = get_user_model()


class AdminApiTests(TestCase):

    def setUp(self):
        self.org = Organization.objects.create(name='Existing PG')
        self.admin = User.objects.create_user(
            username='superadmin',
            password='pass12345',
            phone_number='9000000000',
            role='SUPER_ADMIN',
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)

    def test_admin_creates_owner_for_existing_organization(self):
        response = self.client.post(
            '/api/admin/owners/',
            {
                'organization_id': self.org.id,
                'username': 'new_owner',
                'email': 'newowner@example.com',
                'password': 'SecurePass123',
                'phone_number': '9000000101',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['role'], 'OWNER')
        self.assertEqual(response.data['organization']['id'], self.org.id)

    def test_admin_lists_organizations(self):
        response = self.client.get('/api/admin/organizations/')
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.data['count'], 1)

    def test_admin_dashboard(self):
        response = self.client.get('/api/admin/dashboard/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('organizations', response.data)


class OwnerStaffApiTests(TestCase):

    def setUp(self):
        self.org = Organization.objects.create(name='Owner PG')
        self.owner = User.objects.create_user(
            username='owner1',
            password='pass12345',
            phone_number='9000000001',
            role='OWNER',
            organization=self.org,
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.owner)

    def test_owner_creates_manager(self):
        response = self.client.post(
            '/api/users/managers/',
            {
                'username': 'manager1',
                'email': 'manager@example.com',
                'password': 'SecurePass123',
                'phone_number': '9000000002',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['role'], 'MANAGER')

    def test_owner_creates_tenant_account(self):
        tenant = Tenant.objects.create(
            organization=self.org,
            full_name='Tenant One',
            phone_number='9000000003',
            emergency_contact_name='EC',
            emergency_contact_number='9000000099',
            joining_date='2025-01-01',
            monthly_rent='8000.00',
        )
        response = self.client.post(
            '/api/users/tenant-accounts/',
            {
                'tenant_id': tenant.id,
                'username': 'tenant1',
                'email': 'tenant@example.com',
                'password': 'SecurePass123',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['role'], 'TENANT')
        tenant.refresh_from_db()
        self.assertEqual(tenant.user.username, 'tenant1')

    def test_owner_creates_notice(self):
        response = self.client.post(
            '/api/notices/',
            {
                'title': 'Water shutdown',
                'message': 'Water will be unavailable from 2-4 PM.',
                'is_active': True,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Notice.objects.filter(organization=self.org).count(), 1)

    def test_owner_gets_organization_stats(self):
        response = self.client.get('/api/organization/stats/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['organization']['name'], 'Owner PG')

    def test_owner_updates_profile_and_password(self):
        profile_response = self.client.patch(
            '/api/profile/',
            {'first_name': 'Raj', 'last_name': 'Owner'},
            format='json',
        )
        self.assertEqual(profile_response.status_code, 200)
        self.assertEqual(profile_response.data['first_name'], 'Raj')

        password_response = self.client.post(
            '/api/profile/change-password/',
            {'current_password': 'pass12345', 'new_password': 'NewSecure123'},
            format='json',
        )
        self.assertEqual(password_response.status_code, 200)
