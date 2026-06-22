from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from organizations.models import Organization
from properties.models import Property

User = get_user_model()


class PropertyOrganizationScopeTests(TestCase):

    def setUp(self):
        self.org_a = Organization.objects.create(name='Org A')
        self.org_b = Organization.objects.create(name='Org B')

        self.user_a = User.objects.create_user(
            username='owner_a',
            password='pass12345',
            phone_number='9000000001',
            role='OWNER',
            organization=self.org_a,
        )
        self.user_b = User.objects.create_user(
            username='owner_b',
            password='pass12345',
            phone_number='9000000002',
            role='OWNER',
            organization=self.org_b,
        )

        self.property_a = Property.objects.create(
            organization=self.org_a,
            name='PG A',
            address='Address A',
        )
        self.property_b = Property.objects.create(
            organization=self.org_b,
            name='PG B',
            address='Address B',
        )

        self.client = APIClient()

    def test_list_returns_only_own_organization_properties(self):
        self.client.force_authenticate(user=self.user_a)
        response = self.client.get('/api/properties/')

        self.assertEqual(response.status_code, 200)
        ids = {item['id'] for item in response.data['results']}
        self.assertEqual(ids, {self.property_a.id})

    def test_create_assigns_authenticated_users_organization(self):
        self.client.force_authenticate(user=self.user_a)
        response = self.client.post(
            '/api/properties/',
            {
                'name': 'New PG',
                'address': 'New Address',
                'total_floors': 2,
            },
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['organization'], self.org_a.id)

    def test_unauthenticated_request_is_rejected(self):
        response = self.client.get('/api/properties/')
        self.assertEqual(response.status_code, 401)
