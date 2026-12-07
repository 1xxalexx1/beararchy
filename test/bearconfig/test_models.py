import contextlib
import importlib.machinery
import importlib.util
import io
import os
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_bearconfig():
    """Load bin/bearconfig (no .py extension) as a fresh module."""
    loader = importlib.machinery.SourceFileLoader("bearconfig_under_test", str(ROOT / "bin" / "bearconfig"))
    spec = importlib.util.spec_from_loader("bearconfig_under_test", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def write_toml(directory, name, text):
    path = Path(directory) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


class ModelsTestCase(unittest.TestCase):
    def setUp(self):
        self.bc = load_bearconfig()
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def file(self, text, name="machine.toml"):
        return write_toml(self.tmp, name, text)

    def load(self, text, name="machine.toml"):
        return self.bc.load_config(self.file(text, name))

    def load_error(self, text):
        with self.assertRaises(self.bc.ConfigError) as raised:
            self.load(text)
        return str(raised.exception)


class ModelsSchemaTest(ModelsTestCase):
    def test_entries_load(self):
        config = self.load('version = 1\n\n[models]\nuse = ["best:text", "qwen3.8-27b-gufo", "best:image"]\n')
        self.assertEqual(config["models"], {"use": ["best:text", "qwen3.8-27b-gufo", "best:image"]})

    def test_every_kind_is_accepted(self):
        for kind in self.bc.MODEL_KINDS:
            with self.subTest(kind=kind):
                self.load(f'version = 1\n\n[models]\nuse = ["best:{kind}"]\n')

    def test_unknown_kind_is_an_error(self):
        self.assertIn("unknown kind in 'best:code'", self.load_error('version = 1\n\n[models]\nuse = ["best:code"]\n'))

    def test_uppercase_best_is_an_error(self):
        self.assertIn("must be best:<kind>", self.load_error('version = 1\n\n[models]\nuse = ["Best:text"]\n'))

    def test_bare_best_is_an_error(self):
        self.assertIn("must be best:<kind>", self.load_error('version = 1\n\n[models]\nuse = ["best"]\n'))

    def test_recipe_name_with_a_space_is_an_error(self):
        self.assertIn("must be best:<kind>", self.load_error('version = 1\n\n[models]\nuse = ["best text"]\n'))

    def test_unknown_key_is_an_error(self):
        self.assertIn("unknown key in [models]: 'remove'", self.load_error('version = 1\n\n[models]\nremove = ["qwen3.8-27b-gufo"]\n'))

    def test_use_must_be_a_list(self):
        self.assertIn("must be a list of non-empty strings", self.load_error('version = 1\n\n[models]\nuse = "best:text"\n'))

    def test_check_lists_the_entries(self):
        path = self.file('version = 1\nname = "lab"\n\n[models]\nuse = ["best:text", "qwen3.8-27b-gufo"]\n')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = self.bc.main(["check", str(path)])
        self.assertEqual(rc, 0)
        self.assertIn("  models: best:text, qwen3.8-27b-gufo", out.getvalue())

    def test_emit_writes_the_section(self):
        config = self.load('version = 1\n\n[models]\nuse = ["best:text", "qwen3.8-27b-gufo"]\n')
        text = self.bc.emit_toml({"version": 1, "models": config["models"]})
        self.assertIn("[models]", text)
        self.assertIn('use = ["best:text", "qwen3.8-27b-gufo"]', text)
        # What emit writes loads back unchanged.
        back = write_toml(self.tmp, "round.toml", text)
        self.assertEqual(self.bc.load_config(back)["models"], config["models"])


if __name__ == "__main__":
    unittest.main()
