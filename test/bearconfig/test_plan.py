import importlib.machinery
import importlib.util
import tempfile
import unittest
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


ALL_HELPERS = {
    "omarchy-pkg-present",
    "omarchy-pkg-add",
    "omarchy-pkg-aur-add",
    "omarchy-pkg-drop",
    "omarchy-default-browser",
    "omarchy-default-editor",
    "omarchy-default-terminal",
    "omarchy-setup-beararchy-fish",
    "omarchy-theme-set",
    "omarchy-theme-current",
    "omarchy-language",
    "timedatectl",
}


class FakeStateMixin:
    """A State whose every answer is a constructor argument."""

    def __init__(self, **state):
        super().__init__(home="/home/tester")
        self.packages = set(state.get("packages", []))
        self.browser = state.get("browser", "zen")
        self.editor = state.get("editor", "zed")
        self.terminal = state.get("terminal", "foot")
        self.shell = state.get("shell", "fish")
        self.theme = state.get("theme", "gruvbox")
        self.tz = state.get("timezone", "Europe/Bratislava")
        self.loc = state.get("locale", "en_US.UTF-8")
        self.registry = state.get("registry", {"en_US.UTF-8": ("en", "omarchy-language"), "en_DK.UTF-8": ("en-DK", "omarchy-region-formats")})
        self.helpers = set(state.get("helpers", ALL_HELPERS))

    def helper_available(self, name):
        return name in self.helpers

    def cmd_present(self, name):
        return True

    def package_present(self, pkg):
        if "omarchy-pkg-present" not in self.helpers:
            return None
        return pkg in self.packages

    def default_browser(self):
        return self.browser if "omarchy-default-browser" in self.helpers else None

    def default_editor(self):
        return self.editor if "omarchy-default-editor" in self.helpers else None

    def default_terminal(self):
        return self.terminal if "omarchy-default-terminal" in self.helpers else None

    def login_shell(self):
        return self.shell

    def current_theme(self):
        return self.theme if "omarchy-theme-current" in self.helpers else None

    def timezone(self):
        return self.tz if "timedatectl" in self.helpers else None

    def locale(self):
        return self.loc if "omarchy-language" in self.helpers else None

    def locale_registry(self):
        return self.registry


class PlanTestCase(unittest.TestCase):
    def setUp(self):
        self.bc = load_bearconfig()
        self.state_cls = type("FakeState", (FakeStateMixin, self.bc.State), {})
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def plan(self, text, state=None, only=None, name="machine.toml"):
        config = self.bc.load_config(write_toml(self.tmp, name, text))
        ctx = self.bc.Context(self.tmp / name)
        return self.bc.build_plan(config, state or self.state_cls(), ctx, only=only)

    def texts(self, actions):
        return [action.text for action in actions]

    def argvs(self, actions):
        return [action.argv for action in actions]


class PackagesPlanTest(PlanTestCase):
    def test_missing_packages_are_added(self):
        actions, notes = self.plan(
            'version = 1\n\n[packages]\nnative = ["fd", "ripgrep"]\naur = ["zen-browser-bin"]\n'
        )
        self.assertEqual(self.texts(actions), ["+ fd (native)", "+ ripgrep (native)", "+ zen-browser-bin (aur)"])
        self.assertEqual(self.argvs(actions), [["omarchy-pkg-add", "fd"], ["omarchy-pkg-add", "ripgrep"], ["omarchy-pkg-aur-add", "zen-browser-bin"]])
        self.assertTrue(all(action.needs_sudo for action in actions))
        self.assertEqual(notes, [])

    def test_installed_packages_need_nothing(self):
        actions, notes = self.plan(
            'version = 1\n\n[packages]\nnative = ["fd"]\n',
            self.state_cls(packages=["fd"]),
        )
        self.assertEqual((actions, notes), ([], []))

    def test_remove_only_touches_named_packages(self):
        # pinta is installed and named; folio is installed but not named and
        # must not be removed even though it is absent from the file.
        state = self.state_cls(packages=["pinta", "folio", "fd"])
        actions, notes = self.plan('version = 1\n\n[packages]\nnative = ["fd"]\nremove = ["pinta"]\n', state)
        self.assertEqual(self.texts(actions), ["- pinta"])
        self.assertEqual(self.argvs(actions), [["omarchy-pkg-drop", "pinta"]])
        self.assertNotIn("folio", " ".join(self.texts(actions)))

    def test_remove_of_absent_package_is_nothing(self):
        actions, notes = self.plan('version = 1\n\n[packages]\nremove = ["pinta"]\n')
        self.assertEqual((actions, notes), ([], []))

    def test_missing_helper_is_unsupported(self):
        actions, notes = self.plan(
            'version = 1\n\n[packages]\nnative = ["fd"]\n',
            self.state_cls(helpers=set()),
        )
        self.assertEqual(actions, [])
        self.assertEqual(notes, [("packages", "unsupported here: omarchy-pkg-present not found")])


