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


class CaptureStateMixin:
    """Everything capture reads, canned."""

    def __init__(self, **state):
        super().__init__(home=state.pop("home", "/home/tester"), backend=state.pop("backend", "pacman"))
        self.values = state

    def helper_available(self, name):
        return True

    def cmd_present(self, name):
        return False

    def native_packages(self):
        return self.values.get("native", {"fd", "ripgrep"})

    def package_present(self, pkg):
        return pkg in self.values.get("packages", {"fd", "ripgrep", "zen-browser-bin"})

    def service_enabled(self, unit):
        return unit in self.values.get("services", {"docker.service"})

    def user_service_enabled(self, unit):
        return unit in self.values.get("user_services", set())

    def foreign_packages(self):
        return self.values.get("foreign", {"zen-browser-bin"})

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
        return {"en_US.UTF-8": ("en", "omarchy-language")}

    def enabled_services(self):
        return self.values.get("services", {"docker.service"})

    def enabled_user_services(self):
        return self.values.get("user_services", set())

    def git_config(self, key):
        return self.values.get("git", {"user.name": "Alex", "user.email": "alex@example.com"}).get(key, "")

    def tool_installed(self, tool):
        return tool in self.values.get("tools", {"claude", "vibe"})

    def hyprland_session(self):
        return self.values.get("hyprland", True)


class CaptureTestCase(unittest.TestCase):
    def setUp(self):
        self.bc = load_bearconfig()
        self._real_state = self.bc.State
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

    def state(self, **values):
        return type("CaptureState", (CaptureStateMixin, self.bc.State), {})(home=str(self.home), **values)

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


class SecretSanitizerTest(CaptureTestCase):
    next_index = 0
    def capture_one(self, content, name="note.txt"):
        (self.home / name).write_text(content)
        target = self.tmp / f"m{SecretSanitizerTest.next_index}.toml"
        SecretSanitizerTest.next_index += 1
        rc, out, err = self.capture(["capture", str(target), "--sections", "git", "--dotfiles", f"~/{name}"], state=self.state())
        return rc, out, target

    def test_each_secret_pattern_is_refused(self):
        cases = {
            "openai key sk-abcdefghijklmnop123456": "sk-",
            "github ghp_0123456789abcdefghijKL": "ghp_",
            "fine github_pat_11ABCDEFG0123456789_xyz": "github_pat_",
            "slack xoxb-1234567890-abcdefghij": "xox",
            "aws AKIAABCDEFGHIJKLMNOP": "AKIA",
            "google AIzaSyA1234567890abcdefghijklmnopq": "AIza",
            "-----BEGIN OPENSSH PRIVATE KEY-----\nb3l6\n": "PRIVATE KEY",
            "-----BEGIN RSA PRIVATE KEY-----\nzz\n": "PRIVATE KEY",
            "db password=hunter2": "password=",
            "api token=abc123": "token=",
        }
        for content, pattern in cases.items():
            with self.subTest(pattern=pattern):
                rc, out, target = self.capture_one(content)
                self.assertEqual(rc, 0)
                self.assertIn("matches a secret pattern, not captured", out)
                self.assertNotIn("dotfiles", target.read_text())

    def test_secret_filename_is_refused(self):
        (self.home / "ghp_token.txt").write_text("harmless content")
        rc, out, _ = self.capture(
            ["capture", str(self.tmp / "m.toml"), "--sections", "git", "--dotfiles", "~/ghp_token.txt"],
            state=self.state(),
        )
        self.assertEqual(rc, 0)
        self.assertIn("name matches a secret pattern", out)
        self.assertNotIn("dotfiles", Path(self.tmp / "m.toml").read_text())

    def test_clean_file_is_captured(self):
        (self.home / ".config").mkdir(exist_ok=True)
        (self.home / ".config" / "config.fish").write_text("set -g theme gruvbox\n")
        rc, out, _ = self.capture(
            ["capture", str(self.tmp / "m.toml"), "--sections", "git", "--dotfiles", "~/.config/config.fish"],
            state=self.state(),
        )
        self.assertEqual(rc, 0)
        config = self.bc.load_config(self.tmp / "m.toml")
        self.assertEqual(config["dotfiles"]["~/.config/config.fish"]["source"], ".config/config.fish")
        captured = self.tmp / "m.files" / ".config" / "config.fish"
        self.assertEqual(captured.read_text(), "set -g theme gruvbox\n")


