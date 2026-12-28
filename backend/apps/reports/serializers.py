from rest_framework import serializers
from apps.reports.models import NsaUnderCategory


class NsaUnderCategorySerializer(serializers.ModelSerializer):
    usage_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = NsaUnderCategory
        fields = [
            "id",
            "name",
            "sort_order",
            "is_active",
            "usage_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "usage_count", "created_at", "updated_at"]

    def validate_name(self, value: str) -> str:
        cleaned = (value or "").strip()
        if not cleaned:
            raise serializers.ValidationError("Nama kategori wajib diisi.")
        qs = NsaUnderCategory.objects.filter(name__iexact=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Kategori dengan nama tersebut sudah ada.")
        return cleaned


class NsaPublishRequestSerializer(serializers.Serializer):
    bulan_go_list = serializers.ListField(
        child=serializers.CharField(),
        allow_empty=False,
    )
    periode_spd_monthly = serializers.DateField()
    periode_spd_weekly_list = serializers.ListField(
        child=serializers.DateField(),
        required=False,
        allow_empty=True,
        default=list,
    )
    periode_pnl = serializers.DateField()
    periode_evaluasi = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class NsaUnderStoreItemUpdateSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    category_id = serializers.IntegerField(allow_null=True, required=False)
    penjelasan_action_plan = serializers.CharField(
        allow_blank=True, required=False, default=""
    )


class NsaUnderStoreBulkUpdateSerializer(serializers.Serializer):
    items = NsaUnderStoreItemUpdateSerializer(many=True, allow_empty=False)


class NsaInvestmentReportRequestSerializer(serializers.Serializer):
    bulan_go_list = serializers.ListField(
        child=serializers.CharField(),
        allow_empty=False,
    )
    periode_spd_monthly = serializers.DateField()
    periode_pnl = serializers.DateField()
