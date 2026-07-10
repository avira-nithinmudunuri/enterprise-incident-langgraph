"""Deterministic ingestion + aggregation helpers for the social sentiment add-on."""

import csv
from pathlib import Path

REQUIRED_FIELDS = {"post_id", "text"}
VALID_SENTIMENTS = ("positive", "negative", "neutral", "mixed")


def load_posts(path) -> list[dict]:
    """Load and clean social posts from a CSV export.

    Skips empty-text rows and duplicate post_ids. Raises clear errors for the
    common failure cases (missing file, wrong type, missing columns, no data).
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Social data file not found: {path}")
    if p.suffix.lower() != ".csv":
        raise ValueError("Only .csv input is supported. Provide a CSV export.")

    posts: list[dict] = []
    seen: set[str] = set()

    with p.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or not REQUIRED_FIELDS.issubset(set(reader.fieldnames)):
            raise ValueError(f"CSV must include columns: {sorted(REQUIRED_FIELDS)}")

        for i, row in enumerate(reader, start=1):
            text = (row.get("text") or "").strip()
            if not text:
                continue  # skip empty posts
            post_id = (row.get("post_id") or "").strip() or f"post-{i}"
            if post_id in seen:
                continue  # skip duplicates
            seen.add(post_id)
            posts.append(
                {
                    "post_id": post_id,
                    "platform": (row.get("platform") or "unknown").strip(),
                    "author": (row.get("author") or "unknown").strip(),
                    "timestamp": (row.get("timestamp") or "").strip(),
                    "text": text,
                    "likes": (row.get("likes") or "").strip(),
                    "shares": (row.get("shares") or "").strip(),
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
