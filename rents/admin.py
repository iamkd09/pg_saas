from django.contrib import admin
from .models import Rent


@admin.register(Rent)
class RentAdmin(admin.ModelAdmin):

    list_display = (
        'tenant',
        'rent_month',
        'amount',
        'status',
        'due_date',
        'paid_date'
    )

    list_filter = (
        'status',
    )

    search_fields = (
        'tenant__full_name',
    )