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


class FakeStateMixin:
    def __init__(self, **state):
        super().__init__(home=state.get("home", "/home/tester"), backend=state.get("backend", "pacman"))
        self.values = state

    def helper_available(self, name):
        return name in self.values.get("helpers", {"git", "systemctl", "timedatectl", "omarchy-pkg-present", "omarchy-theme-set", "omarchy-theme-current"})

    def cmd_present(self, name):
        return False

    def package_present(self, pkg):
        return pkg in self.values.get("packages", set())

    def default_browser(self):
        return self.values.get("browser", "zen")

    def default_editor(self):
        return self.values.get("editor", "zed")

    def default_terminal(self):
        return self.values.get("terminal", "foot")

    def login_shell(self):
        return self.values.get("shell", "fish")

    def current_theme(self):
        return self.values.get("theme", "gruvbox")

    def timezone(self):
        return self.values.get("tz", "Europe/Bratislava")

    def locale(self):
        return self.values.get("loc", "en_US.UTF-8")

    def locale_registry(self):
        return self.values.get("registry", {"en_US.UTF-8": ("en", "omarchy-language")})

    def service_enabled(self, unit):
        return unit in self.values.get("services", set())

    def user_service_enabled(self, unit):
        return unit in self.values.get("user_services", set())

    def git_config(self, key):
        return self.values.get("git", {}).get(key, "")

    def tool_installed(self, tool):
        return tool in self.values.get("tools", set())

    def is_root(self):
        return self.values.get("is_root", False)

    def sudo_usable(self):
        return self.values.get("sudo", True)

    def stdin_is_tty(self):
        return self.values.get("tty", False)

    def hyprland_session(self):
        return self.values.get("hyprland", True)


class ApplyTestCase(unittest.TestCase):
    def setUp(self):
        self.bc = load_bearconfig()
        self._real_state = self.bc.State
        self.bc.State = type("FakeState", (FakeStateMixin, self.bc.State), {})
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.home = self.tmp / "home"
        self.home.mkdir()
        self._home = unittest.mock.patch.dict(os.environ, {"HOME": str(self.home)})
        self._home.start()

    def tearDown(self):
        self._home.stop()
        self._tmp.cleanup()
        self.bc.State = self._real_state
        super().tearDown()

    def run_main(self, argv, stdin="", state=None, runner=None):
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


class DryRunTest(ApplyTestCase):
    FULL = (
        'version = 1\nname = "full"\n\n[packages]\nnative = ["fd"]\naur = ["zen-browser-bin"]\nremove = ["pinta"]\n'
        '\n[defaults]\nbrowser = "zen"\neditor = "zed"\nterminal = "foot"\nshell = "fish"\n'
        '\n[theme]\nname = "gruvbox"\n'
        '\n[system]\ntimezone = "Europe/Bratislava"\nlocale = "en_US.UTF-8"\n'
        '\n[services]\nenable = ["docker.service"]\nuser_enable = ["foo.service"]\n'
        '\n[tools]\ninstall = ["claude"]\n'
        '\n[git]\nname = "Alex"\nemail = "alex@example.com"\n'
        '\n[dotfiles]\n"~/.config/nvim" = { source = "nvim", mode = "copy" }\n'
        '\n[hooks]\npost = ["echo done"]\n'
    )

    READ_ONLY = (
        {"pacman"}, {"dpkg-query"}, {"omarchy-pkg-present"}, {"omarchy-default-browser"}, {"omarchy-default-editor"},
        {"omarchy-default-terminal"}, {"omarchy-theme-current"}, {"timedatectl"}, {"omarchy-language"},
        {"git"}, {"systemctl"}, {"omarchy-install-ai-cli"}, {"omarchy-install-hermes-cli"}, {"pgrep"},
    )

    def test_dry_run_makes_only_read_only_calls_and_writes_nothing(self):
        path = write_toml(self.tmp, "machine.toml", self.FULL)
        files_dir = self.tmp / "machine.files"
        files_dir.mkdir()
        (files_dir / "nvim").mkdir()
        (files_dir / "nvim" / "init.lua").write_text("vimscript")
        self.bc.State = self._real_state
        rc = self.run_main(["apply", str(path), "--dry-run", "--yes"])
        self.assertEqual(rc, 0)
        self.assertIn("Plan for full", self.output)
        self.assertNotIn("ok:", self.output)
        for call in self.recorder.calls:
            self.assertIn(call[0], {name for names in self.READ_ONLY for name in names}, f"non-read-only call: {call}")
            if call[0] == "systemctl":
                self.assertIn(call[1], ("is-enabled", "--user"))
                if call[1] == "--user":
                    self.assertEqual(call[2], "is-enabled")
            if call[0] == "git":
                self.assertEqual(call[1:3], ["config", "--global"])
            if call[0] == "dpkg-query":
                self.assertEqual(call[1], "-W")
            if call[0] == "sudo":
                self.fail(f"dry-run must not call sudo: {call}")
        self.assertNotIn("apt-get", [call[0] for call in self.recorder.calls])
        self.assertNotIn("bash", [call[0] for call in self.recorder.calls])
        # The dotfile destination was never written.
        self.assertFalse((self.home / ".config/nvim").exists())

    def test_dry_run_does_not_write_the_dotfiles_destination(self):
        body = 'version = 1\n\n[dotfiles]\n"~/plain" = { source = "note.txt" }\n'
        path = write_toml(self.tmp, "machine.toml", body)
        files_dir = self.tmp / "machine.files"
        files_dir.mkdir()
        (files_dir / "note.txt").write_text("hello")
        rc = self.run_main(["apply", str(path), "--dry-run", "--yes"])
        self.assertEqual(rc, 0)
        self.assertIn("copy ", self.output)
        self.assertFalse((self.home / "plain").exists())


