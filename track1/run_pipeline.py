"""
run_pipeline.py — Main entry point for the 6-phase ingestion pipeline.

Usage:
    python run_pipeline.py [--sources <dir>]
"""
import argparse, sys, time
from pathlib import Path
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich import print as rprint

load_dotenv()
console = Console()

# ── Phase runners ──────────────────────────────────────────────────────────────
def phase0_generate(sources_dir: Path):
    rprint("\n[bold cyan]═══ PHASE 0 — Generate Source Files ═══[/bold cyan]")
    gen = sources_dir / "generate_sources.py"
    if not gen.exists():
        rprint("[red]generate_sources.py not found — skipping generation[/red]")
        return
    import subprocess
    result = subprocess.run([sys.executable, str(gen)], capture_output=False)
    if result.returncode != 0:
        rprint("[red]Source generation failed.[/red]"); sys.exit(1)


def phase1_extract(sources_dir: Path):
    rprint("\n[bold cyan]═══ PHASE 1 — Extract Raw Data (Agents) ═══[/bold cyan]")
    from agents.orchestrator import run
    rows, report = run(sources_dir)
    tbl = Table("File", "Type", "Domain", "Method")
    for item in report["inventory"]:
        tbl.add_row(item["file"], item["type"], item["domain"], item["method"])
    console.print(tbl)
    rprint(f"[green]Files processed: {report['files_found']} | Mapped rows: {report['total_mapped_rows']}[/green]")
    return rows


def phase2_validate(raw_rows: list[dict]):
    rprint("\n[bold cyan]═══ PHASE 2+3 — Validate (Pydantic + confidence) ═══[/bold cyan]")
    from agents.validator import validate_all
    valid, rejected, report = validate_all(raw_rows)
    rprint(f"  Valid:    [green]{report['valid']}[/green]")
    rprint(f"  Rejected: [red]{report['rejected']}[/red]")
    rprint(f"  Pass rate:[cyan]{report['pass_rate']}%[/cyan]")
    if rejected:
        rprint(f"[yellow]Sample rejection: {rejected[0].get('_rejection_reasons',[])}[/yellow]")
    return valid, report


def phase3_write(valid_rows: list[dict]):
    rprint("\n[bold cyan]═══ PHASE 4 — Write to PostgreSQL (UPSERT) ═══[/bold cyan]")
    from agents.db_writer import get_engine, write_rows
    engine = get_engine()
    counts = write_rows(valid_rows, engine)
    tbl = Table("Target Table", "Rows Inserted")
    for tgt, n in sorted(counts.items()):
        colour = "red" if str(tgt).startswith("_err_") else "green"
        tbl.add_row(tgt, f"[{colour}]{n}[/{colour}]")
    console.print(tbl)
    return engine, counts


def phase4_kpi(engine):
    rprint("\n[bold cyan]═══ PHASE 5 — Compute KPI Summaries ═══[/bold cyan]")
    from agents.db_writer import compute_kpi_summaries
    results = compute_kpi_summaries(engine)
    for kpi, status in results.items():
        icon = "✓" if status == "OK" else "✗"
        colour = "green" if status == "OK" else "red"
        rprint(f"  [{colour}]{icon} {kpi}: {status}[/{colour}]")


def phase5_report(engine):
    rprint("\n[bold cyan]═══ PHASE 6 — Validation Report ═══[/bold cyan]")
    from agents.db_writer import row_counts
    rows = row_counts(engine)
    tbl = Table("Table", "Row Count")
    for r in rows:
        tbl.add_row(r["table"], str(r["rows"]))
    console.print(tbl)
    rprint("\n[bold green]✅ Ingestion pipeline complete.[/bold green]\n")


# ── Main ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", default="data_sources",
                        help="Path to data sources directory")
    parser.add_argument("--skip-generate", action="store_true",
                        help="Skip Phase 0 (source file generation)")
    args = parser.parse_args()
    sources = Path(args.sources)

    t0 = time.time()
    rprint("\n[bold magenta]🚀 University KPI — Multi-Agent Ingestion Pipeline[/bold magenta]")
    rprint(f"   Sources dir: {sources.resolve()}\n")

    if not args.skip_generate:
        phase0_generate(sources)

    raw_rows       = phase1_extract(sources)
    valid, val_rpt = phase2_validate(raw_rows)
    engine, counts = phase3_write(valid)
    phase4_kpi(engine)
    phase5_report(engine)

    elapsed = round(time.time() - t0, 1)
    rprint(f"[dim]Total elapsed: {elapsed}s[/dim]\n")
