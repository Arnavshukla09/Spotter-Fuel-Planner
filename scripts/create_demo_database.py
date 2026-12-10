"""Export a read-only snapshot of successfully geocoded fuel stations for Vercel."""

import os
import sqlite3
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]


def main():
    sys.path.insert(0, str(BASE_DIR))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    import django

    django.setup()

    from django.conf import settings

    from routing.models import FuelStation

    destination = settings.BASE_DIR / "deployment-data" / "fuel-stations.sqlite3"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.unlink(missing_ok=True)

    with sqlite3.connect(destination) as connection:
        connection.execute(
            """
            CREATE TABLE routing_fuelstation (
                id INTEGER PRIMARY KEY,
                source_row_key VARCHAR(80) NOT NULL UNIQUE,
                source_station_id VARCHAR(40) NOT NULL,
                name VARCHAR(255) NOT NULL,
                address VARCHAR(255) NOT NULL,
                city VARCHAR(120) NOT NULL,
                state VARCHAR(2) NOT NULL,
                rack_id VARCHAR(40) NOT NULL,
                price_per_gallon DECIMAL NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                geocode_precision VARCHAR(40) NOT NULL,
                geocode_attempted_at DATETIME,
                observation_count INTEGER NOT NULL,
                imported_at DATETIME NOT NULL
            )
            """
        )
        connection.execute(
            "CREATE INDEX routing_fue_state_217c0f_idx ON routing_fuelstation (state, city)"
        )
        connection.execute(
            "CREATE INDEX routing_fue_latitud_6dc999_idx ON routing_fuelstation (latitude, longitude)"
        )

        rows = FuelStation.objects.filter(latitude__isnull=False, longitude__isnull=False).values_list(
            "id",
            "source_row_key",
            "source_station_id",
            "name",
            "address",
            "city",
            "state",
            "rack_id",
            "price_per_gallon",
            "latitude",
            "longitude",
            "geocode_precision",
            "geocode_attempted_at",
            "observation_count",
            "imported_at",
        )
        if not FuelStation.objects.filter(latitude__isnull=False, longitude__isnull=False).exists():
            raise RuntimeError("Geocode fuel stations before creating a deployment snapshot")
        connection.executemany(
            "INSERT INTO routing_fuelstation VALUES (" + ",".join("?" for _ in range(15)) + ")",
            (tuple(str(value) if value is not None else None for value in row) for row in rows),
        )
        count = connection.execute("SELECT count(*) FROM routing_fuelstation").fetchone()[0]

    destination.chmod(0o444)
    print(f"Exported {count} geocoded station observations to {destination.relative_to(settings.BASE_DIR)}")


if __name__ == "__main__":
    main()
