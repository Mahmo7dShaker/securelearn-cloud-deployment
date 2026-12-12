"""Unit tests for quiz selection rules and backup payload validation (no database)."""

import json
import random
import unittest

from app import backup, quizzes


def quiz_row(**overrides):
    row = {
        "id": 1,
        "slug": "phishing",
        "title": "Phishing",
        "description": "",
        "difficulty": "beginner",
        "status": "published",
        "questions_per_quiz": 10,
        "random_selection": False,
        "shuffle_questions": False,
        "shuffle_answers": False,
        "category_id": 2,
    }
    row.update(overrides)
    return row


def question_row(question_id, correct=1, options=None):
    return {
        "id": question_id,
        "question_text": f"Question {question_id}?",
        "options": options or ["Wrong A", "Right", "Wrong B", "Wrong C"],
        "correct_option": correct,
        "explanation": "Because.",
        "question_type": "mcq",
        "scenario_context": None,
        "category_id": 2,
        "category_name": "Phishing",
        "position": question_id,
    }


class QuizFormTests(unittest.TestCase):
    def test_valid_form(self):
        data, errors = quizzes.normalize_quiz_form(
            {
                "title": "Phishing Basics",
                "slug": "",
                "description": "Intro",
                "category_id": "2",
                "difficulty": "beginner",
                "status": "draft",
                "questions_per_quiz": "5",
                "random_selection": "1",
            },
            {2, 3},
        )
        self.assertEqual(errors, [])
        self.assertEqual(data["slug"], "phishing-basics")
        self.assertEqual(data["questions_per_quiz"], 5)
        self.assertTrue(data["random_selection"])
        self.assertFalse(data["shuffle_answers"])

    def test_missing_title_and_bad_slug(self):
        _, errors = quizzes.normalize_quiz_form({"title": "", "slug": "Bad Slug"}, {2})
        self.assertIn("Title is required.", errors)
        self.assertTrue(any("Slug must be" in error for error in errors))

    def test_unknown_category_is_rejected(self):
        _, errors = quizzes.normalize_quiz_form(
            {
                "title": "T",
                "category_id": "99",
                "difficulty": "beginner",
                "status": "draft",
                "questions_per_quiz": "5",
            },
            {2},
        )
        self.assertTrue(any("existing category" in error for error in errors))

    def test_question_count_and_status_are_validated(self):
        for value in ("0", "11", "abc"):
            _, errors = quizzes.normalize_quiz_form(
                {
                    "title": "T",
                    "difficulty": "beginner",
                    "status": "draft",
                    "questions_per_quiz": value,
                },
                set(),
            )
            self.assertTrue(
                any("Questions per quiz" in error for error in errors), value
            )
        _, errors = quizzes.normalize_quiz_form(
            {
                "title": "T",
                "difficulty": "expert",
                "status": "live",
                "questions_per_quiz": "5",
            },
            set(),
        )
        self.assertIn("Choose a difficulty.", errors)
        self.assertIn("Choose a status.", errors)


class QuizSnapshotTests(unittest.TestCase):
    def test_limit_is_applied_and_order_is_kept(self):
        rows = [question_row(index) for index in range(1, 6)]
        snapshot = quizzes.build_quiz_snapshot(rows, quiz_row(questions_per_quiz=3))
        self.assertEqual([q["id"] for q in snapshot], [1, 2, 3])

    def test_random_selection_returns_the_configured_count(self):
        rows = [question_row(index) for index in range(1, 11)]
        snapshot = quizzes.build_quiz_snapshot(
            rows,
            quiz_row(questions_per_quiz=4, random_selection=True),
            rng=random.Random(7),
        )
        self.assertEqual(len(snapshot), 4)
        self.assertEqual(len({q["id"] for q in snapshot}), 4)
        # Selection keeps the bank order.
        self.assertEqual([q["id"] for q in snapshot], sorted(q["id"] for q in snapshot))

    def test_shuffle_questions_changes_order_but_not_content(self):
        rows = [question_row(index) for index in range(1, 7)]
        snapshot = quizzes.build_quiz_snapshot(
            rows,
            quiz_row(questions_per_quiz=6, shuffle_questions=True),
            rng=random.Random(3),
        )
        self.assertEqual(sorted(q["id"] for q in snapshot), [1, 2, 3, 4, 5, 6])
        self.assertNotEqual([q["id"] for q in snapshot], [1, 2, 3, 4, 5, 6])

    def test_shuffle_answers_keeps_the_same_correct_text(self):
        rows = [
            question_row(1, correct=1),
            question_row(2, correct=0, options=["Yes", "No"]),
        ]
        snapshot = quizzes.build_quiz_snapshot(
            rows,
            quiz_row(questions_per_quiz=10, shuffle_answers=True),
            rng=random.Random(11),
        )
        by_id = {q["id"]: q for q in snapshot}
        self.assertEqual(by_id[1]["options"][by_id[1]["correct_option"]], "Right")
        self.assertEqual(by_id[2]["options"][by_id[2]["correct_option"]], "Yes")
        self.assertEqual(
            sorted(by_id[1]["options"]),
            sorted(["Wrong A", "Right", "Wrong B", "Wrong C"]),
        )

    def test_snapshot_shape_matches_the_grading_contract(self):
        snapshot = quizzes.build_quiz_snapshot([question_row(9)], quiz_row())
        entry = snapshot[0]
        for field in (
            "id",
            "question_text",
            "options",
            "correct_option",
            "explanation",
            "question_type",
            "scenario_context",
            "category_id",
            "category_name",
        ):
            self.assertIn(field, entry)
        self.assertIsInstance(entry["correct_option"], int)


