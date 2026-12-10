from rest_framework import serializers


class RoutePlanRequestSerializer(serializers.Serializer):
    start = serializers.CharField(max_length=255)
    finish = serializers.CharField(max_length=255)
    initial_fuel_gallons = serializers.FloatField(min_value=0, max_value=50, default=50)
    corridor_miles = serializers.FloatField(min_value=1, max_value=50, default=10)
