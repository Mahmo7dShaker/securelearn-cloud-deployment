"""Question-type tests: true/false and multi-select validation, grading and snapshots."""

import unittest

from app import admin_content
from app.routes.main import _valid_snapshot


def form(**overrides):
    data = {
        "category_id": "2",
        "question_text": "Which are safe?",
        "question_type": "mcq",
        "scenario_context": "",
        "explanation": "Because.",
        "option_0": "One",
        "option_1": "Two",
        "option_2": "Three",
        "option_3": "",
        "correct_option": "1",
        "is_active": "1",
        "difficulty": "beginner",
        "points": "1",
    }
    data.update(overrides)
    return data


def snapshot_question(**overrides):
    question = {
        "id": 4,
        "question_text": "Which are safe?",
        "options": ["A", "B", "C"],
        "correct_option": 1,
        "correct_options": [1],
        "explanation": "Because.",
        "question_type": "mcq",
        "scenario_context": None,
        "category_id": 2,
        "category_name": "Phishing",
        "points": 1,
        "difficulty": "beginner",
    }
    question.update(overrides)
    return question


class TrueFalseTests(unittest.TestCase):
    def test_options_are_forced_to_true_and_false(self):
        data, errors = admin_content.normalize_question_form(
            form(
                question_type="true_false",
                option_0="Maybe",
                option_1="Sometimes",
                correct_option="0",
            ),
            {2},
        )
        self.assertEqual(errors, [])
        self.assertEqual(data["options"], ["True", "False"])
        self.assertEqual(data["correct_option"], 0)
        self.assertEqual(data["correct_options"], [0])

    def test_a_missing_answer_is_rejected(self):
        _, errors = admin_content.normalize_question_form(
            form(
                question_type="true_false",
                correct_option="",
            ),
            {2},
        )
        self.assertTrue(any("correct one" in error for error in errors))

    def test_snapshot_accepts_true_false(self):
        question = snapshot_question(
            question_type="true_false",
            options=["True", "False"],
            correct_option=1,
            correct_options=[1],
        )
        self.assertTrue(_valid_snapshot([question]))


class MultiSelectTests(unittest.TestCase):
    def test_two_or_more_correct_options_are_required(self):
        _, errors = admin_content.normalize_question_form(
            form(
                question_type="multi_select",
                correct_option_0="1",
            ),
            {2},
        )
        self.assertTrue(any("at least two" in error for error in errors))

    def test_correct_options_are_collected_and_ordered(self):
        data, errors = admin_content.normalize_question_form(
            form(
                question_type="multi_select",
                correct_option_0="1",
                correct_option_2="1",
                correct_option_1="",
            ),
            {2},
        )
        self.assertEqual(errors, [])
        self.assertEqual(data["correct_options"], [0, 2])
        self.assertEqual(data["correct_option"], 0)

    def test_out_of_range_boxes_are_ignored(self):
        data, errors = admin_content.normalize_question_form(
            form(
                question_type="multi_select",
                correct_option_0="1",
                correct_option_1="1",
                correct_option_5="1",
            ),
            {2},
        )
        self.assertEqual(errors, [])
        self.assertEqual(data["correct_options"], [0, 1])

    def test_import_needs_correct_indexes(self):
        record, errors = admin_content.normalize_question_record(
            {
                "category": "Phishing",
                "question": "Pick two",
                "options": ["a", "b", "c"],
                "correct_index": 0,
                "explanation": "E",
                "question_type": "multi_select",
            },
            0,
        )
        self.assertTrue(any("correct_indexes" in error for error in errors))

        record, errors = admin_content.normalize_question_record(
            {
                "category": "Phishing",
                "question": "Pick two",
                "options": ["a", "b", "c"],
                "correct_indexes": [2, 0, 2],
                "explanation": "E",
                "question_type": "multi_select",
            },
            0,
        )
        self.assertEqual(errors, [])
        self.assertEqual(record["correct_options"], [0, 2])
        self.assertEqual(record["correct_option"], 0)

    def test_snapshot_rejects_a_single_answer_multi_select(self):
        question = snapshot_question(question_type="multi_select", correct_options=[1])
        self.assertFalse(_valid_snapshot([question]))

    def test_snapshot_rejects_duplicate_or_out_of_range_answers(self):
        question = snapshot_question(
            question_type="multi_select", correct_options=[0, 0]
        )
        self.assertFalse(_valid_snapshot([question]))
        question = snapshot_question(
            question_type="multi_select", correct_options=[0, 5]
        )
        self.assertFalse(_valid_snapshot([question]))

    def test_snapshot_accepts_multi_select(self):
        question = snapshot_question(
            question_type="multi_select", correct_options=[0, 2]
        )
        self.assertTrue(_valid_snapshot([question]))

    def test_unknown_type_is_rejected(self):
        self.assertFalse(_valid_snapshot([snapshot_question(question_type="essay")]))

    def test_legacy_snapshot_without_correct_options_still_validates(self):
        question = snapshot_question()
        question.pop("correct_options")
        self.assertTrue(_valid_snapshot([question]))


if __name__ == "__main__":
    unittest.main()
