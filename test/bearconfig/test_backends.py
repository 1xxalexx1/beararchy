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


def write_file(directory, name, text):
    path = Path(directory) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


class StubResult:
    def __init__(self, rc, stdout, stderr=""):
        self.rc = rc
        self.stdout = stdout
        self.stderr = stderr


class RecordingRunner:
    """Stands in for Runner.run: records argv and env, answers from a table."""

    def __init__(self, responses=None, default=(0, "")):
        self.calls = []
        self.envs = []
        self.responses = {tuple(key): value for key, value in (responses or {}).items()}
        self.default = default

    def run(self, argv, input_text=None, env=None):
        self.calls.append(list(argv))
        self.envs.append(env)
        rc, out = self.responses.get(tuple(argv), self.default)
        return StubResult(rc, out, "boom" if rc else "")


class BackendSelectionTest(unittest.TestCase):
    def setUp(self):
        self.bc = load_bearconfig()
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def detect(self, os_release_text):
        path = write_file(self.tmp, "os-release", os_release_text)
        state = self.bc.State(home=str(self.tmp), os_release_path=path)
        return state.package_backend_name()

    def test_arch_id_selects_pacman(self):
        self.assertEqual(self.detect('NAME="Arch Linux"\nID=arch\n'), "pacman")

    def test_arch_derivative_id_like_selects_pacman(self):
        self.assertEqual(self.detect('NAME="Beararchy"\nID=beararchy\nID_LIKE=arch\n'), "pacman")
        self.assertEqual(self.detect('NAME="CachyOS"\nID="cachyos"\nID_LIKE="arch"\n'), "pacman")

    def test_debian_id_selects_apt(self):
        self.assertEqual(
            self.detect('PRETTY_NAME="Debian GNU/Linux 13 (trixie)"\nID=debian\nVERSION_ID="13"\n'),
            "apt",
        )

    def test_ubuntu_and_derivatives_select_apt(self):
        self.assertEqual(self.detect('ID=ubuntu\nID_LIKE=debian\n'), "apt")
        self.assertEqual(self.detect('ID=linuxmint\nID_LIKE="ubuntu debian"\n'), "apt")
        self.assertEqual(self.detect("ID='pop'\nID_LIKE='ubuntu debian'\n"), "apt")

    def test_unknown_distro_returns_none(self):
        self.assertIsNone(self.detect('NAME="Fedora Linux"\nID=fedora\n'))
        self.assertIsNone(self.detect("# comment only\n"))

    def test_missing_os_release_returns_none(self):
        state = self.bc.State(home=str(self.tmp), os_release_path=self.tmp / "missing-os-release")
        self.assertIsNone(state.package_backend_name())

    def test_explicit_backend_overrides_os_release(self):
        debian_os = write_file(self.tmp, "os-release", "ID=debian\n")
        state = self.bc.State(home=str(self.tmp), backend="pacman", os_release_path=debian_os)
        self.assertEqual(state.package_backend_name(), "pacman")
        state.backend_override = "apt"
        self.assertEqual(state.package_backend_name(), "apt")

    def test_cli_backend_flag_accepted_before_and_after_subcommand(self):
        parser = self.bc.build_parser()
        args = parser.parse_args(["apply", "m.toml", "--backend", "apt", "--dry-run"])
        self.assertEqual(args.backend, "apt")
        args = parser.parse_args(["--backend", "pacman", "apply", "m.toml", "--dry-run"])
        self.assertEqual(args.backend, "pacman")
        args = parser.parse_args(["capture", "m.toml", "--backend", "apt"])
        self.assertEqual(args.backend, "apt")
        args = parser.parse_args(["apply", "m.toml"])
        self.assertIsNone(args.backend)

    def test_invalid_cli_backend_exits_two(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as raised:
                self.bc.main(["apply", "m.toml", "--backend", "dnf"])
        self.assertEqual(raised.exception.code, 2)
        self.assertIn("invalid choice: 'dnf'", err.getvalue())

    def test_unknown_distro_plans_unsupported_note(self):
        fedora_os = write_file(self.tmp, "os-release", "ID=fedora\n")
        cfg_path = write_file(self.tmp, "m.toml", 'version = 1\n\n[packages]\nnative = ["git"]\n')
        config = self.bc.load_config(cfg_path)
        state = self.bc.State(home=str(self.tmp), os_release_path=fedora_os)
        actions, notes = self.bc.build_plan(config, state, self.bc.Context(cfg_path))
        self.assertEqual(actions, [])
        self.assertEqual(len(notes), 1)
        self.assertEqual(notes[0][0], "packages")
        self.assertIn("unsupported here:", notes[0][1])
        self.assertIn("--backend", notes[0][1])


class PackageMapTest(unittest.TestCase):
    def setUp(self):
        self.bc = load_bearconfig()
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self._env = unittest.mock.patch.dict(os.environ, {"OMARCHY_PATH": str(ROOT), "HOME": str(self.tmp)})
        self._env.start()

    def tearDown(self):
        self._env.stop()
        self._tmp.cleanup()

    def test_shipped_package_map_loads(self):
        pkg_map = self.bc.load_package_map()
        self.assertIn("fd", pkg_map)
        self.assertEqual(pkg_map["fd"], "fd-find")
        self.assertEqual(pkg_map["openssh"], "openssh-server")
        self.assertEqual(pkg_map["nvim"], "neovim")
        self.assertIsInstance(pkg_map["mise-bin"], dict)
        self.assertTrue(pkg_map["mise-bin"]["skip"])

    def test_every_package_in_shipped_profiles_is_mapped_or_explicitly_skipped(self):
        pkg_map = self.bc.load_package_map()
        shipped_profiles = sorted(
            path for path in (ROOT / "profiles").glob("*.toml") if path.name not in self.bc.NON_PROFILE_FILES
        )
        self.assertTrue(shipped_profiles)
        seen = set()
        for path in shipped_profiles:
            config = self.bc.load_config(path)
            packages = config.get("packages", {})
            for key in ("native", "aur", "remove"):
                for name in packages.get(key, []):
                    seen.add(name)
                    self.assertIn(
                        name,
                        pkg_map,
                        f"package {name!r} from {path.name} [{key}] is missing from profiles/package-map.toml",
                    )
                    entry = pkg_map[name]
                    if isinstance(entry, str):
                        self.assertTrue(entry.strip(), f"empty apt mapping for {name!r}")
                    else:
                        self.assertIsInstance(entry, dict)
                        self.assertTrue(entry.get("skip"), f"skip entry for {name!r} needs a reason")
        # Sanity check: we actually checked a meaningful set of packages.
        self.assertGreaterEqual(len(seen), 20)

    def test_package_map_is_not_exposed_as_a_profile(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = self.bc.main(["profiles"])
        self.assertEqual(rc, 0)
        self.assertNotIn("package-map", out.getvalue())

        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = self.bc.main(["check", "profile:package-map"])
        self.assertEqual(rc, 2)
        self.assertIn("no profile named 'package-map'", err.getvalue())

    def test_invalid_package_map_entries_are_rejected(self):
        bad_cases = [
            '[apt]\nfd = ""\n',
            '[apt]\nfd = 123\n',
            '[apt]\nfd = { skip = "" }\n',
            '[apt]\nfd = { skip = true }\n',
            '[apt]\nfd = { reason = "nope" }\n',
            'apt = "not-a-table"\n',
        ]
        for idx, body in enumerate(bad_cases):
            with self.subTest(idx=idx):
                path = write_file(self.tmp, f"bad{idx}.toml", body)
                with self.assertRaises(self.bc.ConfigError):
                    self.bc.load_package_map(path)


class BackendFixtureStateMixin:
    """Hermetic State for comparing pacman and apt plans from fixtures."""

    def __init__(self, **state):
        super().__init__(home=state.get("home", "/home/tester"), backend=state.get("backend"))
        self.values = state

    def os_release(self):
        return self.values.get("os_release", {})

    def helper_available(self, name):
        return name in self.values.get("helpers", set())

    def cmd_present(self, name):
        return name in self.values.get("cmds", set())

    def is_root(self):
        return self.values.get("is_root", False)

    def sudo_usable(self):
        if self.is_root():
            return True
        return self.values.get("sudo", True)

    def stdin_is_tty(self):
        return self.values.get("tty", False)

    def package_present(self, name):
        if "omarchy-pkg-present" not in self.values.get("helpers", set()):
            return None
        return name in self.values.get("pacman_installed", set())

    def apt_package_present(self, name):
        if "dpkg-query" not in self.values.get("helpers", set()):
            return None
        return name in self.values.get("apt_installed", set())

    def apt_manual_packages(self):
        if "apt-mark" not in self.values.get("helpers", set()):
            return None
        return set(self.values.get("apt_manual", set()))

    def package_map(self, backend="apt"):
        if "package_map" in self.values:
            return self.values["package_map"]
        return super().package_map(backend=backend)

    def service_enabled(self, unit):
        if "systemctl" not in self.values.get("helpers", set()):
            return None
        return unit in self.values.get("services", set())

    def user_service_enabled(self, unit):
        if "systemctl" not in self.values.get("helpers", set()):
            return None
        return unit in self.values.get("user_services", set())

    def login_shell(self):
        return self.values.get("shell", "bash")

    def hyprland_session(self):
        return self.values.get("hyprland", False)


class DualBackendPlanFixtureTest(unittest.TestCase):
    FIXTURE_CONFIG = """
version = 1
name = "dual-box"

[packages]
native = ["fd", "git", "mise-bin", "mystery-arch-pkg"]
aur = ["zen-browser-bin", "some-unmapped-aur"]
remove = ["pinta", "openssh", "unknown-drop"]
"""

    def setUp(self):
        self.bc = load_bearconfig()
        self.state_cls = type("FixtureState", (BackendFixtureStateMixin, self.bc.State), {})
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self._env = unittest.mock.patch.dict(os.environ, {"OMARCHY_PATH": str(ROOT), "HOME": str(self.tmp)})
        self._env.start()
        self.cfg_path = write_file(self.tmp, "dual.toml", self.FIXTURE_CONFIG)
        self.config = self.bc.load_config(self.cfg_path)
        self.ctx = self.bc.Context(self.cfg_path)

    def tearDown(self):
        self._env.stop()
        self._tmp.cleanup()

    def test_pacman_plan_from_fixture_is_unchanged(self):
        state = self.state_cls(
            os_release={"ID": "arch"},
            helpers={"omarchy-pkg-present", "omarchy-pkg-add", "omarchy-pkg-aur-add", "omarchy-pkg-drop"},
            pacman_installed={"git", "pinta"},
        )
        actions, notes = self.bc.build_plan(self.config, state, self.ctx)
        self.assertEqual(
            [a.text for a in actions],
            [
                "+ fd (native)",
                "+ mise-bin (native)",
                "+ mystery-arch-pkg (native)",
                "+ zen-browser-bin (aur)",
                "+ some-unmapped-aur (aur)",
                "- pinta",
            ],
        )
        self.assertEqual(
            [a.argv for a in actions],
            [
                ["omarchy-pkg-add", "fd"],
                ["omarchy-pkg-add", "mise-bin"],
                ["omarchy-pkg-add", "mystery-arch-pkg"],
                ["omarchy-pkg-aur-add", "zen-browser-bin"],
                ["omarchy-pkg-aur-add", "some-unmapped-aur"],
                ["omarchy-pkg-drop", "pinta"],
            ],
        )
        self.assertTrue(all(a.needs_sudo for a in actions))
        self.assertEqual(notes, [])

        rendered = self.bc.render_plan(actions, notes, self.config, self.cfg_path)
        self.assertIn("Plan for dual-box", rendered)
        self.assertIn("  + fd (native)", rendered)
        self.assertIn("  + zen-browser-bin (aur)", rendered)
        self.assertIn("  - pinta", rendered)

    def test_apt_plan_from_fixture_maps_skips_and_reports_unmapped(self):
        state = self.state_cls(
            os_release={"ID": "debian", "VERSION_ID": "13"},
            helpers={"dpkg-query", "apt-get"},
            apt_installed={"git", "pinta"},
            is_root=False,
        )
        actions, notes = self.bc.build_plan(self.config, state, self.ctx)
        self.assertEqual(
            [a.text for a in actions],
            [
                "+ fd-find (apt, from fd)",
                "- pinta (apt)",
            ],
        )
        self.assertEqual(
            [a.argv for a in actions],
            [
                ["sudo", "apt-get", "install", "-y", "--no-install-recommends", "fd-find"],
                ["sudo", "apt-get", "remove", "-y", "pinta"],
            ],
        )
        self.assertTrue(all(a.needs_sudo for a in actions))
        self.assertTrue(all(a.env == {"DEBIAN_FRONTEND": "noninteractive"} for a in actions))
        note_texts = [text for _, text in notes]
        self.assertTrue(any("skipped on apt: mise-bin" in n for n in note_texts))
        self.assertTrue(any("unsupported here: mystery-arch-pkg" in n for n in note_texts))
        self.assertTrue(any("skipped on apt: zen-browser-bin" in n for n in note_texts))
        self.assertTrue(any("unsupported here: some-unmapped-aur (AUR" in n for n in note_texts))
        self.assertTrue(any("unsupported here: unknown-drop" in n for n in note_texts))
        # openssh maps to openssh-server, which is NOT installed, so remove is a no-op.
        self.assertFalse(any("openssh" in a.text for a in actions))

        rendered = self.bc.render_plan(actions, notes, self.config, self.cfg_path)
        self.assertIn("  + fd-find (apt, from fd)", rendered)
        self.assertIn("  - pinta (apt)", rendered)
        self.assertIn("  unsupported here: mystery-arch-pkg", rendered)

    def test_apt_plan_as_root_omits_sudo(self):
        state = self.state_cls(
            backend="apt",
            helpers={"dpkg-query", "apt-get"},
            apt_installed=set(),
            is_root=True,
        )
        cfg = write_file(self.tmp, "root.toml", 'version = 1\n\n[packages]\nnative = ["fd", "git"]\n')
        actions, notes = self.bc.build_plan(self.bc.load_config(cfg), state, self.bc.Context(cfg))
        self.assertEqual(
            [a.argv for a in actions],
            [
                ["apt-get", "install", "-y", "--no-install-recommends", "fd-find"],
                ["apt-get", "install", "-y", "--no-install-recommends", "git"],
            ],
        )
        self.assertEqual(notes, [])
        self.assertTrue(state.sudo_usable())

    def test_apt_missing_dpkg_query_and_apt_get_are_unsupported(self):
        cfg = write_file(self.tmp, "min.toml", 'version = 1\n\n[packages]\nnative = ["git"]\n')
        config = self.bc.load_config(cfg)

        state = self.state_cls(backend="apt", helpers=set())
        actions, notes = self.bc.build_plan(config, state, self.bc.Context(cfg))
        self.assertEqual(actions, [])
        self.assertEqual(notes, [("packages", "unsupported here: dpkg-query not found")])

        state = self.state_cls(backend="apt", helpers={"dpkg-query"}, apt_installed=set())
        actions, notes = self.bc.build_plan(config, state, self.bc.Context(cfg))
        self.assertEqual(actions, [])
        self.assertEqual(notes, [("packages", "unsupported here: apt-get not found")])

    def test_apt_missing_package_map_is_unsupported(self):
        cfg = write_file(self.tmp, "min.toml", 'version = 1\n\n[packages]\nnative = ["git"]\n')
        state = self.state_cls(backend="apt", helpers={"dpkg-query", "apt-get"}, package_map=None)
        actions, notes = self.bc.build_plan(self.bc.load_config(cfg), state, self.bc.Context(cfg))
        self.assertEqual(actions, [])
        self.assertEqual(notes, [("packages", "unsupported here: package map (profiles/package-map.toml) not found")])

    def test_server_profile_plans_cleanly_on_debian_13_fixture(self):
        path = self.bc.resolve_config_ref("profile:server")
        config = self.bc.load_config(path)
        state = self.state_cls(
            os_release={"ID": "debian", "VERSION_ID": "13"},
            helpers={"dpkg-query", "apt-get"},
            apt_installed={"git"},
            is_root=True,
            hyprland=False,
        )
        actions, notes = self.bc.build_plan(config, state, self.bc.Context(path))
        # 14 server+base packages, minus git (already installed) = 13 actions.
        self.assertEqual(len(actions), 13)
        self.assertTrue(all(a.section == "packages" for a in actions))
        self.assertIn("+ fd-find (apt, from fd)", [a.text for a in actions])
        self.assertIn("+ openssh-server (apt, from openssh)", [a.text for a in actions])
        self.assertFalse(any(a.fail_reason for a in actions))
        # Zero unmapped or skipped package notes on server profile.
        pkg_notes = [n for sec, n in notes if sec == "packages"]
        self.assertEqual(pkg_notes, [])
        # Services and fish helper are cleanly reported unsupported without systemctl/omarchy helpers.
        self.assertIn(("defaults", "unsupported here: omarchy-setup-beararchy-fish not found"), notes)
        self.assertIn(("services", "unsupported here: systemctl not found"), notes)


class AptDpkgQueryAndApplyTest(unittest.TestCase):
    def setUp(self):
        self.bc = load_bearconfig()
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self._env = unittest.mock.patch.dict(os.environ, {"OMARCHY_PATH": str(ROOT), "HOME": str(self.tmp)})
        self._env.start()

    def tearDown(self):
        self._env.stop()
        self._tmp.cleanup()

    def test_dpkg_query_distinguishes_installed_from_config_files_only(self):
        runner = RecordingRunner(
            responses={
                ("dpkg-query", "-W", "-f=${Status}\n", "git"): (0, "install ok installed\n"),
                ("dpkg-query", "-W", "-f=${Status}\n", "ufw"): (0, "deinstall ok config-files\n"),
                ("dpkg-query", "-W", "-f=${Status}\n", "tmux"): (1, ""),
            }
        )
        self.bc.RUNNER = runner
        state = self.bc.State(home=str(self.tmp), backend="apt")
        state.helper_available = lambda name: name == "dpkg-query"
        self.assertTrue(state.apt_package_present("git"))
        self.assertFalse(state.apt_package_present("ufw"))
        self.assertFalse(state.apt_package_present("tmux"))

    def test_apply_passes_noninteractive_env_and_continues_on_failure(self):
        cfg = write_file(self.tmp, "m.toml", 'version = 1\n\n[packages]\nnative = ["fd", "git"]\n')
        runner = RecordingRunner(
            responses={
                ("apt-get", "install", "-y", "--no-install-recommends", "fd-find"): (1, ""),
                ("apt-get", "install", "-y", "--no-install-recommends", "git"): (0, ""),
            }
        )
        state_cls = type("FixtureState", (BackendFixtureStateMixin, self.bc.State), {})
        state = state_cls(backend="apt", helpers={"dpkg-query", "apt-get"}, apt_installed=set(), is_root=True)
        real_state = self.bc.State
        self.bc.State = lambda: state
        self.bc.RUNNER = runner
        try:
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = self.bc.main(["apply", str(cfg), "--yes", "--backend", "apt"])
        finally:
            self.bc.State = real_state
        self.assertEqual(rc, 1)
        self.assertEqual(
            runner.calls,
            [
                ["apt-get", "install", "-y", "--no-install-recommends", "fd-find"],
                ["apt-get", "install", "-y", "--no-install-recommends", "git"],
            ],
        )
        self.assertTrue(all(env and env.get("DEBIAN_FRONTEND") == "noninteractive" for env in runner.envs))
        self.assertIn("FAILED: + fd-find (apt, from fd)", out.getvalue())
        self.assertIn("ok: + git (apt)", out.getvalue())

    def test_apt_capture_reverse_maps_known_packages(self):
        target = self.tmp / "captured.toml"
        state_cls = type("FixtureState", (BackendFixtureStateMixin, self.bc.State), {})
        state = state_cls(
            backend="apt",
            helpers={"apt-mark"},
            apt_manual={"fd-find", "openssh-server", "git", "curl"},
        )
        real_state = self.bc.State
        self.bc.State = lambda: state
        try:
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = self.bc.main(["capture", str(target), "--sections", "packages", "--backend", "apt"])
        finally:
            self.bc.State = real_state
        self.assertEqual(rc, 0)
        captured = self.bc.load_config(target)
        self.assertEqual(captured["packages"], {"native": ["curl", "fd", "git", "openssh"]})


if __name__ == "__main__":
    unittest.main()
