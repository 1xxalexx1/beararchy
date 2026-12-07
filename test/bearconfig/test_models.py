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


class StubResult:
    def __init__(self, rc, stdout, stderr):
        self.rc = rc
        self.stdout = stdout
        self.stderr = stderr


class RecordingRunner:
    """Stands in for Runner.run: records argv, answers from a script."""

    def __init__(self, responses=None, default=(0, "")):
        self.calls = []
        self.responses = {tuple(key): value for key, value in (responses or {}).items()}
        self.default = default

    def run(self, argv, input_text=None, env=None):
        self.calls.append(list(argv))
        rc, out = self.responses.get(tuple(argv), self.default)
        return StubResult(rc, out, "boom" if rc else "")


CATALOG = [
    {"id": "qwen3.8-27b-gufo", "kind": "text", "memory_gib": 21.2, "context": 131072, "decode_tok_s": 41.5,
     "fits": True, "best": True, "download_bytes": 10 * 1024 ** 3},
    {"id": "small-coder", "kind": "text", "memory_gib": 8, "context": 65536, "decode_tok_s": 90, "fits": True},
    {"id": "deepseek-v4p1-flash", "kind": "text", "memory_gib": 141, "context": 262144, "decode_tok_s": 74, "fits": False},
    {"id": "image-maker", "kind": "image", "memory_gib": 12, "fits": True, "best": True},
]


class ModelsStateMixin:
    """A State whose models answers are constructor arguments."""

    def __init__(self, **state):
        super().__init__(home=state.pop("home", "/home/tester"))
        self.values = state

    def helper_available(self, name):
        return name in self.values.get("helpers", {"omarchy-models"})

    def cmd_present(self, name):
        return False

    def models_list(self):
        return self.values.get("catalog", CATALOG)

    def models_status(self):
        return self.values.get("status", {"models": {}})

    def sudo_usable(self):
        return self.values.get("sudo", True)

    def stdin_is_tty(self):
        return self.values.get("tty", False)

    def hyprland_session(self):
        return self.values.get("hyprland", False)


class ModelsPlanTest(ModelsTestCase):
    def setUp(self):
        super().setUp()
        self.state_cls = type("ModelsState", (ModelsStateMixin, self.bc.State), {})

    def plan(self, text, state=None):
        config = self.bc.load_config(self.file(text))
        ctx = self.bc.Context(self.tmp / "machine.toml")
        return self.bc.build_plan(config, state or self.state_cls(), ctx)

    def texts(self, actions):
        return [action.text for action in actions]

    def test_model_already_set_up_is_a_noop(self):
        state = self.state_cls(status={"models": {"qwen3.8-27b-gufo": {"unit": "inactive"}}})
        actions, notes = self.plan('version = 1\n\n[models]\nuse = ["qwen3.8-27b-gufo"]\n', state)
        self.assertEqual((actions, notes), ([], []))

    def test_missing_model_is_set_up_detached(self):
        actions, notes = self.plan('version = 1\n\n[models]\nuse = ["qwen3.8-27b-gufo"]\n')
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].text, "use qwen3.8-27b-gufo (download ~10.0 GiB)")
        self.assertEqual(actions[0].argv, ["omarchy-models", "use", "qwen3.8-27b-gufo", "--detach"])
        self.assertTrue(actions[0].requires_yes)
        self.assertFalse(actions[0].needs_sudo)
        self.assertEqual(notes, [])

    def test_recipe_without_a_download_size_lists_without_one(self):
        actions, _ = self.plan('version = 1\n\n[models]\nuse = ["small-coder"]\n')
        self.assertEqual(self.texts(actions), ["use small-coder"])

    def test_unknown_recipe_is_a_failed_step(self):
        actions, notes = self.plan('version = 1\n\n[models]\nuse = ["ghost-model"]\n')
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].fail_reason, "unknown recipe")
        self.assertIsNone(actions[0].argv)
        self.assertEqual(notes, [])

    def test_recipe_that_does_not_fit_is_a_failed_step(self):
        actions, notes = self.plan('version = 1\n\n[models]\nuse = ["deepseek-v4p1-flash"]\n')
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].fail_reason, "does not fit this machine")
        self.assertIsNone(actions[0].argv)
        self.assertEqual(notes, [])

    def test_best_kind_resolves_to_the_best_recipe_of_that_kind(self):
        actions, notes = self.plan('version = 1\n\n[models]\nuse = ["best:image"]\n')
        self.assertEqual(self.texts(actions), ["use image-maker"])
        self.assertEqual(actions[0].argv, ["omarchy-models", "use", "image-maker", "--detach"])

    def test_best_kind_already_set_up_is_a_noop(self):
        state = self.state_cls(status={"models": {"image-maker": {"unit": "active"}}})
        actions, notes = self.plan('version = 1\n\n[models]\nuse = ["best:image"]\n', state)
        self.assertEqual((actions, notes), ([], []))

    def test_best_kind_without_a_best_recipe_is_a_failed_step(self):
        actions, _ = self.plan('version = 1\n\n[models]\nuse = ["best:music"]\n')
        self.assertEqual(actions[0].text, "use best:music")
        self.assertEqual(actions[0].fail_reason, "no best music recipe on this machine")

    def test_duplicate_entries_are_planned_once(self):
        actions, _ = self.plan('version = 1\n\n[models]\nuse = ["small-coder", "small-coder"]\n')
        self.assertEqual(self.texts(actions), ["use small-coder"])

    def test_missing_helper_is_unsupported(self):
        actions, notes = self.plan('version = 1\n\n[models]\nuse = ["best:text"]\n', self.state_cls(helpers=set()))
        self.assertEqual(actions, [])
        self.assertEqual(notes, [("models", "unsupported here: models (omarchy-models not found)")])

    def test_unreadable_catalog_is_unsupported(self):
        actions, notes = self.plan('version = 1\n\n[models]\nuse = ["best:text"]\n', self.state_cls(catalog=None))
        self.assertEqual(actions, [])
        self.assertEqual(notes, [("models", "unsupported here: models (couldn't read the recipe catalog)")])

    def test_unreadable_status_is_unsupported(self):
        actions, notes = self.plan('version = 1\n\n[models]\nuse = ["best:text"]\n', self.state_cls(status=None))
        self.assertEqual(actions, [])
        self.assertEqual(notes, [("models", "unsupported here: models (couldn't read which models are set up)")])

    def test_the_plan_marks_a_step_that_will_fail(self):
        config = self.bc.load_config(self.file('version = 1\nname = "lab"\n\n[models]\nuse = ["ghost-model"]\n'))
        actions, notes = self.bc.build_plan(config, self.state_cls(), self.bc.Context(self.tmp / "machine.toml"))
        text = self.bc.render_plan(actions, notes, config, self.tmp / "machine.toml")
        self.assertIn("models:", text)
        self.assertIn("use ghost-model (will fail: unknown recipe)", text)


