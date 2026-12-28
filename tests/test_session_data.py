import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

from neural_speed_academy.research.session_data import (
    FORMAT_ID,
    build_dataset,
    write_csv,
)
from neural_speed_academy.config import USER_DATA_CONFIG
from neural_speed_academy.repositories.user_repository import JsonUserRepository
from neural_speed_academy.state import (
    PROFILE_SCHEMA_VERSION,
    HistoryEntry,
    UserProfile,
)


class SessionDataTests(unittest.TestCase):
    def test_repository_uses_configured_default_data_path(self):
        repository = JsonUserRepository()

        self.assertEqual(repository.file_path, USER_DATA_CONFIG["file_name"])

    def test_new_sessions_have_unique_ids_and_utc_timestamps(self):
        first = HistoryEntry.create("Schulte Grid", "25/26", {"errors": 1})
        second = HistoryEntry.create("Schulte Grid", "25/25")

        self.assertNotEqual(first.session_id, second.session_id)
        self.assertTrue(first.timestamp.endswith("Z"))
        self.assertIn("T", first.local_timestamp)

    def test_old_profile_migrates_with_stable_ids_and_score_fields(self):
        user = UserProfile.from_dict({
            "name": "participant",
            "history": [{
                "timestamp": "2025-01-02 12:34",
                "exercise": "Schulte Grid",
                "result": "25/26",
                "metadata": {"cells": 25, "errors": 1},
            }],
        })
        session_id = user.history[0].session_id
        participant_id = user.participant_id

        saved = user.to_dict()
        restored = UserProfile.from_dict(saved)

        self.assertEqual(saved["profile_schema_version"], PROFILE_SCHEMA_VERSION)
        self.assertEqual(restored.participant_id, participant_id)
        self.assertEqual(restored.history[0].session_id, session_id)
        self.assertEqual(restored.history[0].score, 25)
        self.assertEqual(restored.history[0].total, 26)

    def test_repository_persists_legacy_profile_migration(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "users.json"
            path.write_text(json.dumps({
                "participant": {
                    "name": "participant",
                    "history": [{
                        "timestamp": "2025-01-02 12:34",
                        "exercise": "Schulte Grid",
                        "result": "25/26",
                        "metadata": {"cells": 25, "errors": 1},
                    }],
                },
            }), encoding="utf-8")
            repository = JsonUserRepository(str(path))

            first = repository.get("participant")
            second = repository.get("participant")

            self.assertEqual(first.participant_id, second.participant_id)
            self.assertEqual(
                first.history[0].session_id,
                second.history[0].session_id,
            )
            stored = json.loads(path.read_text(encoding="utf-8"))["participant"]
            self.assertEqual(
                stored["profile_schema_version"], PROFILE_SCHEMA_VERSION,
            )

    def test_legacy_timestamp_is_not_claimed_as_utc(self):
        entry = HistoryEntry(
            timestamp="2025-01-02 12:34",
            exercise="Schulte Grid",
            result="25/26",
        )

        record = build_dataset("participant-id", None, [entry])["sessions"][0]

        self.assertEqual(record["timestamp_timezone"], "unknown")
        self.assertEqual(record["timestamp_precision"], "minute")

    def test_explicit_timestamp_offset_is_preserved(self):
        entry = HistoryEntry(
            timestamp="2025-01-02T12:34:56+01:00",
            exercise="Schulte Grid",
            result="25/25",
        )

        record = build_dataset("participant-id", None, [entry])["sessions"][0]

        self.assertEqual(record["timestamp_timezone"], "offset")
        self.assertEqual(record["timestamp_precision"], "second")

    def test_dataset_and_csv_keep_metrics_and_participant_pseudonym(self):
        entry = HistoryEntry.create(
            "Schulte Grid",
            "25/26",
            {"cells": 25, "errors": 1, "duration_s": 32.4},
            score=25,
            total=26,
        )
        dataset = build_dataset(
            "random-id",
            None,
            [entry],
            profile_summary={
                "xp": 42,
                "level": 1,
                "streak": 2,
                "personal_bests": {},
            },
        )

        self.assertEqual(dataset["format"], FORMAT_ID)
        self.assertEqual(dataset["participant_id"], "random-id")
        self.assertNotIn("participant_label", dataset)
        self.assertEqual(dataset["profile_summary"]["xp"], 42)
        self.assertEqual(dataset["sessions"][0]["score_total"], 26)

        output = io.StringIO()
        write_csv(output, dataset)
        row = next(csv.DictReader(io.StringIO(output.getvalue())))
        self.assertEqual(row["format"], FORMAT_ID)
        self.assertEqual(row["schema_version"], "1")
        self.assertEqual(row["participant_id"], "random-id")
        self.assertEqual(row["exercise_id"], "schulte-grid")
        self.assertIn('"duration_s": 32.4', row["metrics_json"])

    def test_history_is_not_truncated_at_former_limit(self):
        user = UserProfile(name="participant")
        for i in range(501):
            user.add_history("Schulte Grid", f"{i}/25")

        self.assertEqual(len(user.history), 501)


if __name__ == "__main__":
    unittest.main()
