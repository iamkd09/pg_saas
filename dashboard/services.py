from datetime import date

from django.db.models import Count, Q

from accounts.permissions import (
    ROLE_MANAGER,
    ROLE_OWNER,
    ROLE_TENANT,
    is_super_admin,
)
from complaints.models import Complaint
from organizations.models import Organization
from properties.models import Bed, Property
from rents.models import Rent
from tenants.models import Tenant


def _user_summary(user):
    organization = None
    if user.organization_id:
        organization = {
            'id': user.organization_id,
            'name': user.organization.name,
        }
    return {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'phone_number': user.phone_number,
        'role': user.role,
        'organization': organization,
    }


def _occupancy_stats(organization=None):
    beds = Bed.objects.all()
    if organization is not None:
        beds = beds.filter(room__property__organization=organization)

    stats = beds.aggregate(
        total=Count('id'),
        occupied=Count('id', filter=Q(status='OCCUPIED')),
        vacant=Count('id', filter=Q(status='VACANT')),
    )
    total = stats['total'] or 0
    occupied = stats['occupied'] or 0
    occupancy_rate = round((occupied / total) * 100, 1) if total else 0.0
    return {
        'total_beds': total,
        'occupied': occupied,
        'vacant': stats['vacant'] or 0,
        'occupancy_rate': occupancy_rate,
    }


def _tenant_stats(organization=None):
    tenants = Tenant.objects.all()
    if organization is not None:
        tenants = tenants.filter(organization=organization)
    stats = tenants.aggregate(
        active=Count('id', filter=Q(status='ACTIVE')),
        left=Count('id', filter=Q(status='LEFT')),
    )
    return {
        'active': stats['active'] or 0,
        'left': stats['left'] or 0,
    }


def _complaint_stats(organization=None, tenant=None):
    complaints = Complaint.objects.all()
    if organization is not None:
        complaints = complaints.filter(tenant__organization=organization)
    if tenant is not None:
        complaints = complaints.filter(tenant=tenant)
    stats = complaints.aggregate(
        open=Count('id', filter=Q(status='OPEN')),
        in_progress=Count('id', filter=Q(status='IN_PROGRESS')),
        resolved=Count('id', filter=Q(status='RESOLVED')),
        total=Count('id'),
    )
    return {
        'open': stats['open'] or 0,
        'in_progress': stats['in_progress'] or 0,
        'resolved': stats['resolved'] or 0,
        'total': stats['total'] or 0,
    }


def _rent_stats(organization=None, tenant=None):
    rents = Rent.objects.all()
    if organization is not None:
        rents = rents.filter(tenant__organization=organization)
    if tenant is not None:
        rents = rents.filter(tenant=tenant)

    current_month = date.today().replace(day=1)
    stats = rents.aggregate(
        pending=Count('id', filter=Q(status='PENDING')),
        overdue=Count('id', filter=Q(status='OVERDUE')),
        paid=Count('id', filter=Q(status='PAID')),
        partial=Count('id', filter=Q(status='PARTIAL')),
        paid_this_month=Count(
            'id',
            filter=Q(status='PAID', rent_month=current_month),
        ),
    )
    return {
        'pending': stats['pending'] or 0,
        'overdue': stats['overdue'] or 0,
        'paid': stats['paid'] or 0,
        'partial': stats['partial'] or 0,
        'paid_this_month': stats['paid_this_month'] or 0,
    }


def _serialize_complaint(complaint):
    return {
        'id': complaint.id,
        'title': complaint.title,
        'status': complaint.status,
        'tenant_name': complaint.tenant.full_name,
        'created_at': complaint.created_at,
    }


def _serialize_tenant(tenant):
    return {
        'id': tenant.id,
        'full_name': tenant.full_name,
        'phone_number': tenant.phone_number,
        'status': tenant.status,
        'monthly_rent': tenant.monthly_rent,
        'joining_date': tenant.joining_date,
    }


