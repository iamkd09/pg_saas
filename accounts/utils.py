from django.contrib.auth import get_user_model

from accounts.permissions import ROLE_MANAGER, ROLE_OWNER, ROLE_TENANT

User = get_user_model()


def create_organization_user(
    *,
    organization,
    role,
    username,
    email,
    password,
    phone_number,
    first_name='',
    last_name='',
):
    if role not in (ROLE_OWNER, ROLE_MANAGER, ROLE_TENANT):
        raise ValueError(f'Unsupported role: {role}')
    return User.objects.create_user(
        username=username,
        email=email,
        password=password,
        phone_number=phone_number,
        first_name=first_name,
        last_name=last_name,
        role=role,
        organization=organization,
    )


def validate_unique_user_identifiers(username, email):
    errors = {}
    if User.objects.filter(username__iexact=username).exists():
        errors['username'] = 'This username is already taken.'
    if User.objects.filter(email__iexact=email).exists():
        errors['email'] = 'This email is already registered.'
    return errors
