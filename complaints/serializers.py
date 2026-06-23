from rest_framework import serializers
from .models import Complaint


class ComplaintSerializer(serializers.ModelSerializer):

    tenant_name = serializers.CharField(
        source='tenant.full_name',
        read_only=True
    )

    class Meta:
        model = Complaint
        fields = "__all__"