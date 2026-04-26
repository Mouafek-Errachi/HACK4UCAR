from __future__ import annotations

import math
import os
import time
from datetime import datetime, timezone

import psycopg

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/faculty_kpi")
INTERVAL_SEC = int(os.getenv("ENERGY_STREAM_INTERVAL_SEC", "15"))


def ensure_table(cur: psycopg.Cursor) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS kpi_energy_realtime (
            event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            faculty_id UUID NOT NULL REFERENCES dim_faculty(faculty_id) ON DELETE CASCADE,
            recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            energy_kwh DECIMAL(10,3) NOT NULL,
            co2_kg DECIMAL(10,3) NOT NULL,
            temperature_c DECIMAL(5,2),
            occupancy_pct DECIMAL(5,2)
        );
        CREATE INDEX IF NOT EXISTS idx_kpi_energy_rt_time ON kpi_energy_realtime(recorded_at);
        CREATE INDEX IF NOT EXISTS idx_kpi_energy_rt_faculty ON kpi_energy_realtime(faculty_id);
        """
    )


def load_faculties(cur: psycopg.Cursor) -> list[tuple[str, str]]:
    cur.execute("SELECT faculty_id::text, faculty_name FROM dim_faculty ORDER BY faculty_name")
    return [(row[0], row[1]) for row in cur.fetchall()]


def generate_interval_values(faculty_idx: int, now_utc: datetime) -> tuple[float, float, float, float]:
    hour = now_utc.hour + (now_utc.minute / 60)
    daily_load = 0.65 + 0.35 * math.sin(((hour - 7) / 24) * 2 * math.pi)
    wave = 0.15 * math.sin((now_utc.timestamp() / 1200) + faculty_idx)
    baseline = 7.5 + faculty_idx * 1.1
    interval_scale = INTERVAL_SEC / 60
    energy = max(0.4, (baseline * (0.95 + daily_load + wave)) * interval_scale)
    co2 = energy * 0.31
    temperature = 22 + 6 * math.sin(((hour - 5) / 24) * 2 * math.pi) + faculty_idx * 0.2
    occupancy = max(8.0, min(97.0, 30 + daily_load * 55 + faculty_idx * 3.5))
    return round(energy, 3), round(co2, 3), round(temperature, 2), round(occupancy, 2)


def seed_forecast_loop() -> None:
    print(f"Energy stream generator started (interval={INTERVAL_SEC}s)")
    while True:
        try:
            with psycopg.connect(DATABASE_URL) as conn:
                with conn.cursor() as cur:
                    ensure_table(cur)
                    faculties = load_faculties(cur)
                    if not faculties:
                        conn.commit()
                        print("No faculties found yet. Waiting for seed data...")
                        time.sleep(INTERVAL_SEC)
                        continue

                    now_utc = datetime.now(timezone.utc)
                    for idx, (faculty_id, _) in enumerate(faculties):
                        energy, co2, temp, occupancy = generate_interval_values(idx, now_utc)
                        cur.execute(
                            """
                            INSERT INTO kpi_energy_realtime
                                (faculty_id, recorded_at, energy_kwh, co2_kg, temperature_c, occupancy_pct)
                            VALUES (%s, %s, %s, %s, %s, %s)
                            """,
                            (faculty_id, now_utc, energy, co2, temp, occupancy),
                        )
                conn.commit()
        except Exception as exc:
            print(f"Generator error: {exc}")
        time.sleep(INTERVAL_SEC)


if __name__ == "__main__":
    seed_forecast_loop()
