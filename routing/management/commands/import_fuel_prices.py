import csv
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from routing.models import FuelStation

US_STATES = {
    "AL",
    "AK",
    "AZ",
    "AR",
    "CA",
    "CO",
    "CT",
    "DE",
    "FL",
    "GA",
    "HI",
    "ID",
    "IL",
    "IN",
    "IA",
    "KS",
    "KY",
    "LA",
    "ME",
    "MD",
    "MA",
    "MI",
    "MN",
    "MS",
    "MO",
    "MT",
    "NE",
    "NV",
    "NH",
    "NJ",
    "NM",
    "NY",
    "NC",
    "ND",
    "OH",
    "OK",
    "OR",
    "PA",
    "RI",
    "SC",
    "SD",
    "TN",
    "TX",
    "UT",
    "VT",
    "VA",
    "WA",
    "WV",
    "WI",
    "WY",
    "DC",
}


class Command(BaseCommand):
    help = "Import US fuel price observations from the assessment CSV."

    def add_arguments(self, parser):
        parser.add_argument("csv_path", nargs="?", default="fuel-prices-for-be-assessment.csv")
        parser.add_argument("--clear", action="store_true")

    def handle(self, *args, **options):
        path = Path(options["csv_path"])
        if not path.exists():
            raise CommandError(f"CSV does not exist: {path}")
        if options["clear"]:
            FuelStation.objects.all().delete()
        count = skipped = 0
        with path.open(encoding="utf-8-sig", newline="") as handle:
            for row_number, row in enumerate(csv.DictReader(handle), 2):
                state = row["State"].strip().upper()
                if state not in US_STATES:
                    skipped += 1
                    continue
                key = f"{row_number}:{row['OPIS Truckstop ID']}:{row['Rack ID']}"
                FuelStation.objects.update_or_create(
                    source_row_key=key,
                    defaults={
                        "source_station_id": row["OPIS Truckstop ID"].strip(),
                        "name": row["Truckstop Name"].strip(),
                        "address": row["Address"].strip(),
                        "city": row["City"].strip(),
                        "state": state,
                        "rack_id": row["Rack ID"].strip(),
                        "price_per_gallon": Decimal(row["Retail Price"].strip()),
                    },
                )
                count += 1
        self.stdout.write(self.style.SUCCESS(f"Imported {count} US observations; skipped {skipped} non-US rows."))
