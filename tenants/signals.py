from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from properties.models import Bed

from .models import Tenant


@receiver(pre_save, sender=Tenant)
def store_previous_bed(sender, instance, **kwargs):
    if not instance.pk:
        instance._previous_bed_id = None
        return
    instance._previous_bed_id = (
        Tenant.objects.filter(pk=instance.pk)
        .values_list('bed_id', flat=True)
        .first()
    )


@receiver(post_save, sender=Tenant)
def sync_bed_status(sender, instance, **kwargs):
    previous_bed_id = getattr(instance, '_previous_bed_id', None)
    if previous_bed_id and previous_bed_id != instance.bed_id:
        Bed.objects.filter(pk=previous_bed_id).update(status='VACANT')

    if not instance.bed_id:
        return

    status = 'OCCUPIED' if instance.status == 'ACTIVE' else 'VACANT'
    Bed.objects.filter(pk=instance.bed_id).update(status=status)


@receiver(post_delete, sender=Tenant)
def vacate_bed_on_delete(sender, instance, **kwargs):
    if instance.bed_id:
        Bed.objects.filter(pk=instance.bed_id).update(status='VACANT')