class ModelsApplyTest(ModelsTestCase):
    def setUp(self):
        super().setUp()
        self._real_state = self.bc.State
        self.home = self.tmp / "home"
        self.home.mkdir()
        self._home = unittest.mock.patch.dict(os.environ, {"HOME": str(self.home)})
        self._home.start()

    def tearDown(self):
        self._home.stop()
        self.bc.State = self._real_state
        super().tearDown()

    def state(self, **values):
        return type("ModelsState", (ModelsStateMixin, self.bc.State), {})(home=str(self.home), **values)

    def run_main(self, argv, state=None, runner=None, stdin=""):
        real_state = self.bc.State
        if state is not None:
            self.bc.State = lambda: state
        self.recorder = runner or RecordingRunner()
        self.bc.RUNNER = self.recorder
        try:
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                with unittest.mock.patch("sys.stdin", io.StringIO(stdin)):
                    rc = self.bc.main(argv)
            self.output = out.getvalue()
            self.stderr = err.getvalue()
            return rc
        finally:
            self.bc.State = real_state

    def test_setup_runs_only_with_yes(self):
        path = self.file('version = 1\n\n[models]\nuse = ["small-coder"]\n')
        rc = self.run_main(["apply", str(path), "--yes"], state=self.state())
        self.assertEqual(rc, 0)
        self.assertIn(["omarchy-models", "use", "small-coder", "--detach"], self.recorder.calls)
        self.assertIn("ok: use small-coder", self.output)
        # Accepting the prompt is not enough: weights need --yes, and the
        # skipped step is reported rather than silently dropped.
        rc = self.run_main(["apply", str(path)], state=self.state(), stdin="y\n")
        self.assertEqual(rc, 0)
        self.assertNotIn(["omarchy-models", "use", "small-coder", "--detach"], self.recorder.calls)
        self.assertIn("skipped (pass --yes to download the weights): use small-coder", self.output)

    def test_failed_step_exits_one_and_lists_the_reason(self):
        path = self.file('version = 1\n\n[models]\nuse = ["ghost-model"]\n')
        rc = self.run_main(["apply", str(path), "--yes"], state=self.state())
        self.assertEqual(rc, 1)
        self.assertIn("FAILED: use ghost-model (unknown recipe)", self.output)
        self.assertIn("Failed steps:", self.output)
        self.assertIn("use ghost-model (unknown recipe)", self.output.split("Failed steps:")[1])
        # Nothing was run: a failed step never falls back to a command.
        self.assertEqual(self.recorder.calls, [])

    def test_dry_run_queries_only_and_writes_nothing(self):
        path = self.file('version = 1\n\n[models]\nuse = ["small-coder"]\n')
        rc = self.run_main(["apply", str(path), "--dry-run"], state=self.state())
        self.assertEqual(rc, 0)
        self.assertIn("use small-coder", self.output)
        self.assertNotIn("ok:", self.output)
        self.assertEqual(self.recorder.calls, [])
        # The setup command was never issued, weights never touched.


