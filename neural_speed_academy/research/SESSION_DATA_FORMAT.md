# Session data export format

The JSON session dataset is the canonical research export. CSV contains one
session per row, with the session's exercise-specific `metrics` encoded as JSON
in `metrics_json`.

## Versioning

- Dataset format identifier: `neural-speed-academy-session-data`
- Current schema version: `1`
- JSON Schema: `session_data.schema.json`
- A change to field meaning or required structure requires a schema version
  increment. Optional compatible fields may be added within a version.
- The previous JSON export was unversioned and used `history`; version 1 uses
  `sessions`. Consumers should check `format` and `schema_version`.

## Record contents

Each session includes a stable session UUID, pseudonymous participant UUID,
UTC completion timestamp for newly recorded sessions, exercise ID and display
name, numeric score and denominator when available, the original result label,
local-time timestamp with UTC offset for newly recorded sessions, and an
extensible metrics object. Exercise settings and measurements are retained in
`metrics`; the current metric names and units are listed below.

Old records are retained and exported. When a legacy profile is first loaded,
the app assigns IDs and persists the upgraded profile. Historical timestamps
retain their original values and are marked with unknown timezone and their
known minute-level precision; they are not falsely converted to UTC.

The participant UUID is random and persists with the local profile so exports
can be joined across time. It is pseudonymous, not anonymous. The export's
anonymization option omits the participant label; otherwise the profile name
is included as a label. JSON also includes a `profile_summary` object with
XP, level, streak, and personal bests for continuity with the app's previous
JSON export; it is not part of the session-level CSV.

All session history is retained locally rather than truncated at 500 entries.
The current version records session-level summaries, not every trial or user
response. It is a consistent export structure, not by itself evidence that an
exercise is scientifically validated.
Local profiles are still stored as JSON and rewritten on save, so large,
long-lived datasets may eventually warrant SQLite or append-only session
storage.

## Metrics currently emitted

Fields are omitted when an exercise does not produce them. `_pct` values are
percentages from 0 to 100; `_ms` values are milliseconds; `_s` values are
seconds; WPM means words per minute. Counts and settings are dimensionless
unless specified.

| Exercise | Metrics |
|---|---|
| Flash Numbers, Word Drills, Eye-Span | `mode`, `rounds`; Eye-Span also has `span_mode` and `span_width` (configured percentage) |
| Schulte Grid | `grid_size`, `cells`, `points`, `errors`, `duration_s`, `accuracy_pct` |
| Sequence Memory | `mode`, `max_length_reached`, `final_length`, `rounds`, `flash_ms` |
| Reaction Time | `mode`, `median_rt_ms`, `best_rt_ms`, `worst_rt_ms`, `accuracy_pct`, `correct`, `total`; go/no-go adds `false_alarms` and `misses`; early responses add `too_early` |
| Rapid Decision | `mode`, `grid_size`, `cells`, `points`, `targets_completed`, `targets_total`, `time_limit` (seconds; zero means untimed), `duration_s`, `timed_out` |
| Object Tracking (MOT) | `targets`, `distractors`, `speed` (pixels per animation frame), `duration_s` (configured motion duration), `rounds`, `accuracy_pct` |
| Split Attention | `mode`, `center_ms`, `peripheral_ms`, `center_accuracy_pct`, `peripheral_accuracy_pct`, `combined_accuracy_pct` |
| Peripheral Flash | `stimulus_type`, `flash_ms`, `eccentricity` (configured percentage), `accuracy_pct` |
| PACER | `wpm_target`, `wpm_actual`, `highlight_mode`, `chunk_size`, `word_count`, `duration_s`, `comprehension_score`, `comprehension_total`, `comprehension_pct` |
| RSVP | `wpm`, `word_count`, `comprehension_score`, `comprehension_total`, `comprehension_pct` |
| Chunking | `wpm`, `chunk_size`, `word_count`, `chunk_count`, `comprehension_score`, `comprehension_total`, `comprehension_pct` |
| Slide Processing | `category`, `display_s`, `slides`, `lines_per_slide`, `accuracy_pct` |
| Spaced Repetition | `deck`, `cards_reviewed`, `again`, `hard`, `good`, `easy`, `avg_quality` (0–3 rating), `best_streak`, `reverse`, `timed` |

`score_value` and `score_total` retain the exercise result's numerator and
denominator. They do not have a universal interpretation across exercise
types; consult the exercise-specific metrics. Reading comprehension scores
currently come from the app's local recall logic and should not be treated as
AI-evaluated assessments.
