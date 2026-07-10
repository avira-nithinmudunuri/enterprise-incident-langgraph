"""Deterministic ingestion + aggregation helpers for the social sentiment add-on."""

import csv
from pathlib import Path

from openpyxl import load_workbook

REQUIRED_ID_FIELDS = ("post_id", "native_post_id")
REQUIRED_TEXT_FIELDS = ("text", "text_ref")
VALID_SENTIMENTS = ("positive", "negative", "neutral", "mixed")


def _first_present(row: dict, fields: tuple[str, ...], default: str = "") -> str:
    for field in fields:
        value = row.get(field)
        if value is not None and str(value).strip():
            return str(value).strip()
    return default


def _validate_columns(fieldnames: set[str], source_type: str) -> None:
    has_id = any(field in fieldnames for field in REQUIRED_ID_FIELDS)
    has_text = any(field in fieldnames for field in REQUIRED_TEXT_FIELDS)
    if not has_id or not has_text:
        raise ValueError(
            f"{source_type} must include a post id column "
            f"({', '.join(REQUIRED_ID_FIELDS)}) and a text column "
            f"({', '.join(REQUIRED_TEXT_FIELDS)})."
        )


def _load_csv_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = set(reader.fieldnames or [])
        _validate_columns(fieldnames, "CSV")
        return list(reader)


def _load_excel_rows(path: Path) -> list[dict]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet = workbook.active
    rows = sheet.iter_rows(values_only=True)

    try:
        raw_headers = next(rows)
    except StopIteration:
        raise ValueError("Excel file is empty.") from None

    headers = [str(header).strip() if header is not None else "" for header in raw_headers]
    fieldnames = {header for header in headers if header}
    _validate_columns(fieldnames, "Excel file")

    loaded_rows = []
    for raw_row in rows:
        row = {
            header: value
            for header, value in zip(headers, raw_row)
            if header
        }
        loaded_rows.append(row)
    return loaded_rows


def load_posts(path) -> list[dict]:
    """Load and clean social posts from a CSV or Excel export.

    Skips empty-text rows and duplicate post_ids. Raises clear errors for the
    common failure cases (missing file, wrong type, missing columns, no data).
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Social data file not found: {path}")
    suffix = p.suffix.lower()
    if suffix == ".csv":
        rows = _load_csv_rows(p)
    elif suffix == ".xlsx":
        rows = _load_excel_rows(p)
    else:
        raise ValueError("Only .csv and .xlsx input files are supported.")

    posts: list[dict] = []
    seen: set[str] = set()

    for i, row in enumerate(rows, start=1):
        text = _first_present(row, REQUIRED_TEXT_FIELDS)
        if not text:
            continue  # skip empty posts
        post_id = _first_present(row, REQUIRED_ID_FIELDS, f"post-{i}")
        if post_id in seen:
            continue  # skip duplicates
        seen.add(post_id)
        posts.append(
            {
                "post_id": post_id,
                "platform": _first_present(row, ("platform", "platform_id"), "unknown"),
                "author": _first_present(row, ("author", "account_id"), "unknown"),
                "timestamp": _first_present(row, ("timestamp", "post_datetime", "source_date")),
                "text": text,
                "likes": _first_present(row, ("likes",)),
                "shares": _first_present(row, ("shares",)),
            }
            )

    if not posts:
        raise ValueError("No valid posts with text were found in the file.")
    return posts


def compute_distribution(sentiments: list[dict]) -> dict:
    """Count sentiment labels and compute percentages (deterministic, no LLM)."""
    counts = {label: 0 for label in VALID_SENTIMENTS}
    for s in sentiments:
        label = str(s.get("sentiment", "neutral")).lower()
        if label not in counts:
            label = "neutral"
        counts[label] += 1

    total = len(sentiments)
    percentages = {
        label: (round(counts[label] / total * 100, 1) if total else 0.0)
        for label in VALID_SENTIMENTS
    }
    return {"total": total, "counts": counts, "percentages": percentages}


def merge_results(posts: list[dict], sentiments: list[dict]) -> list[dict]:
    """Join original post fields with their sentiment classification by post_id."""
    by_id = {s["post_id"]: s for s in sentiments}
    merged = []
    for p in posts:
        s = by_id.get(p["post_id"])
        if not s:
            continue
        merged.append(
            {
                **p,
                "sentiment": s["sentiment"],
                "confidence": s["confidence"],
                "reason": s["reason"],
                "themes": s["themes"],
            }
        )
    return merged


def batched(items: list, size: int):
    """Yield successive `size`-length chunks from `items`."""
    for start in range(0, len(items), size):
        yield items[start : start + size]
