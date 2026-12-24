from rest_framework import serializers


class WarRoomPublishRequestSerializer(serializers.Serializer):
    publish_date = serializers.DateField()
    region = serializers.CharField(max_length=30)
    periode_spd_monthly = serializers.DateField()
    periode_pnl = serializers.DateField()
    kdtks = serializers.ListField(
        child=serializers.CharField(max_length=20),
        allow_empty=False,
    )


class WarRoomStoreSubmitSerializer(serializers.Serializer):
    gps_bulan = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    evaluasi = serializers.CharField(allow_blank=True, required=False, default="")
    nama_kompetitor = serializers.CharField(max_length=150, allow_blank=True, required=False, default="")
    jarak_kompetitor_m = serializers.IntegerField(allow_null=True, required=False)
    est_spd_kompetitor = serializers.DecimalField(
        max_digits=18, decimal_places=2, allow_null=True, required=False
    )