class DefaultsPlanTest(PlanTestCase):
    def test_changed_defaults_get_actions(self):
        state = self.state_cls(browser="firefox", editor="vim", terminal="kitty", shell="bash")
        actions, notes = self.plan(
            'version = 1\n\n[defaults]\nbrowser = "zen"\neditor = "zed"\nterminal = "foot"\nshell = "fish"\n',
            state,
        )
        self.assertEqual(
            self.texts(actions),
            ["browser: zen (currently firefox)", "editor: zed (currently vim)", "terminal: foot (currently kitty)", "shell: fish (currently bash)"],
        )
        self.assertEqual(self.argvs(actions), [
            ["omarchy-default-browser", "zen"],
            ["omarchy-default-editor", "zed"],
            ["omarchy-default-terminal", "foot"],
            ["omarchy-setup-beararchy-fish"],
        ])
        self.assertFalse(any(action.needs_sudo for action in actions))

    def test_matching_defaults_need_nothing(self):
        actions, notes = self.plan(
            'version = 1\n\n[defaults]\nbrowser = "zen"\neditor = "zed"\nterminal = "foot"\nshell = "fish"\n'
        )
        self.assertEqual((actions, notes), ([], []))

    def test_unset_default_is_a_change(self):
        actions, _ = self.plan('version = 1\n\n[defaults]\nbrowser = "zen"\n', self.state_cls(browser=""))
        self.assertEqual(self.texts(actions), ["browser: zen (currently unset)"])

    def test_non_fish_shell_is_unsupported(self):
        actions, notes = self.plan('version = 1\n\n[defaults]\nshell = "bash"\n', self.state_cls(shell="bash"))
        self.assertEqual(actions, [])
        self.assertIn(("defaults", "unsupported here: shell bash (only fish has a setup helper, omarchy-setup-beararchy-fish)"), notes)

    def test_missing_helper_is_unsupported(self):
        _, notes = self.plan(
            'version = 1\n\n[defaults]\nbrowser = "zen"\nshell = "fish"\n',
            self.state_cls(helpers={"omarchy-default-browser"}),
        )
        self.assertIn(("defaults", "unsupported here: omarchy-setup-beararchy-fish not found"), notes)


class ThemePlanTest(PlanTestCase):
    def test_theme_change_uses_theme_set(self):
        actions, notes = self.plan('version = 1\n\n[theme]\nname = "gruvbox"\n', self.state_cls(theme="catppuccin"))
        self.assertEqual(self.texts(actions), ["theme: gruvbox (currently catppuccin)"])
        self.assertEqual(self.argvs(actions), [["omarchy-theme-set", "gruvbox"]])
        self.assertEqual(notes, [])

    def test_theme_comparison_ignores_display_form(self):
        # omarchy-theme-current prints display names ("Tokyo Night"); the
        # config uses the folder form ("tokyo-night"). Same theme, no action.
        actions, notes = self.plan('version = 1\n\n[theme]\nname = "tokyo-night"\n', self.state_cls(theme="Tokyo Night"))
        self.assertEqual((actions, notes), ([], []))

    def test_missing_helpers_are_unsupported(self):
        actions, notes = self.plan('version = 1\n\n[theme]\nname = "gruvbox"\n', self.state_cls(helpers={"omarchy-theme-current"}))
        self.assertEqual(actions, [])
        self.assertEqual(notes, [("theme", "unsupported here: omarchy-theme-set not found")])
        actions, notes = self.plan('version = 1\n\n[theme]\nname = "gruvbox"\n', self.state_cls(helpers={"omarchy-theme-set"}))
        self.assertEqual(actions, [])
        self.assertEqual(notes, [("theme", "unsupported here: omarchy-theme-current not found")])


