"""Versioned session-level data format for research exports."""
from __future__ import annotations

import csv
import json
import re
from datetime import datetime, timezone
from typing import TextIO

from neural_speed_academy import __version__
from neural_speed_academy.state import (
    HistoryEntry,
    SESSION_DATA_SCHEMA_VERSION,
)

FORMAT_ID = "neural-speed-academy-session-data"
CSV_COLUMNS = (
    "format",
    "schema_version",
    "app_version",
    "exported_at",
    "session_id",
    "participant_id",
    "participant_label",
    "timestamp",
    "local_timestamp",
    "timestamp_timezone",
    "timestamp_precision",
    "exercise_id",
    "exercise_name",
    "score_value",
    "score_total",
    "result_label",
    "metrics_json",
)


def _exercise_id(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug or "unknown"


def _timestamp_info(timestamp: str) -> tuple[str, str]:
    if timestamp.endswith("Z") or timestamp.endswith("+00:00"):
        precision = "millisecond" if "." in timestamp else "second"
        return "UTC", precision
    if re.search(r"[+-]\d{2}:\d{2}$", timestamp):
        precision = "millisecond" if "." in timestamp else "second"
        return "offset", precision
    if re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", timestamp):
        return "unknown", "minute"
    return "unknown", "unknown"


def session_record(entry: HistoryEntry, participant_id: str) -> dict:
    """Convert a stored session into the stable export record shape."""
    timezone_name, precision = _timestamp_info(entry.timestamp)
    return {
        "schema_version": SESSION_DATA_SCHEMA_VERSION,
        "session_id": entry.session_id,
        "participant_id": participant_id,
        "timestamp": entry.timestamp,
        "local_timestamp": entry.local_timestamp or entry.timestamp,
        "timestamp_timezone": timezone_name,
        "timestamp_precision": precision,
        "exercise_id": _exercise_id(entry.exercise),
        "exercise_name": entry.exercise,
        "score_value": entry.score,
        "score_total": entry.total,
        "result_label": entry.result,
        "metrics": dict(entry.metadata or {}),
    }


def build_dataset(
    participant_id: str,
    participant_label: str | None,
    history: list[HistoryEntry],
    profile_summary: dict | None = None,
) -> dict:
    """Build the canonical JSON dataset document."""
    dataset = {
        "format": FORMAT_ID,
        "schema_version": SESSION_DATA_SCHEMA_VERSION,
        "app_version": __version__,
        "exported_at": datetime.now(timezone.utc).isoformat(
            timespec="milliseconds"
        ).replace("+00:00", "Z"),
        "participant_id": participant_id,
        "sessions": [
            session_record(entry, participant_id) for entry in history
        ],
    }
    if participant_label:
        dataset["participant_label"] = participant_label
    if profile_summary:
        dataset["profile_summary"] = profile_summary
    return dataset


def write_csv(output: TextIO, dataset: dict) -> None:
    """Write one machine-readable row per session, with metrics as JSON."""
    writer = csv.DictWriter(output, fieldnames=CSV_COLUMNS)
    writer.writeheader()
    participant_label = dataset.get("participant_label", "")
    for session in dataset["sessions"]:
        writer.writerow({
            "format": dataset["format"],
            "schema_version": session["schema_version"],
            "app_version": dataset["app_version"],
            "exported_at": dataset["exported_at"],
            "session_id": session["session_id"],
            "participant_id": session["participant_id"],
            "participant_label": participant_label,
            "timestamp": session["timestamp"],
            "local_timestamp": session["local_timestamp"],
            "timestamp_timezone": session["timestamp_timezone"],
            "timestamp_precision": session["timestamp_precision"],
            "exercise_id": session["exercise_id"],
            "exercise_name": session["exercise_name"],
            "score_value": session["score_value"],
            "score_total": session["score_total"],
            "result_label": session["result_label"],
            "metrics_json": json.dumps(
                session["metrics"], ensure_ascii=False, sort_keys=True,
            ),
        })
