from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from complaints.models import Complaint
from organizations.models import Organization
from properties.models import Bed, Property, Room
from rents.models import Rent
from tenants.models import Tenant

User = get_user_model()


class HomepageTests(TestCase):

    def setUp(self):
        self.org = Organization.objects.create(name='Test PG Org')
        self.other_org = Organization.objects.create(name='Other Org')

        self.owner = User.objects.create_user(
            username='owner',
            password='pass12345',
            phone_number='9000000001',
            role='OWNER',
            organization=self.org,
        )
        self.manager = User.objects.create_user(
            username='manager',
            password='pass12345',
            phone_number='9000000002',
            role='MANAGER',
            organization=self.org,
        )
        self.tenant_user = User.objects.create_user(
            username='tenant_user',
            password='pass12345',
            phone_number='9000000003',
            role='TENANT',
            organization=self.org,
        )

        self.property = Property.objects.create(
            organization=self.org,
            name='Sunrise PG',
            address='123 Main St',
        )
        self.room = Room.objects.create(
            property=self.property,
            room_number='101',
            floor_number=1,
            rent_amount=Decimal('8000.00'),
            capacity=2,
        )
        self.bed = Bed.objects.create(
            room=self.room,
            bed_number='A',
            status='OCCUPIED',
        )
        self.tenant = Tenant.objects.create(
            organization=self.org,
            user=self.tenant_user,
            bed=self.bed,
            full_name='John Doe',
            phone_number='9000000003',
            email='john@example.com',
            emergency_contact_name='Jane Doe',
            emergency_contact_number='9000000099',
            joining_date=date(2025, 1, 1),
            monthly_rent=Decimal('8000.00'),
            status='ACTIVE',
        )
        self.complaint = Complaint.objects.create(
            tenant=self.tenant,
            title='Water leakage',
            description='Leak in bathroom',
            status='OPEN',
        )
        self.rent = Rent.objects.create(
            tenant=self.tenant,
            rent_month=date.today().replace(day=1),
            amount=Decimal('8000.00'),
            due_date=date.today().replace(day=5),
            status='PENDING',
        )

        self.client = APIClient()

    def test_unauthenticated_request_is_rejected(self):
        response = self.client.get('/api/homepage/')
        self.assertEqual(response.status_code, 401)

    def test_owner_receives_organization_dashboard(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.get('/api/homepage/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['role'], 'OWNER')
        self.assertEqual(response.data['organization']['name'], 'Test PG Org')
        self.assertEqual(response.data['dashboard']['properties'], 1)
        self.assertEqual(response.data['dashboard']['occupancy']['total_beds'], 1)
        self.assertEqual(response.data['dashboard']['tenants']['active'], 1)
        self.assertEqual(response.data['dashboard']['complaints']['open'], 1)
        self.assertEqual(len(response.data['recent_complaints']), 1)
        self.assertEqual(len(response.data['recent_tenants']), 1)

    def test_manager_receives_organization_dashboard(self):
        self.client.force_authenticate(user=self.manager)
        response = self.client.get('/api/homepage/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['role'], 'MANAGER')
        self.assertIn('dashboard', response.data)
        self.assertEqual(response.data['dashboard']['properties'], 1)

    def test_tenant_receives_personal_dashboard(self):
        self.client.force_authenticate(user=self.tenant_user)
        response = self.client.get('/api/homepage/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['role'], 'TENANT')
        self.assertEqual(response.data['tenant_profile']['full_name'], 'John Doe')
        self.assertEqual(
            response.data['tenant_profile']['location']['property']['name'],
            'Sunrise PG',
        )
        self.assertEqual(response.data['current_rent']['status'], 'PENDING')
        self.assertEqual(response.data['complaints']['open'], 1)
        self.assertEqual(len(response.data['recent_complaints']), 1)

    def test_tenant_without_profile_returns_message(self):
        orphan_user = User.objects.create_user(
            username='orphan_tenant',
            password='pass12345',
            phone_number='9000000098',
            role='TENANT',
            organization=self.org,
        )
        self.client.force_authenticate(user=orphan_user)
        response = self.client.get('/api/homepage/')

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data['tenant_profile'])
        self.assertIn('message', response.data)
