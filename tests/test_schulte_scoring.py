import unittest

from neural_speed_academy.state import UserProfile, schulte_accuracy_pct


class SchulteAccuracyTests(unittest.TestCase):
    def test_accuracy_counts_wrong_clicks(self):
        self.assertEqual(
            schulte_accuracy_pct({"cells": 25, "errors": 3}),
            89.3,
        )

    def test_legacy_personal_best_is_compared_using_accuracy(self):
        user = UserProfile(name="test")
        user.personal_bests["Schulte Grid"] = {
            "score": 25,
            "total": 25,
            "pct": 100.0,
            "metadata": {"cells": 25, "errors": 2},
        }

        updated = user.update_personal_best(
            "Schulte Grid",
            25,
            26,
            metadata={"cells": 25, "errors": 1, "duration_s": 30.0},
        )

        self.assertTrue(updated)
        self.assertEqual(user.personal_bests["Schulte Grid"]["pct"], 96.2)

    def test_lower_accuracy_does_not_replace_personal_best(self):
        user = UserProfile(name="test")
        user.personal_bests["Schulte Grid"] = {
            "score": 25,
            "total": 26,
            "pct": 96.2,
            "metadata": {"cells": 25, "errors": 1},
        }

        updated = user.update_personal_best(
            "Schulte Grid",
            25,
            27,
            metadata={"cells": 25, "errors": 2, "duration_s": 31.0},
        )

        self.assertFalse(updated)
        self.assertEqual(user.personal_bests["Schulte Grid"]["pct"], 96.2)


if __name__ == "__main__":
    unittest.main()
