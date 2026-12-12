"""Question bank metadata tests: tags, difficulty, points and weighted scoring."""

import unittest

from app import admin_content, backup
from app.scoring import calculate_points_score, calculate_score


def form(**overrides):
    data = {
        "category_id": "2",
        "question_text": "Which action is safest?",
        "question_type": "mcq",
        "scenario_context": "",
        "explanation": "Verify it.",
        "option_0": "Click the link",
        "option_1": "Verify the sender",
        "option_2": "",
        "option_3": "",
        "correct_option": "1",
        "is_active": "1",
        "difficulty": "intermediate",
        "points": "2",
        "topic": "Email",
        "tags": "phishing, email, Phishing",
    }
    data.update(overrides)
    return data


class TagParsingTests(unittest.TestCase):
    def test_trims_dedupes_and_keeps_order(self):
        self.assertEqual(
            admin_content.parse_tags(" phishing , email ,Phishing "),
            ["phishing", "email"],
        )

    def test_ignores_empty_entries(self):
        self.assertEqual(admin_content.parse_tags(",,, ,"), [])

    def test_non_string_input(self):
        self.assertEqual(admin_content.parse_tags(None), [])

    def test_caps_length(self):
        tags = admin_content.parse_tags("x" * 100)
        self.assertEqual(len(tags[0]), admin_content.MAX_TAG_LENGTH)


class QuestionMetadataTests(unittest.TestCase):
    def test_metadata_is_parsed(self):
        data, errors = admin_content.normalize_question_form(form(), {2})
        self.assertEqual(errors, [])
        self.assertEqual(data["difficulty"], "intermediate")
        self.assertEqual(data["points"], 2)
        self.assertEqual(data["topic"], "Email")
        self.assertEqual(data["tags"], ["phishing", "email"])

    def test_defaults_keep_old_behaviour(self):
        payload = form()
        for key in ("difficulty", "points", "topic", "tags"):
            payload.pop(key)
        data, errors = admin_content.normalize_question_form(payload, {2})
        self.assertEqual(errors, [])
        self.assertEqual(data["difficulty"], "beginner")
        self.assertEqual(data["points"], 1)
        self.assertEqual(data["topic"], "")
        self.assertEqual(data["tags"], [])

    def test_invalid_metadata_is_rejected(self):
        for points in ("0", "101", "abc", "-2"):
            _, errors = admin_content.normalize_question_form(form(points=points), {2})
            self.assertTrue(any("Points must be" in error for error in errors), points)

        _, errors = admin_content.normalize_question_form(
            form(difficulty="expert"), {2}
        )
        self.assertIn("Choose a difficulty.", errors)

        _, errors = admin_content.normalize_question_form(form(topic="x" * 81), {2})
        self.assertTrue(any("Topic must be" in error for error in errors))

        too_many = ", ".join(
            f"tag{index}" for index in range(admin_content.MAX_TAGS + 1)
        )
        _, errors = admin_content.normalize_question_form(form(tags=too_many), {2})
        self.assertTrue(any("at most" in error for error in errors))

    def test_import_record_carries_metadata(self):
        record, errors = admin_content.normalize_question_record(
            {
                "category": "Phishing",
                "question": "Q",
                "options": ["a", "b"],
                "correct_index": 1,
                "explanation": "E",
                "question_type": "mcq",
                "difficulty": "advanced",
                "points": 4,
                "topic": "Email",
                "tags": ["email", "urgency"],
            },
            0,
        )
        self.assertEqual(errors, [])
        self.assertEqual(
            (record["difficulty"], record["points"], record["topic"]),
            ("advanced", 4, "Email"),
        )
        self.assertEqual(record["tags"], ["email", "urgency"])

    def test_import_rejects_bad_points_and_tags(self):
        _, errors = admin_content.normalize_question_record(
            {
                "category": "Phishing",
                "question": "Q",
                "options": ["a", "b"],
                "correct_index": 1,
                "explanation": "E",
                "points": 0,
            },
            0,
        )
        self.assertTrue(any("points" in error for error in errors))

        _, errors = admin_content.normalize_question_record(
            {
                "category": "Phishing",
                "question": "Q",
                "options": ["a", "b"],
                "correct_index": 1,
                "explanation": "E",
                "tags": "not-a-list",
            },
            0,
        )
        self.assertTrue(any("tags" in error for error in errors))


class WeightedScoringTests(unittest.TestCase):
    def test_uniform_points_match_the_old_percentage(self):
        for correct in range(9):
            self.assertEqual(
                calculate_points_score(correct, 8), calculate_score(correct, 8)
            )

    def test_weighted_example(self):
        # 3 questions worth 1, 2 and 7 points; the student earns 3 of 10.
        self.assertEqual(calculate_points_score(3, 10), 30)
        self.assertEqual(calculate_points_score(10, 10), 100)
        self.assertEqual(calculate_points_score(0, 10), 0)
        self.assertEqual(calculate_points_score(1, 3), 33)

    def test_invalid_point_totals_are_rejected(self):
        with self.assertRaises(ValueError):
            calculate_points_score(0, 0)
        with self.assertRaises(ValueError):
            calculate_points_score(5, 4)


class BackupMetadataTests(unittest.TestCase):
    def test_question_metadata_survives_validation(self):
        payload = {
            "format": backup.BACKUP_FORMAT,
            "formatVersion": 1,
            "categories": [
                {
                    "name": "Phishing",
                    "slug": "phishing",
                    "description": "",
                    "isActive": True,
                }
            ],
            "questions": [
                {
                    "id": 4,
                    "categorySlug": "phishing",
                    "question": "Q?",
                    "options": ["a", "b"],
                    "correctIndex": 1,
                    "explanation": "E",
                    "questionType": "mcq",
                    "scenarioContext": None,
                    "isActive": True,
                    "difficulty": "advanced",
                    "points": 3,
                    "topic": "Email",
                    "tags": ["email", "urgency"],
                }
            ],
            "modules": [],
            "quizzes": [],
            "quizQuestions": [],
            "settings": {},
        }
        parsed, errors = backup.validate_payload(payload)
        self.assertEqual(errors, [])
        question = parsed["questions"][0]
        self.assertEqual(question["difficulty"], "advanced")
        self.assertEqual(question["points"], 3)
        self.assertEqual(question["topic"], "Email")
        self.assertEqual(question["tags"], ["email", "urgency"])


if __name__ == "__main__":
    unittest.main()
