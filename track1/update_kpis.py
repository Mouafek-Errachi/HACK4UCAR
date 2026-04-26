import os
from dotenv import load_dotenv
from agents.db_writer import get_engine, compute_kpi_summaries

load_dotenv()

def update():
    print("Computing KPI summaries for the new seed data...")
    engine = get_engine()
    results = compute_kpi_summaries(engine)
    for domain, res in results.items():
        print(f" - {domain}: {res}")
    print("KPI Refresh Complete!")

if __name__ == "__main__":
    update()