class SystemPlanTest(PlanTestCase):
    def test_timezone_change_needs_sudo(self):
        actions, notes = self.plan('version = 1\n\n[system]\ntimezone = "Europe/Bratislava"\n', self.state_cls(timezone="UTC"))
        self.assertEqual(self.texts(actions), ["timezone: Europe/Bratislava (currently UTC)"])
        self.assertEqual(self.argvs(actions), [["sudo", "timedatectl", "set-timezone", "Europe/Bratislava"]])
        self.assertTrue(actions[0].needs_sudo)
        self.assertEqual(notes, [])

    def test_matching_timezone_needs_nothing(self):
        actions, notes = self.plan('version = 1\n\n[system]\ntimezone = "Europe/Bratislava"\n')
        self.assertEqual((actions, notes), ([], []))

    def test_locale_maps_to_the_language_helper(self):
        actions, notes = self.plan(
            'version = 1\n\n[system]\nlocale = "da_DK.UTF-8"\n',
            self.state_cls(locale="en_US.UTF-8", registry={"da_DK.UTF-8": ("da", "omarchy-language")}),
        )
        self.assertEqual(self.argvs(actions), [["omarchy-language", "da"]])
        self.assertTrue(actions[0].needs_sudo)

    def test_region_only_locale_maps_to_region_formats(self):
        actions, notes = self.plan(
            'version = 1\n\n[system]\nlocale = "en_DK.UTF-8"\n',
            self.state_cls(locale="en_US.UTF-8"),
        )
        self.assertEqual(self.argvs(actions), [["omarchy-region-formats", "en-DK"]])

    def test_unknown_locale_is_unsupported(self):
        actions, notes = self.plan('version = 1\n\n[system]\nlocale = "xx_XX.UTF-8"\n')
        self.assertEqual(actions, [])
        self.assertIn(("system", "unsupported here: locale xx_XX.UTF-8 is not in the locale registry"), notes)

    def test_missing_registry_is_unsupported(self):
        actions, notes = self.plan('version = 1\n\n[system]\nlocale = "en_US.UTF-8"\n', self.state_cls(registry=None))
        self.assertEqual(actions, [])
        self.assertIn(("system", "unsupported here: locale registry ($OMARCHY_PATH/default/i18n) not found"), notes)

    def test_keyboard_is_always_unsupported(self):
        actions, notes = self.plan('version = 1\n\n[system]\nkeyboard = "us"\n')
        self.assertEqual(actions, [])
        self.assertEqual(notes, [("system", "unsupported here: keyboard (no non-interactive omarchy helper)")])


class BuildPlanTest(PlanTestCase):
    FULL = (
        'version = 1\nname = "full"\n\n[packages]\nnative = ["fd"]\nremove = ["pinta"]\n'
        '\n[defaults]\nbrowser = "zen"\n\n[theme]\nname = "gruvbox"\n'
        '\n[system]\ntimezone = "Europe/Bratislava"\nkeyboard = "us"\n'
    )

    def test_sections_run_in_canonical_order(self):
        actions, notes = self.plan(self.FULL, self.state_cls(browser="firefox", theme="nord", timezone="UTC", packages=[]))
        self.assertEqual([a.section for a in actions], ["packages", "defaults", "theme", "system"])
        self.assertEqual([section for section, _ in notes], ["system"])

    def test_only_limits_the_plan(self):
        actions, notes = self.plan(self.FULL, self.state_cls(browser="firefox", theme="nord", timezone="UTC", packages=[]), only={"theme"})
        self.assertEqual([a.section for a in actions], ["theme"])

    def test_second_plan_is_empty_when_state_matches(self):
        state = self.state_cls(browser="firefox", theme="nord", timezone="UTC", packages=[])
        actions, notes = self.plan(self.FULL, state)
        self.assertTrue(actions)
        # Simulate the first apply having happened.
        state.packages.update(["fd"])
        state.packages.discard("pinta")
        state.browser = "zen"
        state.theme = "gruvbox"
        state.tz = "Europe/Bratislava"
        actions, notes = self.plan(self.FULL, state)
        self.assertEqual((actions, notes), ([], [("system", "unsupported here: keyboard (no non-interactive omarchy helper)")]))
        # And with keyboard gone from the file, a pure nothing-to-do.
        actions, notes = self.plan('version = 1\nname = "full"\n\n[packages]\nnative = ["fd"]\n\n[defaults]\nbrowser = "zen"\n\n[theme]\nname = "gruvbox"\n\n[system]\ntimezone = "Europe/Bratislava"\n', state)
        self.assertEqual((actions, notes), ([], []))


class RenderPlanTest(PlanTestCase):
    def test_render_groups_by_section(self):
        config = self.bc.load_config(write_toml(self.tmp, "m.toml", 'version = 1\nname = "lab"\n\n[packages]\nnative = ["fd"]\n'))
        ctx = self.bc.Context(self.tmp / "m.toml")
        actions, notes = self.bc.build_plan(config, self.state_cls(packages=[]), ctx)
        text = self.bc.render_plan(actions, notes, config, self.tmp / "m.toml")
        self.assertIn("Plan for lab (from", text)
        self.assertIn("packages:", text)
        self.assertIn("  + fd (native)", text)

    def test_render_empty_plan_is_empty(self):
        config = self.bc.load_config(write_toml(self.tmp, "m.toml", 'version = 1\nname = "lab"\n'))
        self.assertEqual(self.bc.render_plan([], [], config, self.tmp / "m.toml"), "")


if __name__ == "__main__":
    unittest.main()
