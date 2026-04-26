"""
excel_agent.py  — Layer 1 Excel / CSV extractor
Reads every sheet with pandas, preserves original column names.
"""
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
from loguru import logger


def extract(file_path: str | Path) -> dict[str, Any]:
    path = Path(file_path)
    suffix = path.suffix.lower()
    logger.info(f"[Excel Agent] Processing: {path.name}")

    result: dict[str, Any] = {
        "source_file": path.name,
        "source_type": "excel" if suffix in (".xlsx", ".xls") else "csv",
        "extracted_at": datetime.utcnow().isoformat(),
        "tables": [],
        "free_text": "",
    }

    if suffix == ".csv":
        dfs = {"Sheet1": pd.read_csv(path, dtype=str)}
    else:
        dfs = pd.read_excel(path, sheet_name=None, dtype=str)

    for sheet_name, df in dfs.items():
        df = df.dropna(how="all").fillna("")
        # Normalise column names: strip whitespace
        df.columns = [str(c).strip() for c in df.columns]
        rows = df.to_dict(orient="records")
        result["tables"].append({
            "table_id": len(result["tables"]) + 1,
            "sheet_name": sheet_name,
            "original_headers": list(df.columns),
            "rows": rows,
            "row_count": len(rows),
        })
        logger.debug(f"  Sheet '{sheet_name}': {len(rows)} rows, {len(df.columns)} cols")

    total = sum(t["row_count"] for t in result["tables"])
    logger.success(
        f"[Excel Agent] {path.name}: {len(result['tables'])} sheet(s), {total} rows"
    )
    return result


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python excel_agent.py <file.xlsx|csv>")
        sys.exit(1)
    out = extract(sys.argv[1])
    print(json.dumps(out, indent=2, ensure_ascii=False))