class QuizExportTests(unittest.TestCase):
    def test_export_payload_shape(self):
        payload = quizzes.export_quiz_payload(quiz_row(), [question_row(4)])
        self.assertEqual(payload["format"], "securelearn-quiz")
        self.assertEqual(payload["quiz"]["slug"], "phishing")
        self.assertEqual(
            list(payload["questions"][0])[:5],
            ["id", "category", "question", "options", "correct_index"],
        )
        # The export now carries every answer field and the per-quiz rules.
        for field in (
            "correct_indexes",
            "accepted_answers",
            "match_pairs",
            "correct_order",
            "explanation",
            "question_type",
        ):
            self.assertIn(field, payload["questions"][0])
        self.assertEqual(payload["questions"][0]["correct_index"], 1)


class BackupValidationTests(unittest.TestCase):
    def payload(self):
        return {
            "format": backup.BACKUP_FORMAT,
            "formatVersion": 1,
            "createdAt": "2026-12-12T08:00:00+00:00",
            "categories": [
                {
                    "id": 2,
                    "name": "Phishing",
                    "slug": "phishing",
                    "description": "Desc",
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
                }
            ],
            "modules": [
                {
                    "id": 1,
                    "title": "M",
                    "category": "Phishing",
                    "summary": "S",
                    "content": {"what_is_it": "x"},
                    "isActive": True,
                }
            ],
            "quizzes": [
                {
                    "id": 1,
                    "slug": "phishing",
                    "title": "Phishing",
                    "description": "",
                    "categorySlug": "phishing",
                    "difficulty": "beginner",
                    "status": "published",
                    "questionsPerQuiz": 10,
                    "randomSelection": False,
                    "shuffleQuestions": False,
                    "shuffleAnswers": False,
                }
            ],
            "quizQuestions": [{"quizSlug": "phishing", "questionId": 4, "position": 0}],
            "settings": {"quiz_questions_per_quiz": 10},
        }

    def test_valid_payload_normalises(self):
        payload, errors = backup.validate_payload(self.payload())
        self.assertEqual(errors, [])
        self.assertEqual(payload["questions"][0]["correct_option"], 1)
        self.assertEqual(payload["quizzes"][0]["status"], "published")
        self.assertEqual(payload["quizQuestions"][0]["question_id"], 4)
        self.assertEqual(payload["settings"]["quiz_questions_per_quiz"], 10)

    def test_wrong_format_is_rejected(self):
        _, errors = backup.validate_payload({"format": "something-else"})
        self.assertTrue(any("Not a SecureLearn backup" in error for error in errors))

    def test_bad_question_and_bad_status_are_reported(self):
        data = self.payload()
        data["questions"][0]["correctIndex"] = 9
        _, errors = backup.validate_payload(data)
        self.assertTrue(any("correct_index" in error for error in errors), errors)

        data = self.payload()
        data["quizzes"][0]["status"] = "live"
        _, errors = backup.validate_payload(data)
        self.assertTrue(any("unknown status" in error for error in errors), errors)

    def test_link_needs_a_positive_question_id(self):
        data = self.payload()
        data["quizQuestions"][0]["questionId"] = 0
        _, errors = backup.validate_payload(data)
        self.assertTrue(any("questionId" in error for error in errors), errors)

    def test_json_round_trip_survives_dumps_and_loads(self):
        text = json.dumps(self.payload())
        payload, errors = backup.validate_payload(json.loads(text))
        self.assertEqual(errors, [])
        self.assertEqual(len(payload["categories"]), 1)


if __name__ == "__main__":
    unittest.main()
