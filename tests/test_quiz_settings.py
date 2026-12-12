"""Audit Phase 2 regression tests: checkbox parsing, answer shuffling and code hygiene."""

import ast
import re
import unittest
from pathlib import Path

from app import admin_content, quizzes

ROOT = Path(__file__).resolve().parents[1]

BASE_QUIZ = {
    "title": "Checkbox quiz",
    "slug": "checkbox-quiz",
    "description": "",
    "category_id": "",
    "difficulty": "beginner",
    "status": "published",
    "questions_per_quiz": "5",
    "mode": "practice",
}


class BrowserForm(dict):
    """A form object that keeps every value, like werkzeug's MultiDict."""

    def __init__(self, pairs):
        super().__init__()
        self._pairs = list(pairs)
        for key, value in self._pairs:
            self[key] = value

    def getlist(self, key):
        return [value for name, value in self._pairs if name == key]


def browser_form(**overrides):
    """Reproduce what a browser posts: the hidden 0 first, then 1 when the box is checked."""
    pairs = list(BASE_QUIZ.items())
    flags = (
        "random_selection",
        "shuffle_questions",
        "shuffle_answers",
        "allow_retakes",
        "show_correct_answers",
        "show_explanations",
        "enable_review",
        "is_public",
    )
    for flag in flags:
        pairs.append((flag, "0"))
        if overrides.pop(flag, False):
            pairs.append((flag, "1"))
    pairs.extend(overrides.items())
    return BrowserForm(pairs)


class CheckboxTests(unittest.TestCase):
    """Every checkbox arrives as ["0", "1"] when checked; it must read as true."""

    def test_checked_boxes_are_stored_true(self):
        data, errors = quizzes.normalize_quiz_form(
            browser_form(
                random_selection=True,
                shuffle_questions=True,
                shuffle_answers=True,
                allow_retakes=True,
                show_correct_answers=True,
                show_explanations=True,
                enable_review=True,
                is_public=True,
            ),
            set(),
        )
        self.assertEqual(errors, [])
        for key in (
            "random_selection",
            "shuffle_questions",
            "shuffle_answers",
            "allow_retakes",
            "show_correct_answers",
            "show_explanations",
            "enable_review",
        ):
            self.assertIs(data[key], True, key)
        self.assertIs(data["is_public"], False)

    def test_unchecked_boxes_are_stored_false(self):
        data, errors = quizzes.normalize_quiz_form(browser_form(), set())
        self.assertEqual(errors, [])
        for key in (
            "random_selection",
            "shuffle_questions",
            "shuffle_answers",
            "allow_retakes",
            "show_correct_answers",
            "show_explanations",
            "enable_review",
            "is_public",
        ):
            self.assertIs(data[key], False, key)

    def test_a_new_quiz_is_private_and_keeps_full_review(self):
        data, _ = quizzes.normalize_quiz_form(BrowserForm(BASE_QUIZ.items()), set())
        self.assertIs(data["is_public"], False)
        self.assertIs(data["allow_retakes"], True)
        self.assertIs(data["enable_review"], True)
        self.assertEqual(data["passing_score"], 70)

    def test_question_active_flag_reads_a_browser_checkbox(self):
        form = BrowserForm([("is_active", "0"), ("is_active", "1")])
        data, _ = admin_content.normalize_question_form(
            dict(
                form,
                category_id="2",
                question_text="Q?",
                question_type="mcq",
                explanation="E",
                option_0="a",
                option_1="b",
                correct_option="0",
            ),
            {2},
        )
        self.assertIs(data["is_active"], True)

    def test_multi_select_boxes_read_a_browser_checkbox(self):
        form = BrowserForm([("correct_option_0", "1"), ("correct_option_2", "1")])
        data, errors = admin_content.normalize_question_form(
            dict(
                form,
                category_id="2",
                question_text="Q?",
                question_type="multi_select",
                explanation="E",
                option_0="a",
                option_1="b",
                option_2="c",
                correct_option="0",
            ),
            {2},
        )
        self.assertEqual(errors, [])
        self.assertEqual(data["correct_options"], [0, 2])


