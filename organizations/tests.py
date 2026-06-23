from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from organizations.models import Organization
from properties.models import Bed, Property, Room
from rents.models import Rent
from tenants.models import Tenant

User = get_user_model()


class RegisterTests(TestCase):

    def setUp(self):
        self.client = APIClient()

    def test_register_creates_organization_and_owner(self):
        response = self.client.post(
            '/api/register/',
            {
                'organization_name': 'New PG',
                'username': 'new_owner',
                'email': 'owner@example.com',
                'password': 'SecurePass123',
                'phone_number': '9000000100',
                'first_name': 'New',
                'last_name': 'Owner',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertIn('access', response.data)
        self.assertEqual(response.data['user']['role'], 'OWNER')
        self.assertEqual(response.data['user']['organization']['name'], 'New PG')


class InventoryApiTests(TestCase):

    def setUp(self):
        self.org = Organization.objects.create(name='Org A')
        self.owner = User.objects.create_user(
            username='owner_a',
            password='pass12345',
            phone_number='9000000001',
            role='OWNER',
            organization=self.org,
        )
        self.property = Property.objects.create(
            organization=self.org,
            name='PG A',
            address='Address A',
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.owner)

    def test_create_room_and_bed(self):
        room_response = self.client.post(
            f'/api/properties/{self.property.id}/rooms/',
            {
                'room_number': '101',
                'floor_number': 1,
                'rent_amount': '8000.00',
                'capacity': 2,
            },
            format='json',
        )
        self.assertEqual(room_response.status_code, 201)
        room_id = room_response.data['id']

        bed_response = self.client.post(
            f'/api/rooms/{room_id}/beds/',
            {'bed_number': 'A'},
            format='json',
        )
        self.assertEqual(bed_response.status_code, 201)
        self.assertEqual(bed_response.data['status'], 'VACANT')


class TenantRentFlowTests(TestCase):

    def setUp(self):
        self.org = Organization.objects.create(name='Org A')
        self.owner = User.objects.create_user(
            username='owner_a',
            password='pass12345',
            phone_number='9000000001',
            role='OWNER',
            organization=self.org,
        )
        self.property = Property.objects.create(
            organization=self.org,
            name='PG A',
            address='Address A',
        )
        self.room = Room.objects.create(
            property=self.property,
            room_number='101',
            floor_number=1,
            rent_amount=Decimal('8000.00'),
            capacity=2,
        )
        self.bed = Bed.objects.create(room=self.room, bed_number='A', status='VACANT')
        self.client = APIClient()
        self.client.force_authenticate(user=self.owner)

    def test_tenant_assign_checkout_and_rent_payment(self):
        tenant_response = self.client.post(
            '/api/tenants/',
            {
                'bed': self.bed.id,
                'full_name': 'John Doe',
                'phone_number': '9000000003',
                'email': 'john@example.com',
                'emergency_contact_name': 'Jane',
                'emergency_contact_number': '9000000099',
                'joining_date': '2025-01-01',
                'monthly_rent': '8000.00',
                'status': 'ACTIVE',
            },
            format='json',
        )
        self.assertEqual(tenant_response.status_code, 201)
        tenant_id = tenant_response.data['id']

        rent_response = self.client.post(
            '/api/rents/generate-monthly/',
            {
                'rent_month': date.today().replace(day=1).isoformat(),
                'due_date': date.today().replace(day=5).isoformat(),
            },
            format='json',
        )
        self.assertEqual(rent_response.status_code, 201)
        rent_id = rent_response.data['rents'][0]['id']

        payment_response = self.client.post(
            f'/api/rents/{rent_id}/record-payment/',
            {'amount_paid': '8000.00'},
            format='json',
        )
        self.assertEqual(payment_response.status_code, 200)
        self.assertEqual(payment_response.data['status'], 'PAID')

        checkout_response = self.client.post(
            f'/api/tenants/{tenant_id}/checkout/',
            {},
            format='json',
        )
        self.assertEqual(checkout_response.status_code, 200)
        self.assertEqual(checkout_response.data['status'], 'LEFT')

        self.bed.refresh_from_db()
        self.assertEqual(self.bed.status, 'VACANT')