class ModelsCaptureTest(ModelsTestCase):
    def setUp(self):
        super().setUp()
        self._real_state = self.bc.State
        self.home = self.tmp / "home"
        self.home.mkdir()
        self._home = unittest.mock.patch.dict(os.environ, {"HOME": str(self.home)})
        self._home.start()

    def tearDown(self):
        self._home.stop()
        self.bc.State = self._real_state
        super().tearDown()

    def state(self, **values):
        return type("CaptureState", (ModelsStateMixin, self.bc.State), {})(home=str(self.home), **values)

    def capture(self, argv, state=None):
        real_state = self.bc.State
        if state is not None:
            self.bc.State = lambda: state
        try:
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = self.bc.main(argv)
            return rc, out.getvalue(), err.getvalue()
        finally:
            self.bc.State = real_state

    def target(self):
        return self.tmp / "m.toml"

    def test_capture_records_exact_recipe_names(self):
        status = {
            "models": {
                "qwen3.8-27b-gufo": {"unit": "inactive"},
                "image-maker": {"unit": "active", "kind": "image"},
            },
            "last": "qwen3.8-27b-gufo",
            "best": "qwen3.8-27b-gufo",
        }
        rc, out, _ = self.capture(["capture", str(self.target())], state=self.state(status=status))
        self.assertEqual(rc, 0)
        config = self.bc.load_config(self.target())
        self.assertEqual(config["models"], {"use": ["image-maker", "qwen3.8-27b-gufo"]})
        self.assertNotIn("best:", self.target().read_text())

    def test_capture_skips_with_a_note_when_omarchy_models_is_absent(self):
        rc, out, _ = self.capture(["capture", str(self.target())], state=self.state(helpers=set()))
        self.assertEqual(rc, 0)
        self.assertIn("models: unsupported here (omarchy-models not found)", out)
        self.assertNotIn("[models]", self.target().read_text())

    def test_capture_notes_an_unreadable_status(self):
        rc, out, _ = self.capture(["capture", str(self.target())], state=self.state(status=None))
        self.assertEqual(rc, 0)
        self.assertIn("models: unsupported here (couldn't read which models are set up)", out)

    def test_capture_leaves_a_model_being_removed_out(self):
        status = {"models": {"small-coder": {"unit": "removing"}}}
        rc, out, _ = self.capture(["capture", str(self.target())], state=self.state(status=status))
        self.assertEqual(rc, 0)
        self.assertIn("models: small-coder is being removed, not captured", out)
        self.assertNotIn("[models]", self.target().read_text())

    def test_capture_round_trip_plans_nothing(self):
        status = {"models": {"qwen3.8-27b-gufo": {"unit": "active"}}}
        state = self.state(status=status)
        rc, _, _ = self.capture(["capture", str(self.target()), "--sections", "models"], state=state)
        self.assertEqual(rc, 0)
        config = self.bc.load_config(self.target())
        self.assertEqual(set(config), {"version", "name", "models"})
        actions, notes = self.bc.build_plan(config, state, self.bc.Context(self.target()))
        self.assertEqual((actions, notes), ([], []))

    def test_captured_file_passes_check(self):
        status = {"models": {"qwen3.8-27b-gufo": {"unit": "active"}}}
        rc, _, _ = self.capture(["capture", str(self.target())], state=self.state(status=status))
        self.assertEqual(rc, 0)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            check_rc = self.bc.main(["check", str(self.target())])
        self.assertEqual(check_rc, 0)
        self.assertIn("models: qwen3.8-27b-gufo", out.getvalue())


if __name__ == "__main__":
    unittest.main()
