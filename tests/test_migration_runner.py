"""Regression tests for SecureLearn's ordered, checksum-aware migration runner."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import migrate  # noqa: E402


class MigrationRunnerTests(unittest.TestCase):
    def test_every_migration_is_listed_once_in_dependency_order(self):
        paths = migrate.migrations()
        names = [path.name for path in paths]
        self.assertEqual(names, migrate.ORDER)
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(len(names), 14)

    def test_migration_checksums_are_sha256_hex(self):
        for path in migrate.migrations():
            digest = migrate.checksum(path)
            self.assertEqual(len(digest), 64)
            self.assertTrue(all(char in "0123456789abcdef" for char in digest))

    def test_exact_applied_checksums_are_accepted(self):
        paths = migrate.migrations()
        applied = {path.name: migrate.checksum(path) for path in paths[:3]}
        unknown, unverified, drifted = migrate.verify_applied(paths, applied)
        self.assertEqual(unknown, [])
        self.assertEqual(unverified, [])
        self.assertEqual(drifted, {})

    def test_changed_applied_migration_is_reported_as_drift(self):
        paths = migrate.migrations()
        applied = {paths[0].name: "0" * 64}
        unknown, unverified, drifted = migrate.verify_applied(paths, applied)
        self.assertEqual(unknown, [])
        self.assertEqual(unverified, [])
        self.assertIn(paths[0].name, drifted)
        self.assertNotEqual(drifted[paths[0].name][0], drifted[paths[0].name][1])

    def test_null_checksum_is_unverified_not_silently_accepted(self):
        paths = migrate.migrations()
        applied = {paths[0].name: None}
        unknown, unverified, drifted = migrate.verify_applied(paths, applied)
        self.assertEqual(unknown, [])
        self.assertEqual(unverified, [paths[0].name])
        self.assertEqual(drifted, {})

    def test_unknown_ledger_migration_is_reported(self):
        paths = migrate.migrations()
        unknown, unverified, drifted = migrate.verify_applied(
            paths, {"migration_removed.sql": "a" * 64}
        )
        self.assertEqual(unknown, ["migration_removed.sql"])
        self.assertEqual(unverified, [])
        self.assertEqual(drifted, {})

    def test_unlisted_migration_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            for name in migrate.ORDER:
                (directory / name).write_text("-- fixture\n", encoding="utf-8")
            (directory / "migration_unreviewed.sql").write_text(
                "-- not in dependency order\n", encoding="utf-8"
            )
            with (
                patch.object(migrate, "DATABASE_DIR", directory),
                self.assertRaises(SystemExit) as raised,
            ):
                migrate.migrations()
            self.assertIn("Unlisted migration", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
