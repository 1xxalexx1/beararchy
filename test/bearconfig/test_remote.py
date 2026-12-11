import unittest

from test_capture import CaptureTestCase
from test_plan import PlanTestCase, write_toml


class RemotePlanTest(PlanTestCase):
    def state_with(self, record, helpers=("omarchy-setup-remote-agent", "omarchy-remote-agent-remove")):
        state = self.state_cls(helpers=list(helpers))
        state.remote_agent_record = lambda: record
        return state

    def test_mode_tailscale_runs_setup_without_any_key(self):
        actions, notes = self.plan('version = 1\n\n[remote]\nmode = "tailscale"\n', state=self.state_with(None))
        self.assertEqual(self.argvs(actions), [["omarchy-setup-remote-agent", "--ssh=tailscale", "--no-sudo", "--yes"]])

    def test_limited_sudo_is_passed_through(self):
        actions, _ = self.plan('version = 1\n\n[remote]\nmode = "tailscale"\nsudo = "limited"\n', state=self.state_with(None))
        self.assertIn("--sudo", self.argvs(actions)[0])

    def test_already_set_up_is_a_no_op(self):
        actions, _ = self.plan('version = 1\n\n[remote]\nmode = "tailscale"\n', state=self.state_with({"user": "agent"}))
        self.assertEqual(actions, [])

    def test_off_removes_only_when_set_up(self):
        actions, _ = self.plan('version = 1\n\n[remote]\nmode = "off"\n', state=self.state_with({"user": "agent"}))
        self.assertEqual(self.argvs(actions), [["omarchy-remote-agent-remove", "--yes"]])
        actions, _ = self.plan('version = 1\n\n[remote]\nmode = "off"\n', state=self.state_with(None))
        self.assertEqual(actions, [])

    def test_missing_helper_is_unsupported(self):
        actions, notes = self.plan('version = 1\n\n[remote]\nmode = "tailscale"\n', state=self.state_with(None, helpers=()))
        self.assertEqual(actions, [])
        self.assertTrue(any("unsupported here" in note for _, note in notes))

    def test_bad_values_are_errors(self):
        for body in ('mode = "wide-open"', 'sudo = "yes"', 'mode = "sshd"', 'authkey = "x"'):
            with self.subTest(body=body):
                with self.assertRaises(self.bc.ConfigError):
                    self.bc.load_config(write_toml(self.tmp, "bad.toml", f"version = 1\n\n[remote]\n{body}\n"))

    def test_auth_key_shaped_values_are_secret_patterns(self):
        self.assertTrue(self.bc.bytes_have_secret(b"tsk" + b"ey-auth-abcdef"))


class RemoteCaptureTest(CaptureTestCase):
    def capture_remote(self, record):
        state = self.state()
        state.remote_agent_record = lambda: record
        target = self.tmp / "m.toml"
        rc, out, err = self.capture(["capture", str(target), "--sections", "remote"], state=state)
        return rc, (target.read_text() if target.exists() else ""), out

    def test_tailscale_with_sudo_is_captured_without_secrets(self):
        rc, text, _ = self.capture_remote({"tailscale_ssh": "set", "sudoers": "/etc/sudoers.d/x", "user": "agent"})
        self.assertEqual(rc, 0)
        self.assertIn('mode = "tailscale"', text)
        self.assertIn('sudo = "limited"', text)
        self.assertNotIn("100.", text)

    def test_not_set_up_captures_nothing(self):
        _, text, _ = self.capture_remote(None)
        self.assertNotIn("[remote]", text)

    def test_sshd_mode_is_not_captured(self):
        _, text, out = self.capture_remote({"sshd_conf": "/etc/ssh/x", "user": "agent"})
        self.assertNotIn("[remote]", text)
        self.assertIn("not captured", out)


if __name__ == "__main__":
    unittest.main()
