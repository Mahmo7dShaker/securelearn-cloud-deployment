"""Environment-loading tests that never open the repository's .env file."""

import os
import subprocess
import sys
import unittest
from pathlib import Path


class DotenvLoadingTests(unittest.TestCase):
    def run_import_probe(self, disable_dotenv):
        code = r"""
import os
from pathlib import Path
from unittest.mock import patch

with patch("dotenv.load_dotenv") as loader:
    import app
    if os.environ.get("SECURELEARN_DISABLE_DOTENV") == "1":
        assert not loader.called
    else:
        loader.assert_called_once_with(
            Path(app.__file__).resolve().parent.parent / ".env",
            override=False,
        )
"""
        environment = dict(os.environ)
        environment.pop("SECURELEARN_DISABLE_DOTENV", None)
        if disable_dotenv:
            environment["SECURELEARN_DISABLE_DOTENV"] = "1"
        result = subprocess.run(
            [sys.executable, "-c", code],
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_isolated_mode_does_not_load_dotenv(self):
        self.run_import_probe(disable_dotenv=True)

    def test_local_development_keeps_default_dotenv_loading(self):
        self.run_import_probe(disable_dotenv=False)

    def test_integration_smoke_harness_respects_dotenv_opt_out(self):
        code = r"""
import importlib.util
import os
from pathlib import Path
from unittest.mock import patch

os.environ["SECURELEARN_DISABLE_DOTENV"] = "1"
script = Path("tests/integration_smoke.py").resolve()
spec = importlib.util.spec_from_file_location("securelearn_integration_smoke_test", script)
module = importlib.util.module_from_spec(spec)
with patch("dotenv.load_dotenv") as loader:
    spec.loader.exec_module(module)
    assert not loader.called
"""
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=Path(__file__).resolve().parents[1],
            env=dict(os.environ),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
