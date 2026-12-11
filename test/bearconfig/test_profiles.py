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


class ProfilesTestCase(unittest.TestCase):
    """A scratch HOME and a scratch $OMARCHY_PATH, so resolution is hermetic."""

    def setUp(self):
        super().setUp()
        self.bc = load_bearconfig()
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.shipped = self.tmp / "shipped" / "profiles"
        self.user = self.home / ".config" / "beararchy" / "profiles"
        self._env = unittest.mock.patch.dict(os.environ, {"HOME": str(self.home), "OMARCHY_PATH": str(self.tmp / "shipped")})
        self._env.start()

    def tearDown(self):
        self._env.stop()
        self._tmp.cleanup()
        super().tearDown()

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = self.bc.main(list(argv))
        return rc, out.getvalue(), err.getvalue()

    def user_profile(self, name, text):
        return write_toml(self.user, f"{name}.toml", text)

    def shipped_profile(self, name, text):
        return write_toml(self.shipped, f"{name}.toml", text)


class ProfileResolutionTest(ProfilesTestCase):
    def test_user_dir_wins_over_shipped(self):
        self.shipped_profile("base", 'version = 1\nname = "shipped-base"\n[packages]\nnative = ["fd"]\n')
        self.user_profile("base", 'version = 1\nname = "my-base"\n[packages]\nnative = ["jq"]\n')
        rc, out, err = self.run_main("check", "profile:base")
        self.assertEqual(rc, 0)
        self.assertIn("my-base", out)
        self.assertNotIn("shipped-base", out)

    def test_shipped_profile_resolves_when_user_has_none(self):
        self.shipped_profile("base", 'version = 1\nname = "shipped-base"\n')
        rc, out, err = self.run_main("check", "profile:base")
        self.assertEqual(rc, 0)
        self.assertIn("shipped-base", out)

    def test_unknown_name_errors_and_lists_available(self):
        self.shipped_profile("base", 'version = 1\nname = "base"\n')
        self.user_profile("mine", 'version = 1\nname = "mine"\n')
        rc, out, err = self.run_main("check", "profile:nope")
        self.assertEqual(rc, 2)
        self.assertIn("no profile named 'nope'", err)
        self.assertIn("base", err)
        self.assertIn("mine", err)

    def test_bad_profile_name_is_rejected(self):
        rc, out, err = self.run_main("check", "profile:../oops")
        self.assertEqual(rc, 2)
        self.assertIn("invalid profile name", err)

    def test_profile_include_resolves(self):
        self.shipped_profile("base", 'version = 1\nname = "base"\n[packages]\nnative = ["fd"]\n')
        path = write_toml(
            self.tmp, "machine.toml",
            'version = 1\nname = "machine"\ninclude = ["profile:base"]\n\n[packages]\nnative = ["jq"]\n',
        )
        rc, out, err = self.run_main("check", str(path))
        self.assertEqual(rc, 0)
        self.assertIn("packages: 2 native", out)
        self.assertIn("machine (version 1)", out)

    def test_user_profile_wins_inside_includes_too(self):
        self.shipped_profile("base", 'version = 1\nname = "shipped-base"\n[packages]\nnative = ["fd", "ripgrep"]\n')
        self.user_profile("base", 'version = 1\nname = "my-base"\n[packages]\nnative = ["jq"]\n')
        path = write_toml(self.tmp, "machine.toml", 'version = 1\ninclude = ["profile:base"]\n')
        rc, out, err = self.run_main("check", str(path))
        self.assertEqual(rc, 0)
        self.assertIn("packages: 1 native", out)

    def test_missing_profile_include_lists_names(self):
        path = write_toml(self.tmp, "machine.toml", 'version = 1\ninclude = ["profile:nope"]\n')
        rc, out, err = self.run_main("check", str(path))
        self.assertEqual(rc, 2)
        self.assertIn("no profile named 'nope'", err)

    def test_profile_include_cycle_is_rejected(self):
        self.user_profile("a", 'include = ["profile:b"]\n')
        self.shipped_profile("b", 'include = ["profile:a"]\n')
        rc, out, err = self.run_main("check", "profile:a")
        self.assertEqual(rc, 2)
        self.assertIn("include cycle", err)

    def test_plain_paths_still_work(self):
        path = write_toml(self.tmp, "plain.toml", 'version = 1\nname = "plain"\n')
        rc, out, err = self.run_main("check", str(path))
        self.assertEqual(rc, 0)
        self.assertIn("plain (version 1)", out)


class ProfilesCommandTest(ProfilesTestCase):
    def test_lists_shipped_and_user_profiles(self):
        self.shipped_profile("base", 'description = "Shipped base"\n')
        self.shipped_profile("broken", "version =\n")
        self.user_profile("mine", 'description = "My machine"\n')
        self.user_profile("plain", "version = 1\n")
        rc, out, err = self.run_main("profiles")
        self.assertEqual(rc, 0)
        self.assertIn("Shipped profiles", out)
        self.assertIn("base", out)
        self.assertIn("Shipped base", out)
        self.assertNotIn("broken", out)
        self.assertIn("User profiles", out)
        self.assertIn("mine", out)
        self.assertIn("My machine", out)
        self.assertIn("plain", out)
        self.assertIn("(no description)", out)

    def test_profiles_with_no_directories(self):
        rc, out, err = self.run_main("profiles")
        self.assertEqual(rc, 0)
        self.assertIn("Shipped profiles", out)
        self.assertIn("(none)", out)
        self.assertIn("User profiles", out)
        self.assertIn("(none)", out)


class ShippedProfilesTest(unittest.TestCase):
    """The profiles shipped in this repository, checked for real."""

    def setUp(self):
        super().setUp()
        self.bc = load_bearconfig()
        self._tmp = tempfile.TemporaryDirectory()
        self._env = unittest.mock.patch.dict(os.environ, {"OMARCHY_PATH": str(ROOT), "HOME": self._tmp.name})
        self._env.start()

    def tearDown(self):
        self._env.stop()
        self._tmp.cleanup()
        super().tearDown()

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = self.bc.main(list(argv))
        return rc, out.getvalue(), err.getvalue()

    def shipped(self):
        return sorted(path for path in (ROOT / "profiles").glob("*.toml") if path.name not in self.bc.NON_PROFILE_FILES)

    def test_shipped_profiles_exist(self):
        self.assertEqual([path.stem for path in self.shipped()], ["base", "dev", "example", "local-ai", "minimal", "server"])

    def test_every_shipped_profile_checks_ok_and_has_a_description(self):
        self.assertTrue(self.shipped())
        for path in self.shipped():
            data = self.bc.read_toml(path)
            self.assertTrue(data.get("description"), f"{path.name} needs a description")
            rc, out, err = self.run_main("check", f"profile:{path.stem}")
            self.assertEqual(rc, 0, f"check failed for {path.stem}: {err}")
            self.assertIn("ok", out)

    def test_profiles_lists_every_shipped_profile(self):
        rc, out, err = self.run_main("profiles")
        self.assertEqual(rc, 0)
        for path in self.shipped():
            self.assertIn(path.stem, out)


if __name__ == "__main__":
    unittest.main()
