import os
import unittest
from unittest.mock import patch

from app import create_app
from app.scoring import calculate_score


class ScoringTests(unittest.TestCase):
    def test_full_score(self):
        self.assertEqual(calculate_score(8, 8), 100)

    def test_partial_score_rounds_to_nearest_integer(self):
        self.assertEqual(calculate_score(5, 8), 63)

    def test_zero_correct_answers(self):
        self.assertEqual(calculate_score(0, 8), 0)

    def test_empty_quiz_is_rejected(self):
        with self.assertRaises(ValueError):
            calculate_score(0, 0)

    def test_impossible_correct_count_is_rejected(self):
        with self.assertRaises(ValueError):
            calculate_score(9, 8)

    def test_production_requires_secret_key(self):
        with (
            patch.dict(os.environ, {"APP_ENV": "production"}, clear=True),
            self.assertRaises(RuntimeError),
        ):
            create_app()


if __name__ == "__main__":
    unittest.main()