def _serialize_bed_location(tenant):
    if not tenant.bed_id:
        return None

    bed = tenant.bed
    room = bed.room
    property_obj = room.property
    return {
        'bed_number': bed.bed_number,
        'bed_status': bed.status,
        'room_number': room.room_number,
        'floor_number': room.floor_number,
        'property': {
            'id': property_obj.id,
            'name': property_obj.name,
            'address': property_obj.address,
        },
    }


def _serialize_current_rent(tenant):
    current_month = date.today().replace(day=1)
    rent = (
        Rent.objects.filter(tenant=tenant, rent_month=current_month)
        .order_by('-created_at')
        .first()
    )
    if rent is None:
        return None
    return {
        'id': rent.id,
        'rent_month': rent.rent_month,
        'amount': rent.amount,
        'amount_paid': rent.amount_paid,
        'due_date': rent.due_date,
        'paid_date': rent.paid_date,
        'status': rent.status,
        'late_fee': rent.late_fee,
    }


def get_tenant_for_user(user):
    if hasattr(user, 'tenant_profile'):
        try:
            profile = user.tenant_profile
            if profile is not None:
                return profile
        except Tenant.DoesNotExist:
            pass

    if not user.organization_id:
        return None

    return Tenant.objects.filter(
        organization_id=user.organization_id,
        phone_number=user.phone_number,
        status='ACTIVE',
    ).first()


def build_super_admin_homepage(user):
    return {
        'role': user.role,
        'user': _user_summary(user),
        'dashboard': {
            'organizations': Organization.objects.count(),
            'properties': Property.objects.count(),
            'occupancy': _occupancy_stats(),
            'tenants': _tenant_stats(),
            'complaints': _complaint_stats(),
            'rents': _rent_stats(),
        },
    }


def build_organization_homepage(user):
    organization = user.organization
    if organization is None:
        return {
            'role': user.role,
            'user': _user_summary(user),
            'organization': None,
            'dashboard': None,
            'message': 'No organization assigned to this account.',
        }

    complaints = Complaint.objects.filter(
        tenant__organization=organization,
    ).select_related('tenant').order_by('-created_at')[:5]
    tenants = Tenant.objects.filter(
        organization=organization,
    ).order_by('-created_at')[:5]

    return {
        'role': user.role,
        'user': _user_summary(user),
        'organization': {
            'id': organization.id,
            'name': organization.name,
            'created_at': organization.created_at,
        },
        'dashboard': {
            'properties': Property.objects.filter(organization=organization).count(),
            'occupancy': _occupancy_stats(organization),
            'tenants': _tenant_stats(organization),
            'complaints': _complaint_stats(organization),
            'rents': _rent_stats(organization),
        },
        'recent_complaints': [_serialize_complaint(c) for c in complaints],
        'recent_tenants': [_serialize_tenant(t) for t in tenants],
    }


def build_tenant_homepage(user):
    tenant = get_tenant_for_user(user)
    if tenant is None:
        return {
            'role': user.role,
            'user': _user_summary(user),
            'tenant_profile': None,
            'current_rent': None,
            'complaints': None,
            'recent_complaints': [],
            'message': 'No active tenant profile linked to this account.',
        }

    complaints = Complaint.objects.filter(
        tenant=tenant,
    ).order_by('-created_at')[:5]

    return {
        'role': user.role,
        'user': _user_summary(user),
        'tenant_profile': {
            'id': tenant.id,
            'full_name': tenant.full_name,
            'phone_number': tenant.phone_number,
            'email': tenant.email,
            'status': tenant.status,
            'monthly_rent': tenant.monthly_rent,
            'security_deposit': tenant.security_deposit,
            'joining_date': tenant.joining_date,
            'leaving_date': tenant.leaving_date,
            'location': _serialize_bed_location(tenant),
        },
        'current_rent': _serialize_current_rent(tenant),
        'complaints': _complaint_stats(tenant=tenant),
        'recent_complaints': [_serialize_complaint(c) for c in complaints],
    }


def build_homepage(user):
    if is_super_admin(user):
        return build_super_admin_homepage(user)
    if user.role in (ROLE_OWNER, ROLE_MANAGER):
        return build_organization_homepage(user)
    if user.role == ROLE_TENANT:
        return build_tenant_homepage(user)
    return None