class ForbiddenDirsTest(CaptureTestCase):
    next_index = 0
    def test_each_forbidden_directory_is_refused(self):
        for forbidden in ("~/.ssh", "~/.gnupg", "~/.aws", "~/.config/gh", "~/.config/1Password",
                          "~/.mozilla", "~/.config/chromium", "~/.config/google-chrome",
                          "~/.config/BraveSoftware", "~/.config/microsoft-edge", "~/.zen", "~/.config/zen"):
            with self.subTest(forbidden=forbidden):
                path = Path(os.path.expanduser(forbidden))
                path.mkdir(parents=True, exist_ok=True)
                (path / "config").write_text("harmless")
                target = self.tmp / f"forbidden{ForbiddenDirsTest.next_index}.toml"
                ForbiddenDirsTest.next_index += 1
                rc, out, _ = self.capture(
                    ["capture", str(target), "--sections", "git", "--dotfiles", f"{forbidden}/config"],
                    state=self.state(),
                )
                self.assertEqual(rc, 0)
                self.assertIn(f"{forbidden}/config: refused ({forbidden} is never captured)", out)
                self.assertNotIn("dotfiles", target.read_text())

    def test_path_inside_a_forbidden_tree_is_refused(self):
        deep = self.home / ".ssh" / "sub" / "deep"
        deep.parent.mkdir(parents=True)
        deep.write_text("harmless")
        rc, out, _ = self.capture(
            ["capture", str(self.tmp / "m.toml"), "--sections", "git", "--dotfiles", "~/.ssh/sub/deep"],
            state=self.state(),
        )
        self.assertIn("refused (~/.ssh is never captured)", out)


class CaptureSectionsTest(CaptureTestCase):
    def test_capture_writes_expected_sections(self):
        state = self.state(
            native={"fd"}, foreign={"zen-browser-bin"}, browser="zen", editor="zed", terminal="foot",
            shell="fish", theme="gruvbox", tz="Europe/Bratislava", loc="en_US.UTF-8",
            services={"docker.service"}, user_services={"foo.service"}, tools={"claude"},
            git={"user.name": "Alex", "user.email": "alex@example.com"},
        )
        rc, out, err = self.capture(["capture", str(self.tmp / "m.toml")], state=state)
        self.assertEqual(rc, 0)
        self.assertIn("Wrote", out)
        config = self.bc.load_config(self.tmp / "m.toml")
        self.assertEqual(config["version"], 1)
        self.assertEqual(config["packages"], {"native": ["fd"], "aur": ["zen-browser-bin"]})
        self.assertEqual(config["defaults"], {"browser": "zen", "editor": "zed", "terminal": "foot", "shell": "fish"})
        self.assertEqual(config["theme"], {"name": "gruvbox"})
        self.assertEqual(config["system"], {"timezone": "Europe/Bratislava", "locale": "en_US.UTF-8"})
        self.assertEqual(config["services"], {"enable": ["docker.service"], "user_enable": ["foo.service"]})
        self.assertEqual(config["tools"], {"install": ["claude"]})
        self.assertEqual(config["git"], {"name": "Alex", "email": "alex@example.com"})
        # The plan against the same state is empty: capture-then-apply is a
        # no-op, and a second apply of the captured file does nothing.
        ctx = self.bc.Context(self.tmp / "m.toml")
        actions, notes = self.bc.build_plan(config, state, ctx)
        self.assertEqual((actions, notes), ([], []))

    def test_captured_file_passes_check(self):
        rc, out, _ = self.capture(["capture", str(self.tmp / "m.toml")], state=self.state())
        self.assertEqual(rc, 0)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            check_rc = self.bc.main(["check", str(self.tmp / "m.toml")])
        self.assertEqual(check_rc, 0)
        self.assertIn("ok", out.getvalue())

    def test_git_section_holds_only_name_and_email(self):
        state = self.state(git={"user.name": "Alex", "user.email": "alex@example.com", "user.signingkey": "SECRETMATERIAL"})
        rc, _, _ = self.capture(["capture", str(self.tmp / "m.toml")], state=state)
        self.assertEqual(rc, 0)
        text = (self.tmp / "m.toml").read_text()
        self.assertNotIn("SECRETMATERIAL", text)
        self.assertNotIn("signingkey", text)
        config = self.bc.load_config(self.tmp / "m.toml")
        self.assertEqual(config["git"], {"name": "Alex", "email": "alex@example.com"})

    def test_theme_unknown_is_omitted(self):
        rc, out, _ = self.capture(["capture", str(self.tmp / "m.toml")], state=self.state(theme="Unknown"))
        self.assertEqual(rc, 0)
        self.assertIn("theme: no current theme", out)
        self.assertNotIn("theme", (self.tmp / "m.toml").read_text())

    def test_sections_flag_selects(self):
        rc, _, _ = self.capture(["capture", str(self.tmp / "m.toml"), "--sections", "defaults,git"], state=self.state())
        self.assertEqual(rc, 0)
        config = self.bc.load_config(self.tmp / "m.toml")
        self.assertIn("defaults", config)
        self.assertIn("git", config)
        self.assertNotIn("packages", config)

    def test_unknown_section_exits_two(self):
        rc, _, err = self.capture(["capture", str(self.tmp / "m.toml"), "--sections", "nope"], state=self.state())
        self.assertEqual(rc, 2)
        self.assertIn("unknown section", err)

    def test_hooks_cannot_be_captured(self):
        rc, _, err = self.capture(["capture", str(self.tmp / "m.toml"), "--sections", "hooks"], state=self.state())
        self.assertEqual(rc, 2)
        self.assertIn("hooks cannot be captured", err)

    def test_refuses_to_overwrite_without_force(self):
        write_toml(self.tmp, "m.toml", "existing\n")
        rc, _, err = self.capture(["capture", str(self.tmp / "m.toml")], state=self.state())
        self.assertEqual(rc, 1)
        self.assertIn("refusing to overwrite", err)
        self.assertEqual((self.tmp / "m.toml").read_text(), "existing\n")
        rc, _, _ = self.capture(["capture", str(self.tmp / "m.toml"), "--force"], state=self.state())
        self.assertEqual(rc, 0)
        self.assertIn("version = 1", (self.tmp / "m.toml").read_text())

    def test_unsupported_readers_produce_notes_not_crashes(self):
        class BareState(self.bc.State):
            def helper_available(self, name):
                return False

            def cmd_present(self, name):
                return False

        rc, out, _ = self.capture(["capture", str(self.tmp / "m.toml")], state=BareState(home=str(self.home), backend="pacman"))
        self.assertEqual(rc, 0)
        self.assertIn("packages: unsupported here (pacman not found)", out)
        self.assertIn("defaults: unsupported here (browser reader not found)", out)
        self.assertIn("theme: unsupported here", out)
        self.assertIn("git: unsupported here", out)
        config = self.bc.load_config(self.tmp / "m.toml")
        self.assertEqual(set(config), {"version", "name", "defaults"})
        self.assertEqual(set(config["defaults"]), {"shell"})


