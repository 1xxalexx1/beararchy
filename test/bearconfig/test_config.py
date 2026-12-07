import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import importlib.machinery
import importlib.util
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


class ConfigTestCase(unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.bc = load_bearconfig()
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()
        super().tearDown()

    def file(self, text, name="machine.toml"):
        return write_toml(self.tmp, name, text)

    def load(self, text, name="machine.toml"):
        return self.bc.load_config(self.file(text, name))


class ConfigSchemaTestCase(ConfigTestCase):
    def test_full_document_loads(self):
        config = self.load(
            """
version = 1
name = "my-machine"

[packages]
native = ["fd", "ripgrep"]
aur = ["zen-browser-bin"]
remove = ["pinta"]

[defaults]
browser = "zen"
editor = "zed"
terminal = "foot"
shell = "fish"

[theme]
name = "gruvbox"

[system]
timezone = "Europe/Bratislava"
locale = "en_US.UTF-8"
keyboard = "us"

[services]
enable = ["docker.service"]
disable = ["cups.service"]
user_enable = ["foo.service"]

[tools]
install = ["claude", "vibe"]

[git]
name = "Your Name"
email = "you@example.com"

[dotfiles]
"~/.config/nvim" = { source = "nvim", mode = "copy" }
"~/.config/fish/conf.d/mine.fish" = { source = "mine.fish" }

[hooks]
post = ["echo done"]
"""
        )
        self.assertEqual(config["packages"]["native"], ["fd", "ripgrep"])
        self.assertEqual(config["defaults"]["shell"], "fish")
        self.assertEqual(config["dotfiles"]["~/.config/nvim"]["mode"], "copy")
        self.assertEqual(config["dotfiles"]["~/.config/fish/conf.d/mine.fish"]["mode"], "copy")
        self.assertEqual(config["hooks"]["post"], ["echo done"])

    def test_every_section_is_optional(self):
        self.assertEqual(self.load("version = 1\n"), {"version": 1})

    def test_unknown_top_level_key_is_an_error(self):
        with self.assertRaises(self.bc.ConfigError) as ctx:
            self.load('version = 1\n\n[pakages]\nnative = ["fd"]\n')
        self.assertIn("unknown top-level key: 'pakages'", str(ctx.exception))

    def test_unknown_section_key_is_an_error(self):
        with self.assertRaises(self.bc.ConfigError) as ctx:
            self.load('version = 1\n\n[packages]\nnatie = ["fd"]\n')
        self.assertIn("unknown key in [packages]: 'natie'", str(ctx.exception))

    def test_wrong_type_is_an_error(self):
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\n\n[packages]\nnative = "fd"\n')
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\n\n[theme]\nname = 4\n')
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\n\n[defaults]\nbrowser = ["zen"]\n')
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\n\n[git]\nname = ""\n')

    def test_missing_or_bad_version_is_an_error(self):
        with self.assertRaises(self.bc.ConfigError):
            self.load('[theme]\nname = "gruvbox"\n')
        with self.assertRaises(self.bc.ConfigError):
            self.load("version = 2\n")
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = "1"\n')

    def test_description_is_optional_and_validated(self):
        config = self.load('version = 1\ndescription = "Lab machine"\n')
        self.assertEqual(config["description"], "Lab machine")
        self.assertNotIn("description", self.load("version = 1\n"))
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\ndescription = ""\n')
        with self.assertRaises(self.bc.ConfigError):
            self.load("version = 1\ndescription = 7\n")

    def test_bad_file_is_an_error(self):
        with self.assertRaises(self.bc.ConfigError):
            self.load("version =\n")
        with self.assertRaises(self.bc.ConfigError):
            self.bc.load_config(self.tmp / "does-not-exist.toml")

    def test_package_lists_must_not_conflict(self):
        with self.assertRaises(self.bc.ConfigError) as ctx:
            self.load('version = 1\n\n[packages]\nnative = ["fd"]\nremove = ["fd"]\n')
        self.assertIn("native and remove both name: fd", str(ctx.exception))
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\n\n[packages]\naur = ["foo"]\nremove = ["foo"]\n')

    def test_service_lists_must_not_conflict(self):
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\n\n[services]\nenable = ["a.service"]\ndisable = ["a.service"]\n')

    def test_unknown_tool_is_an_error(self):
        with self.assertRaises(self.bc.ConfigError) as ctx:
            self.load('version = 1\n\n[tools]\ninstall = ["claude", "not-a-tool"]\n')
        self.assertIn("unknown tool: 'not-a-tool'", str(ctx.exception))

    def test_dotfile_rules(self):
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\n\n[dotfiles]\n"~/.x" = { source = "../escape" }\n')
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\n\n[dotfiles]\n"~/.x" = { source = "a/../b" }\n')
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\n\n[dotfiles]\nrelative = { source = "x" }\n')
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\n\n[dotfiles]\n"~/.x" = { src = "x" }\n')
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\n\n[dotfiles]\n"~/.x" = { source = "x", mode = "move" }\n')
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\n\n[dotfiles]\n"~/.x" = { mode = "copy" }\n')
        config = self.load('version = 1\n\n[dotfiles]\n"~/.x" = { source = "/abs/path", mode = "link" }\n')
        self.assertEqual(config["dotfiles"]["~/.x"], {"source": "/abs/path", "mode": "link"})


class IncludeTestCase(ConfigTestCase):
    def test_missing_include_is_an_error(self):
        with self.assertRaises(self.bc.ConfigError) as ctx:
            self.load('version = 1\ninclude = ["profiles/web.toml"]\n')
        self.assertIn("missing include: profiles/web.toml", str(ctx.exception))

    def test_include_cycle_is_rejected(self):
        self.file('include = ["b.toml"]\n', name="a.toml")
        self.file('include = ["a.toml"]\n', name="b.toml")
        with self.assertRaises(self.bc.ConfigError) as ctx:
            self.bc.load_config(self.tmp / "a.toml")
        self.assertIn("include cycle", str(ctx.exception))

    def test_self_include_is_rejected(self):
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\ninclude = ["machine.toml"]\n')

    def test_root_overrides_include(self):
        self.file('[theme]\nname = "catppuccin"\n', name="profiles/base.toml")
        config = self.load('version = 1\ninclude = ["profiles/base.toml"]\n\n[theme]\nname = "gruvbox"\n')
        self.assertEqual(config["theme"]["name"], "gruvbox")

    def test_lists_are_unioned_and_deduplicated(self):
        self.file('[packages]\nnative = ["fd"]\n', name="profiles/base.toml")
        self.file('[packages]\nnative = ["fd", "ripgrep"]\n', name="profiles/extra.toml")
        config = self.load(
            'version = 1\ninclude = ["profiles/base.toml", "profiles/extra.toml"]\n'
            '\n[packages]\nnative = ["jq"]\n'
        )
        self.assertEqual(config["packages"]["native"], ["fd", "ripgrep", "jq"])

    def test_tables_merge_and_later_includes_override_earlier(self):
        self.file('[defaults]\nbrowser = "firefox"\neditor = "vim"\n', name="profiles/base.toml")
        self.file('[defaults]\nbrowser = "zen"\n', name="profiles/web.toml")
        config = self.load('version = 1\ninclude = ["profiles/base.toml", "profiles/web.toml"]\n')
        self.assertEqual(config["defaults"], {"browser": "zen", "editor": "vim"})

    def test_include_fragments_do_not_need_a_version(self):
        self.file('[theme]\nname = "nord"\n', name="profiles/theme.toml")
        config = self.load('version = 1\ninclude = ["profiles/theme.toml"]\n')
        self.assertEqual(config["theme"]["name"], "nord")

    def test_fragment_name_and_version_do_not_leak(self):
        self.file('version = 1\nname = "fragment"\n\n[theme]\nname = "nord"\n', name="profiles/theme.toml")
        config = self.load('version = 1\nname = "machine"\ninclude = ["profiles/theme.toml"]\n')
        self.assertEqual(config.get("name"), "machine")
        config = self.load('version = 1\ninclude = ["profiles/theme.toml"]\n')
        self.assertNotIn("name", config)

    def test_fragment_description_does_not_leak(self):
        self.file('description = "the fragment"\n[theme]\nname = "nord"\n', name="profiles/theme.toml")
        config = self.load('version = 1\ndescription = "the machine"\ninclude = ["profiles/theme.toml"]\n')
        self.assertEqual(config.get("description"), "the machine")
        config = self.load('version = 1\ninclude = ["profiles/theme.toml"]\n')
        self.assertNotIn("description", config)

    def test_conflicting_types_across_files_are_an_error(self):
        self.file('[theme]\nname = "nord"\n', name="profiles/theme.toml")
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\ninclude = ["profiles/theme.toml"]\n\n[theme]\nname = ["gruvbox"]\n')

    def test_same_dotfile_destination_twice_is_an_error(self):
        self.file('[dotfiles]\n"~/.x" = { source = "a" }\n', name="profiles/base.toml")
        with self.assertRaises(self.bc.ConfigError):
            self.load('version = 1\ninclude = ["profiles/base.toml"]\n\n[dotfiles]\n"~/.x" = { source = "b" }\n')


class CheckCommandTestCase(ConfigTestCase):
    def check(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = self.bc.main(list(argv))
        return rc, out.getvalue(), err.getvalue()

    def test_check_prints_summary_and_exits_zero(self):
        path = self.file('version = 1\nname = "lab"\n\n[packages]\nnative = ["fd"]\nremove = ["pinta"]\n')
        rc, out, err = self.check("check", str(path))
        self.assertEqual(rc, 0)
        self.assertIn("lab (version 1)", out)
        self.assertIn("packages: 1 native, 0 aur, 1 remove", out)
        self.assertIn("ok", out)

    def test_check_exits_two_on_bad_file(self):
        path = self.file("version = 9\n")
        rc, out, err = self.check("check", str(path))
        self.assertEqual(rc, 2)
        self.assertIn("error:", err)


if __name__ == "__main__":
    unittest.main()
