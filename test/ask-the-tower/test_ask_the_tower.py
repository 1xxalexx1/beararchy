import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
BIN_SCRIPT = ROOT / "bin" / "omarchy-ask-the-tower"
BEARCONFIG = ROOT / "bin" / "bearconfig"


def write_exec(directory, name, content):
    path = Path(directory) / name
    path.write_text(content, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


class AskTheTowerTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="test-ask-the-tower-")
        self.tmp = Path(self._tmp.name)
        self.home = self.tmp / "home"
        self.config_home = self.tmp / "config"
        self.state_home = self.tmp / "state"
        self.stub_bin = self.tmp / "bin"
        self.records = self.tmp / "records"
        for directory in (self.home, self.config_home, self.state_home, self.stub_bin, self.records):
            directory.mkdir(parents=True, exist_ok=True)

        # Put python3 and coreutils on the isolated PATH so no real vendor
        # harness (claude/agy/vibe/codex) from the host leaks into tests.
        self.python_bin = Path(sys.executable).resolve()
        os.symlink(self.python_bin, self.stub_bin / "python3")
        for tool in ("bash", "dirname", "cd"):
            real = self._find_system_bin(tool)
            if real and not (self.stub_bin / tool).exists():
                os.symlink(real, self.stub_bin / tool)

        # Symlink the real bin/bearconfig so tests exercise real validation,
        # capture, profiles, dry-run planning, and apply.
        # The wrapper forces the pacman backend for apply/capture so the tests
        # (which stub pacman helpers) do not depend on the host's /etc/os-release.
        wrapper = self.stub_bin / "bearconfig"
        wrapper.write_text(
            "#!%s\n"
            "import os, sys\n"
            "args = sys.argv[1:]\n"
            "if args and args[0] in ('apply', 'capture') and '--backend' not in args:\n"
            "    args += ['--backend', 'pacman']\n"
            "os.execv(sys.executable, [sys.executable, %r, *args])\n" % (self.python_bin, str(BEARCONFIG))
        )
        wrapper.chmod(0o755)
        os.symlink(BIN_SCRIPT, self.stub_bin / "omarchy-ask-the-tower")

        # Default fake system helpers driven by bearconfig.
        self.install_system_stubs()

    def tearDown(self):
        self._tmp.cleanup()

    @staticmethod
    def _find_system_bin(name):
        for directory in ("/usr/bin", "/bin"):
            candidate = Path(directory) / name
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return candidate
        return None

    def install_system_stubs(self, installed_pkgs=(), git_name="Bear User", git_email="bear@example.com"):
        installed_set = " ".join(installed_pkgs)
        write_exec(
            self.stub_bin,
            "omarchy-pkg-present",
            f"#!/bin/bash\nfor p in {installed_set}; do [[ $1 == \"$p\" ]] && exit 0; done\nexit 1\n",
        )
        write_exec(
            self.stub_bin,
            "omarchy-pkg-add",
            f"#!/bin/bash\nprintf '%s\\n' \"$*\" >> \"{self.records}/pkg-add.log\"\nexit 0\n",
        )
        write_exec(
            self.stub_bin,
            "omarchy-pkg-aur-add",
            f"#!/bin/bash\nprintf '%s\\n' \"$*\" >> \"{self.records}/pkg-aur-add.log\"\nexit 0\n",
        )
        write_exec(
            self.stub_bin,
            "omarchy-pkg-drop",
            f"#!/bin/bash\nprintf '%s\\n' \"$*\" >> \"{self.records}/pkg-drop.log\"\nexit 0\n",
        )
        write_exec(
            self.stub_bin,
            "sudo",
            "#!/bin/bash\nif [[ $1 == -n && $2 == true ]]; then exit 0; fi\nexit 0\n",
        )
        write_exec(
            self.stub_bin,
            "pacman",
            "#!/bin/bash\nif [[ $1 == -Qqen ]]; then printf 'git\\nripgrep\\n'; exit 0; fi\n"
            "if [[ $1 == -Qqem ]]; then exit 0; fi\nexit 1\n",
        )
        write_exec(
            self.stub_bin,
            "git",
            f"#!/bin/bash\nif [[ $1 == config && $2 == --global && $3 == user.name ]]; then printf '%s\\n' {json.dumps(git_name)}; exit 0; fi\n"
            f"if [[ $1 == config && $2 == --global && $3 == user.email ]]; then printf '%s\\n' {json.dumps(git_email)}; exit 0; fi\n"
            "exit 0\n",
        )

    def install_stub_gum(self, confirm_rc=0):
        write_exec(
            self.stub_bin,
            "gum",
            f"#!/bin/bash\nprintf '%s\\n' \"$*\" >> \"{self.records}/gum.log\"\n"
            f"if [[ $1 == confirm ]]; then exit {confirm_rc}; fi\nexit 0\n",
        )

    def install_stub_harness(self, name, reply="", rc=0, stderr=""):
        record_file = self.records / f"harness-{name}.json"
        script = (
            f"#!{self.python_bin}\n"
            "import json, sys\n"
            f"with open({str(record_file)!r}, 'w', encoding='utf-8') as fh:\n"
            "    json.dump({'argv': sys.argv[1:]}, fh)\n"
            f"if {stderr!r}:\n"
            f"    sys.stderr.write({stderr!r})\n"
            f"if {reply!r}:\n"
            f"    sys.stdout.write({reply!r})\n"
            f"sys.exit({rc})\n"
        )
        write_exec(self.stub_bin, name, script)
        return record_file

    def make_env(self, extra=None):
        env = {
            "PATH": str(self.stub_bin),
            "HOME": str(self.home),
            "XDG_CONFIG_HOME": str(self.config_home),
            "XDG_STATE_HOME": str(self.state_home),
            "OMARCHY_PATH": str(ROOT),
            "LANG": "C.UTF-8",
        }
        if extra:
            env.update(extra)
        return env

    def run_tower(self, *args, env_extra=None, input_text=None):
        return subprocess.run(
            [str(BIN_SCRIPT), *args],
            env=self.make_env(env_extra),
            input=input_text,
            capture_output=True,
            text=True,
        )

    @property
    def log_file(self):
        return self.state_home / "omarchy" / "ask-the-tower.log"

    def test_good_plan_applied_after_yes(self):
        canned = 'version = 1\n\n[packages]\nnative = ["blender"]\n'
        record = self.install_stub_harness("claude", reply=canned)
        self.install_stub_gum(confirm_rc=0)

        proc = self.run_tower("install blender")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("+ blender (native)", proc.stdout)
        self.assertIn("Applied.", proc.stdout)

        # Verify gum confirm was invoked with --default=false.
        gum_log = (self.records / "gum.log").read_text(encoding="utf-8")
        self.assertIn("confirm --default=false Apply this plan?", gum_log)

        # Verify claude was invoked in non-interactive -p mode.
        call = json.loads(record.read_text(encoding="utf-8"))
        self.assertEqual(call["argv"][0], "-p")
        self.assertIn("install blender", call["argv"][1])

        # Verify bearconfig apply ran omarchy-pkg-add blender.
        pkg_log = (self.records / "pkg-add.log").read_text(encoding="utf-8")
        self.assertEqual(pkg_log.strip(), "blender")

        # Verify log entry written.
        log_text = self.log_file.read_text(encoding="utf-8")
        self.assertIn("result=applied", log_text)
        self.assertIn("harness=claude", log_text)
        self.assertIn("wish: install blender", log_text)
        self.assertIn('native = ["blender"]', log_text)

    def test_declined_does_not_apply(self):
        canned = 'version = 1\n\n[packages]\nnative = ["blender"]\n'
        self.install_stub_harness("claude", reply=canned)
        self.install_stub_gum(confirm_rc=1)

        proc = self.run_tower("install blender")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Declined. Nothing applied.", proc.stdout)
        self.assertFalse((self.records / "pkg-add.log").exists())

        log_text = self.log_file.read_text(encoding="utf-8")
        self.assertIn("result=declined", log_text)

    def test_stdin_fallback_defaults_to_no(self):
        canned = 'version = 1\n\n[packages]\nnative = ["blender"]\n'
        self.install_stub_harness("claude", reply=canned)
        # No gum stub installed -> stdin [y/N] fallback.
        proc = self.run_tower("install blender", input_text="\n")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Declined. Nothing applied.", proc.stdout)
        self.assertFalse((self.records / "pkg-add.log").exists())

    def test_invalid_toml_rejected(self):
        self.install_stub_harness("claude", reply='[packages\nnative = ["blender"\n')
        self.install_stub_gum(confirm_rc=0)

        proc = self.run_tower("install blender")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("invalid TOML", proc.stderr)
        self.assertFalse((self.records / "pkg-add.log").exists())
        self.assertIn("result=rejected-invalid-toml", self.log_file.read_text(encoding="utf-8"))

    def test_prose_reply_rejected(self):
        self.install_stub_harness("claude", reply="Sure, just run: sudo pacman -S blender\n")
        self.install_stub_gum(confirm_rc=0)

        proc = self.run_tower("install blender")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("invalid TOML", proc.stderr)
        self.assertFalse((self.records / "pkg-add.log").exists())

    def test_out_of_schema_section_and_key_rejected(self):
        self.install_stub_gum(confirm_rc=0)

        # Unknown top-level section.
        self.install_stub_harness("claude", reply="version = 1\n\n[bar]\nheight = 48\n")
        proc = self.run_tower("make the bar bigger")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("out-of-schema", proc.stderr)
        self.assertFalse((self.records / "pkg-add.log").exists())

        # Unknown key inside a valid section -> caught by `bearconfig check`.
        self.install_stub_harness("claude", reply='version = 1\n\n[packages]\nbogus = ["blender"]\n')
        proc = self.run_tower("install blender")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("bearconfig check", proc.stderr)
        self.assertIn("unknown key in [packages]: 'bogus'", proc.stderr)
        self.assertFalse((self.records / "pkg-add.log").exists())

    def test_escape_hatches_rejected(self):
        self.install_stub_gum(confirm_rc=0)

        for payload in (
            'version = 1\n\n[shell]\ncmd = "id"\n',
            'version = 1\n\n[hooks]\npost = ["touch /tmp/nope"]\n',
            'version = 1\n\n[dotfiles]\n"~/.bashrc" = { source = "/etc/passwd", mode = "copy" }\n',
            'version = 1\ninclude = ["/tmp/evil.toml"]\n',
        ):
            self.install_stub_harness("claude", reply=payload)
            proc = self.run_tower("do something sneaky")
            self.assertEqual(proc.returncode, 1, f"expected rejection for {payload!r}")
            self.assertIn("rejected", proc.stderr.lower())
            self.assertFalse((self.records / "pkg-add.log").exists())

    def test_fenced_fragment_without_version_is_normalized_and_checked(self):
        canned = '```toml\n[packages]\nnative = ["blender"]\n```\n'
        self.install_stub_harness("claude", reply=canned)
        self.install_stub_gum(confirm_rc=0)

        proc = self.run_tower("install blender")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual((self.records / "pkg-add.log").read_text(encoding="utf-8").strip(), "blender")

    def test_harness_missing_prints_setup_instructions(self):
        proc = self.run_tower("install blender")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("no supported AI CLI harness found", proc.stderr)
        self.assertIn("claude", proc.stderr)
        self.assertIn("vibe", proc.stderr)
        self.assertIn("ASK_THE_TOWER_HARNESS", proc.stderr)
        self.assertIn("result=harness-missing", self.log_file.read_text(encoding="utf-8"))

    def test_harness_exits_nonzero(self):
        self.install_stub_harness("claude", rc=2, stderr="temporary backend failure\n")
        proc = self.run_tower("install blender")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("exited with status 2", proc.stderr)
        self.assertIn("temporary backend failure", proc.stderr)
        self.assertIn("result=harness-error", self.log_file.read_text(encoding="utf-8"))

    def test_harness_auth_error_prints_login_hint(self):
        self.install_stub_harness("agy", rc=1, stderr="Error: not logged in. Please sign in first.\n")
        proc = self.run_tower("install blender")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("not logged in", proc.stderr)
        self.assertIn("agy login", proc.stderr)
        self.assertIn("result=harness-auth-error", self.log_file.read_text(encoding="utf-8"))

    def test_harness_preference_order_and_config(self):
        canned = 'version = 1\n\n[packages]\nnative = ["blender"]\n'
        rec_codex = self.install_stub_harness("codex", reply=canned)
        self.install_stub_gum(confirm_rc=1)

        # Only codex installed -> runs `codex exec <prompt>`.
        proc = self.run_tower("install blender")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(rec_codex.read_text(encoding="utf-8"))["argv"][0], "exec")

        # Install vibe and agy -> default preference order picks agy over vibe and codex.
        rec_vibe = self.install_stub_harness("vibe", reply=canned)
        rec_agy = self.install_stub_harness("agy", reply=canned)
        proc = self.run_tower("install blender")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(rec_agy.exists())
        self.assertFalse(rec_vibe.exists())
        self.assertEqual(json.loads(rec_agy.read_text(encoding="utf-8"))["argv"][0], "-p")

        # Configure ~/.config/bearcub/ask-the-tower.toml to prefer vibe with model & thinking,
        # and ~/.config/bearcub/conductor.toml to override vibe's oneshot_args to --prompt.
        bearcub_dir = self.config_home / "bearcub"
        bearcub_dir.mkdir(parents=True, exist_ok=True)
        (bearcub_dir / "conductor.toml").write_text(
            '[adapters.vibe]\noneshot_args = ["--prompt", "{prompt}"]\n',
            encoding="utf-8",
        )
        (bearcub_dir / "ask-the-tower.toml").write_text(
            'harness = "vibe"\nmodel = "mistral-large"\nthinking = "high"\n',
            encoding="utf-8",
        )
        proc = self.run_tower("install blender")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        vibe_argv = json.loads(rec_vibe.read_text(encoding="utf-8"))["argv"]
        self.assertEqual(vibe_argv[:5], ["--model", "mistral-large", "--thinking", "high", "--prompt"])

        # Env var overrides ~/.config/bearcub/ask-the-tower.toml.
        rec_claude = self.install_stub_harness("claude", reply=canned)
        proc = self.run_tower("install blender", env_extra={"ASK_THE_TOWER_HARNESS": "claude"})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(rec_claude.exists())
        self.assertEqual(json.loads(rec_claude.read_text(encoding="utf-8"))["argv"][0:4], ["--model", "mistral-large", "--effort", "high"])

    def test_wish_with_shell_metacharacters_and_quotes_handled_safely(self):
        pwn1 = self.tmp / "pwn1"
        pwn2 = self.tmp / "pwn2"
        wish = f'''install "blender"; $(touch {pwn1}) `touch {pwn2}` | 'echo $HOME' && echo > {pwn1}'''
        canned = 'version = 1\n\n[packages]\nnative = ["blender"]\n'
        record = self.install_stub_harness("claude", reply=canned)
        self.install_stub_gum(confirm_rc=0)

        proc = self.run_tower(wish)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(pwn1.exists())
        self.assertFalse(pwn2.exists())
        prompt_sent = json.loads(record.read_text(encoding="utf-8"))["argv"][1]
        self.assertIn(wish, prompt_sent)
        self.assertEqual((self.records / "pkg-add.log").read_text(encoding="utf-8").strip(), "blender")

    def test_desktop_prompt_handoff_uses_safe_wish_file(self):
        pwn = self.tmp / "pwn-desktop"
        wish = f'install "blender"; $(touch {pwn}) `id`'
        write_exec(
            self.stub_bin,
            "omarchy-menu-input",
            f"#!{self.python_bin}\nimport sys\nsys.stdout.write({(wish + chr(10))!r})\n",
        )
        launcher_log = self.records / "launcher.txt"
        write_exec(
            self.stub_bin,
            "omarchy-launch-floating-terminal-with-presentation",
            f"#!{self.python_bin}\n"
            "import json, pathlib, sys\n"
            "args = sys.argv[1:]\n"
            "wf = args[args.index('--wish-file') + 1]\n"
            f"pathlib.Path({str(launcher_log)!r}).write_text(json.dumps({{'args': args, 'wish_file': wf, 'wish': pathlib.Path(wf).read_text()}}))\n",
        )

        proc = self.run_tower("--prompt")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(pwn.exists())
        recorded = json.loads(launcher_log.read_text(encoding="utf-8"))
        # Wish content must NOT appear on the launcher command line (which uses bash -c).
        joined_args = " ".join(recorded["args"])
        self.assertNotIn("$(touch", joined_args)
        self.assertIn("--wish-file", recorded["args"])
        self.assertIn("--delete-wish-file", recorded["args"])
        self.assertEqual(recorded["wish"], wish)

        # Now feed the handed-off --wish-file back into omarchy-ask-the-tower and verify it cleans up.
        canned = 'version = 1\n\n[packages]\nnative = ["blender"]\n'
        record = self.install_stub_harness("claude", reply=canned)
        self.install_stub_gum(confirm_rc=1)
        proc2 = self.run_tower("--wish-file", recorded["wish_file"], "--delete-wish-file")
        self.assertEqual(proc2.returncode, 0, proc2.stderr)
        self.assertFalse(Path(recorded["wish_file"]).exists())
        self.assertIn(wish, json.loads(record.read_text(encoding="utf-8"))["argv"][1])

    def test_prompt_and_log_contain_no_secret_fixtures(self):
        # Plant secret fixtures in env, home credential files, and even git output.
        env_secret_1 = "sk-fixture-openai-secret-99999"
        env_secret_2 = "ghp_fixtureenvtoken1234567890"
        ssh_secret = "FIXTURE_SSH_PRIVATE_KEY_BODY_12345"
        aws_secret = "AKIAFIXTUREAWSKEY12345"
        gh_secret = "ghp_fixturefiletoken987654321"
        claude_secret = "sk-ant-fixture-claude-cred-55555"
        git_secret = "token=fixture_git_secret_abc123"

        (self.home / ".ssh").mkdir()
        (self.home / ".ssh" / "id_rsa").write_text(
            f"-----BEGIN OPENSSH PRIVATE KEY-----\n{ssh_secret}\n-----END OPENSSH PRIVATE KEY-----\n",
            encoding="utf-8",
        )
        (self.home / ".aws").mkdir()
        (self.home / ".aws" / "credentials").write_text(
            f"[default]\naws_access_key_id = {aws_secret}\n",
            encoding="utf-8",
        )
        (self.home / ".config" / "gh").mkdir(parents=True)
        (self.home / ".config" / "gh" / "hosts.yml").write_text(
            f"github.com:\n  oauth_token: {gh_secret}\n",
            encoding="utf-8",
        )
        (self.home / ".claude").mkdir()
        (self.home / ".claude" / "credentials.json").write_text(
            json.dumps({"apiKey": claude_secret}),
            encoding="utf-8",
        )

        # Also poison git config so bearconfig capture itself emits a secret-shaped line.
        self.install_system_stubs(git_name=git_secret, git_email="bear@example.com")

        canned = 'version = 1\n\n[packages]\nnative = ["blender"]\n'
        record = self.install_stub_harness("claude", reply=canned)
        self.install_stub_gum(confirm_rc=1)

        proc = self.run_tower(
            "install blender",
            env_extra={"OPENAI_API_KEY": env_secret_1, "GH_TOKEN": env_secret_2},
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

        prompt_sent = json.loads(record.read_text(encoding="utf-8"))["argv"][1]
        log_text = self.log_file.read_text(encoding="utf-8")

        for secret in (
            env_secret_1,
            env_secret_2,
            ssh_secret,
            aws_secret,
            gh_secret,
            claude_secret,
            git_secret,
        ):
            self.assertNotIn(secret, prompt_sent, f"secret leaked into prompt: {secret}")
            self.assertNotIn(secret, log_text, f"secret leaked into log: {secret}")

        # Verify expected non-secret context IS present in the prompt.
        self.assertIn("Available profiles", prompt_sent)
        self.assertIn("dev", prompt_sent)
        self.assertIn("bearconfig schema", prompt_sent)
        self.assertIn("Current machine capture", prompt_sent)
        self.assertIn("ripgrep", prompt_sent)

    def test_shipped_profile_wish_and_unsupported_noop(self):
        self.install_stub_gum(confirm_rc=0)

        # Profile include ("set up a dev machine") passes check and plans profile packages.
        self.install_stub_harness("claude", reply='version = 1\ninclude = ["profile:dev"]\n')
        proc = self.run_tower("set up a dev machine")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("+ docker (native)", proc.stdout)
        pkg_log = (self.records / "pkg-add.log").read_text(encoding="utf-8")
        self.assertIn("docker", pkg_log)

        # Unsupported wish returning empty version=1 + comment exits 0 as no-op without prompting.
        (self.records / "gum.log").unlink(missing_ok=True)
        self.install_stub_harness(
            "claude",
            reply="version = 1\n# unsupported: bar height is not a bearconfig key\n",
        )
        proc = self.run_tower("make the bar bigger")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Nothing to do.", proc.stdout)
        self.assertIn("bar height is not a bearconfig key", proc.stdout)
        self.assertFalse((self.records / "gum.log").exists())
        self.assertIn("result=no-op", self.log_file.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
