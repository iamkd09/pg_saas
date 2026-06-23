from django.core.exceptions import ValidationError
from django.db import models

from organizations.models import Organization
from properties.models import Bed


class Tenant(models.Model):

    STATUS_CHOICES = (
        ('ACTIVE', 'Active'),
        ('LEFT', 'Left'),
    )

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE
    )

    user = models.OneToOneField(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tenant_profile',
    )

    bed = models.OneToOneField(
        Bed,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    full_name = models.CharField(max_length=255)

    phone_number = models.CharField(max_length=15)

    email = models.EmailField(
        blank=True,
        null=True
    )

    aadhaar_number = models.CharField(
        max_length=12,
        blank=True,
        null=True
    )

    emergency_contact_name = models.CharField(
        max_length=255
    )

    emergency_contact_number = models.CharField(
        max_length=15
    )

    joining_date = models.DateField()

    leaving_date = models.DateField(
        blank=True,
        null=True
    )

    security_deposit = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    monthly_rent = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ACTIVE'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def save(self, *args, **kwargs):

        if self.bed:
            active_on_bed = Tenant.objects.filter(
                bed=self.bed,
                status='ACTIVE',
            )
            if self.pk:
                active_on_bed = active_on_bed.exclude(pk=self.pk)
            if active_on_bed.exists():
                raise ValidationError('Bed already occupied')
        if self.bed:
            self.bed.status = "OCCUPIED"
            self.bed.save()

        super().save(*args, **kwargs)

    def __str__(self):
        return self.full_name