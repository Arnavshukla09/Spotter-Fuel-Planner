from django.db import models


class FuelStation(models.Model):
    source_row_key = models.CharField(max_length=80, unique=True)
    source_station_id = models.CharField(max_length=40)
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=120)
    state = models.CharField(max_length=2)
    rack_id = models.CharField(max_length=40, blank=True)
    price_per_gallon = models.DecimalField(max_digits=11, decimal_places=8)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    geocode_precision = models.CharField(max_length=40, blank=True)
    geocode_attempted_at = models.DateTimeField(null=True, blank=True)
    observation_count = models.PositiveIntegerField(default=1)
    imported_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("state", "city", "name", "id")
        indexes = [
            models.Index(fields=("state", "city")),
            models.Index(fields=("latitude", "longitude")),
        ]

    def __str__(self):
        return f"{self.name}, {self.city}, {self.state}"


# Create your models here.