def question(question_type, options, **extra):
    row = {
        "id": 1,
        "question_text": "Which option is right?",
        "options": options,
        "correct_option": 0,
        "correct_options": [0],
        "accepted_answers": [],
        "match_pairs": [],
        "correct_order": [],
        "explanation": "Because.",
        "question_type": question_type,
        "scenario_context": None,
        "category_id": 1,
        "category_name": "Phishing",
        "points": 1,
        "difficulty": "beginner",
    }
    row.update(extra)
    return row


class ShuffleTests(unittest.TestCase):
    """Shuffling must move every correct answer with its option."""

    def build(self, rows, quiz_overrides=None):
        quiz = {
            "questions_per_quiz": 10,
            "random_selection": False,
            "shuffle_questions": False,
            "shuffle_answers": True,
        }
        quiz.update(quiz_overrides or {})
        import random

        return quizzes.build_quiz_snapshot(rows, quiz, rng=random.Random(7))[0]

    def test_single_answer_keeps_its_text(self):
        row = question("mcq", ["Right", "Wrong", "Also wrong"])
        snapshot = self.build([row])
        self.assertEqual(snapshot["options"][snapshot["correct_option"]], "Right")

    def test_multi_select_keeps_every_answer(self):
        row = question(
            "multi_select", ["Right", "Wrong", "Also right"], correct_options=[0, 2]
        )
        snapshot = self.build([row])
        chosen = {snapshot["options"][index] for index in snapshot["correct_options"]}
        self.assertEqual(chosen, {"Right", "Also right"})
        self.assertNotIn("Wrong", chosen)

    def test_true_false_keeps_the_answer(self):
        row = question(
            "true_false", ["True", "False"], correct_option=1, correct_options=[1]
        )
        snapshot = self.build([row])
        self.assertEqual(snapshot["options"][snapshot["correct_option"]], "False")

    def test_ordering_keeps_the_sequence(self):
        row = question(
            "ordering", ["First", "Second", "Third"], correct_order=[0, 1, 2]
        )
        snapshot = self.build([row])
        # display_order[slot] is the position that item belongs at.
        rebuilt = [None] * len(snapshot["options"])
        for slot, position in enumerate(snapshot["display_order"]):
            rebuilt[position] = snapshot["options"][slot]
        self.assertEqual(rebuilt, ["First", "Second", "Third"])

    def test_matching_keeps_the_pairs(self):
        row = question(
            "matching",
            [],
            match_pairs=[{"left": "A", "right": "1"}, {"left": "B", "right": "2"}],
        )
        snapshot = self.build([row])
        for index, right_index in enumerate(snapshot["correct_right"]):
            self.assertEqual(
                snapshot["match_pairs"][index]["right"],
                snapshot["right_options"][right_index],
            )

    def test_shuffling_actually_moves_options(self):
        row = question("mcq", ["Right", "Wrong", "Also wrong", "Fourth"])
        snapshot = self.build([row])
        self.assertNotEqual(
            snapshot["options"], ["Right", "Wrong", "Also wrong", "Fourth"]
        )


class StructureTests(unittest.TestCase):
    """Cheap guards against the duplication the audit found."""

    def test_no_duplicate_top_level_functions(self):
        for path in sorted(ROOT.glob("app/**/*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            names = [
                node.name
                for node in tree.body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            duplicates = {name for name in names if names.count(name) > 1}
            self.assertEqual(duplicates, set(), f"{path} defines {duplicates} twice")

    def test_schema_declares_each_table_once(self):
        schema = (ROOT / "database" / "schema.sql").read_text(encoding="utf-8")
        tables = re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)", schema)
        duplicates = {name for name in tables if tables.count(name) > 1}
        self.assertEqual(duplicates, set(), f"schema.sql declares {duplicates} twice")

    def test_every_migration_is_listed_in_the_runner(self):
        import sys

        sys.path.insert(0, str(ROOT / "scripts"))
        from migrate import ORDER

        files = {path.name for path in (ROOT / "database").glob("migration_*.sql")}
        self.assertEqual(
            files, set(ORDER), "the runner and the migration files disagree"
        )


if __name__ == "__main__":
    unittest.main()