class CaptureDotfilesTest(CaptureTestCase):
    def test_directory_capture_and_apply_round_trip(self):
        nvim = self.home / ".config" / "nvim"
        (nvim / "lua").mkdir(parents=True)
        (nvim / "init.lua").write_text("vimscript\n")
        (nvim / "lua" / "opts.lua").write_text("opts\n")
        state = self.state()
        rc, out, _ = self.capture(["capture", str(self.tmp / "m.toml"), "--dotfiles", "~/.config/nvim"], state=state)
        self.assertEqual(rc, 0)
        config = self.bc.load_config(self.tmp / "m.toml")
        self.assertEqual(config["dotfiles"]["~/.config/nvim"], {"source": ".config/nvim", "mode": "copy"})
        captured = self.tmp / "m.files" / ".config" / "nvim"
        self.assertEqual((captured / "init.lua").read_text(), "vimscript\n")
        self.assertEqual((captured / "lua" / "opts.lua").read_text(), "opts\n")
        # The plan against the same state: the destination already matches.
        ctx = self.bc.Context(self.tmp / "m.toml")
        actions, notes = self.bc.build_plan(config, state, ctx)
        self.assertEqual((actions, notes), ([], []))

    def test_one_secret_file_inside_a_directory_skips_only_that_file(self):
        confdir = self.home / ".config" / "app"
        confdir.mkdir(parents=True)
        (confdir / "clean.conf").write_text("fine\n")
        (confdir / "token.conf").write_text("token=abc123\n")
        rc, out, _ = self.capture(
            ["capture", str(self.tmp / "m.toml"), "--sections", "git", "--dotfiles", "~/.config/app"],
            state=self.state(),
        )
        self.assertEqual(rc, 0)
        self.assertIn("content matches a secret pattern, not captured", out)
        captured = self.tmp / "m.files" / ".config" / "app"
        self.assertEqual((captured / "clean.conf").read_text(), "fine\n")
        self.assertFalse((captured / "token.conf").exists())

    def test_missing_path_is_listed(self):
        rc, out, _ = self.capture(
            ["capture", str(self.tmp / "m.toml"), "--sections", "git", "--dotfiles", "~/.nope"],
            state=self.state(),
        )
        self.assertEqual(rc, 0)
        self.assertIn("~/.nope: not found", out)


if __name__ == "__main__":
    unittest.main()
