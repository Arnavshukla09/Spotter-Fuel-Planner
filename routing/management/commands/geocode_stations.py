import csv
import time
from io import StringIO

import httpx
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from routing.models import FuelStation


class Command(BaseCommand):
    help = "Enrich imported US stations with cached Census coordinates in batches."

    def add_arguments(self, parser):
        parser.add_argument("--batch-size", type=int, default=1000)
        parser.add_argument("--sleep", type=float, default=0.2)
        parser.add_argument("--retry-failed", action="store_true")

    def handle(self, *args, **options):
        batch_size = options["batch_size"]
        if not 1 <= batch_size <= 10000:
            raise CommandError("batch-size must be between 1 and 10,000")
        processed = matched = 0
        last_processed_id = 0
        while True:
            pending = FuelStation.objects.filter(latitude__isnull=True, pk__gt=last_processed_id)
            if options["retry_failed"]:
                pending = pending.filter(geocode_precision__in=("no_match", "invalid_match"))
            else:
                pending = pending.filter(geocode_attempted_at__isnull=True)
            rows = list(pending.order_by("id")[:batch_size])
            if not rows:
                break
            addresses = StringIO()
            writer = csv.writer(addresses)
            for station in rows:
                writer.writerow([station.pk, station.address, station.city, station.state, ""])
            try:
                response = httpx.post(
                    "https://geocoding.geo.census.gov/geocoder/locations/addressbatch",
                    params={"benchmark": "Public_AR_Current"},
                    files={
                        "addressFile": (
                            "fuel-stations.csv",
                            addresses.getvalue().encode("utf-8"),
                            "text/csv",
                        )
                    },
                    timeout=60,
                )
                response.raise_for_status()
                results = {row[0]: row for row in csv.reader(StringIO(response.text)) if len(row) >= 6}
            except (httpx.HTTPError, csv.Error) as exc:
                raise CommandError(f"Census batch geocoding failed: {exc}") from exc

            timestamp = timezone.now()
            for station in rows:
                match = results.get(str(station.pk))
                station.geocode_attempted_at = timestamp
                if match and match[2] == "Match":
                    try:
                        station.longitude, station.latitude = map(float, match[5].split(","))
                    except (ValueError, IndexError):
                        station.geocode_precision = "invalid_match"
                    else:
                        station.geocode_precision = match[3].lower()
                        matched += 1
                else:
                    station.geocode_precision = "no_match"
                station.save(
                    update_fields=(
                        "latitude",
                        "longitude",
                        "geocode_precision",
                        "geocode_attempted_at",
                        "imported_at",
                    )
                )
            processed += len(rows)
            last_processed_id = rows[-1].pk
            self.stdout.write(f"Processed {processed}; geocoded {matched}.")
            time.sleep(options["sleep"])

        self.stdout.write(
            self.style.SUCCESS(
                f"Geocoded {matched} of {processed} observations. Use --retry-failed to retry unmatched observations."
            )
        )