class ApplyFlowTest(ApplyTestCase):
    def test_apply_yes_runs_the_plan(self):
        path = write_toml(self.tmp, "machine.toml", 'version = 1\n\n[packages]\nnative = ["fd"]\n')
        rc = self.run_main(["apply", str(path), "--yes"])
        self.assertEqual(rc, 0)
        self.assertIn(["omarchy-pkg-add", "fd"], self.recorder.calls)
        self.assertIn("ok: + fd (native)", self.output)
        self.assertIn("Applied.", self.output)

    def fake(self, **values):
        state_cls = type("FakeState", (FakeStateMixin, self._real_state), {})
        return state_cls(**values)

    def test_matching_state_is_nothing_to_do(self):
        path = write_toml(self.tmp, "machine.toml", 'version = 1\n\n[packages]\nnative = ["fd"]\n')
        rc = self.run_main(["apply", str(path), "--yes"], state=self.fake(packages={"fd"}))
        self.assertEqual(rc, 0)
        self.assertIn("Nothing to do.", self.output)
        self.assertEqual(self.recorder.calls, [])

    def test_failed_step_does_not_stop_the_rest(self):
        path = write_toml(self.tmp, "machine.toml", 'version = 1\n\n[packages]\nnative = ["fd", "ripgrep"]\n')
        recorder = RecordingRunner(responses={("omarchy-pkg-add", "fd"): (1, "")})
        rc = self.run_main(["apply", str(path), "--yes"], runner=recorder)
        self.assertEqual(rc, 1)
        self.assertIn(["omarchy-pkg-add", "fd"], recorder.calls)
        self.assertIn(["omarchy-pkg-add", "ripgrep"], recorder.calls)
        self.assertIn("FAILED: + fd (native)", self.output)
        self.assertIn("ok: + ripgrep (native)", self.output)
        self.assertIn("Failed steps:", self.output)
        self.assertIn("+ fd (native)", self.output.split("Failed steps:")[1])

    def test_hooks_never_run_without_allow_hooks(self):
        path = write_toml(self.tmp, "machine.toml", 'version = 1\n\n[hooks]\npost = ["echo done"]\n')
        rc = self.run_main(["apply", str(path), "--yes"])
        self.assertEqual(rc, 0)
        self.assertNotIn(["bash", "-c", "echo done"], self.recorder.calls)
        self.assertIn("hooks skipped: pass --allow-hooks to run them", self.output)
        rc = self.run_main(["apply", str(path), "--yes", "--allow-hooks"])
        self.assertEqual(rc, 0)
        self.assertIn(["bash", "-c", "echo done"], self.recorder.calls)

    def test_prompt_declined_applies_nothing(self):
        path = write_toml(self.tmp, "machine.toml", 'version = 1\n\n[packages]\nnative = ["fd"]\n')
        rc = self.run_main(["apply", str(path)], stdin="")
        self.assertEqual(rc, 0)
        self.assertIn("Nothing applied.", self.output)
        self.assertEqual(self.recorder.calls, [])
        rc = self.run_main(["apply", str(path)], stdin="n\n")
        self.assertEqual(rc, 0)
        self.assertEqual(self.recorder.calls, [])

    def test_prompt_accepted_applies(self):
        path = write_toml(self.tmp, "machine.toml", 'version = 1\n\n[packages]\nnative = ["fd"]\n')
        rc = self.run_main(["apply", str(path)], stdin="y\n")
        self.assertEqual(rc, 0)
        self.assertIn(["omarchy-pkg-add", "fd"], self.recorder.calls)

    def test_sudo_section_skipped_without_sudo_and_tty(self):
        path = write_toml(
            self.tmp, "machine.toml",
            'version = 1\n\n[system]\ntimezone = "Europe/Bratislava"\n\n[git]\nname = "Alex"\n',
        )
        state = self.fake(tz="UTC", git={}, sudo=False, tty=False, helpers={"git", "timedatectl"})
        rc = self.run_main(["apply", str(path), "--yes"], state=state)
        self.assertEqual(rc, 0)
        self.assertIn("skipped (sudo not usable non-interactively): timezone:", self.output)
        self.assertIn(["git", "config", "--global", "user.name", "Alex"], self.recorder.calls)
        self.assertNotIn(["sudo", "timedatectl", "set-timezone", "Europe/Bratislava"], self.recorder.calls)

    def test_sudo_section_runs_from_a_terminal(self):
        path = write_toml(self.tmp, "machine.toml", 'version = 1\n\n[system]\ntimezone = "Europe/Bratislava"\n')
        state = self.fake(tz="UTC", sudo=False, tty=True, helpers={"timedatectl"})
        rc = self.run_main(["apply", str(path), "--yes"], state=state, runner=RecordingRunner(responses={("sudo", "-n", "true"): (1, "")}))
        self.assertEqual(rc, 0)
        self.assertIn(["sudo", "timedatectl", "set-timezone", "Europe/Bratislava"], self.recorder.calls)

    def test_headless_machine_reports_unsupported_without_failing(self):
        # A server with no Hyprland session: desktop sections come back as
        # notes, the run still exits 0 and no desktop helper is ever called.
        path = write_toml(self.tmp, "machine.toml", 'version = 1\n\n[theme]\nname = "gruvbox"\n\n[defaults]\nbrowser = "zen"\n')
        state = self.fake(theme="catppuccin", browser="firefox", hyprland=False)
        rc = self.run_main(["apply", str(path), "--dry-run", "--yes"], state=state)
        self.assertEqual(rc, 0)
        self.assertIn("unsupported here: theme (no Hyprland session)", self.output)
        self.assertIn("unsupported here: browser (no Hyprland session)", self.output)
        called = [call[0] for call in self.recorder.calls]
        self.assertNotIn("omarchy-theme-set", called)
        self.assertNotIn("omarchy-default-browser", called)

    def test_only_applies_the_chosen_sections(self):
        path = write_toml(
            self.tmp, "machine.toml",
            'version = 1\n\n[packages]\nnative = ["fd"]\n\n[git]\nname = "Alex"\n',
        )
        state = self.fake(git={})
        rc = self.run_main(["apply", str(path), "--yes", "--only", "git"], state=state)
        self.assertEqual(rc, 0)
        self.assertEqual(self.recorder.calls, [["git", "config", "--global", "user.name", "Alex"]])

    def test_bad_file_exits_two(self):
        path = write_toml(self.tmp, "machine.toml", "version = 7\n")
        rc = self.run_main(["apply", str(path), "--yes"])
        self.assertEqual(rc, 2)
        self.assertIn("error:", self.stderr)

    def test_unknown_only_section_exits_two(self):
        path = write_toml(self.tmp, "machine.toml", 'version = 1\n\n[git]\nname = "Alex"\n')
        rc = self.run_main(["apply", str(path), "--yes", "--only", "nope"])
        self.assertEqual(rc, 2)
        self.assertIn("unknown section", self.stderr)


if __name__ == "__main__":
    unittest.main()
