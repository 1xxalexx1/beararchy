#!/bin/bash

set -euo pipefail

source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/base-test.sh"

test_tmp=$(mktemp -d)
trap 'rm -rf "$test_tmp"' EXIT

stubs="$test_tmp/stubs"
mkdir -p "$stubs" "$test_tmp/home"
export REMOTE_TEST_LOG="$test_tmp/commands.log"
export OMARCHY_REMOTE_AGENT_STATE="$test_tmp/state/remote-agent.state"
export OMARCHY_REMOTE_AGENT_SUDOERS="$test_tmp/etc/sudoers.d/omarchy-remote-agent"
export OMARCHY_REMOTE_AGENT_SSHD_CONF="$test_tmp/etc/ssh/60-omarchy-remote-agent.conf"
export REMOTE_TEST_HOME="$test_tmp/home/agent"
: >"$REMOTE_TEST_LOG"

# Every stub logs its exact argument list; the tests compare against that.
logging_stub() {
  local name=$1 body=${2:-}
  cat >"$stubs/$name" <<STUB
#!/bin/bash
printf '%s\n' "$name \$*" >>"\$REMOTE_TEST_LOG"
$body
STUB
  chmod +x "$stubs/$name"
}

# sudo only passes through; the stub for the real command does the logging.
cat >"$stubs/sudo" <<'STUB'
#!/bin/bash
exec "$@"
STUB
chmod +x "$stubs/sudo"

cat >"$stubs/tailscale" <<'STUB'
#!/bin/bash
printf '%s\n' "tailscale $*" >>"$REMOTE_TEST_LOG"
case "$1" in
  status) [[ ${TS_UP:-1} == 1 ]] ;;
  ip) echo 100.64.0.7 ;;
  debug) echo "{\"RunSSH\": ${TS_RUNSSH:-false}}" ;;
  *) ;;
esac
STUB
chmod +x "$stubs/tailscale"

cat >"$stubs/id" <<'STUB'
#!/bin/bash
[[ ${AGENT_EXISTS:-0} == 1 ]]
STUB
chmod +x "$stubs/id"

cat >"$stubs/getent" <<'STUB'
#!/bin/bash
echo "agent:x:1001:1001:Beararchy remote agent:$REMOTE_TEST_HOME:/bin/bash"
STUB
chmod +x "$stubs/getent"

logging_stub useradd 'mkdir -p "$REMOTE_TEST_HOME"'
logging_stub userdel 'rm -rf "$REMOTE_TEST_HOME"'
logging_stub ufw 'if [[ $1 == status ]]; then echo "Status: active"; fi'
logging_stub systemctl 'if [[ $1 == is-enabled ]]; then [[ ${SSHD_WAS_ENABLED:-0} == 1 ]]; fi'
logging_stub visudo ''
logging_stub sshd ''
logging_stub chown ''
logging_stub loginctl ''

export PATH="$stubs:$PATH"
setup="$ROOT/bin/omarchy-setup-remote-agent"
remove="$ROOT/bin/omarchy-remote-agent-remove"

reset_log() { : >"$REMOTE_TEST_LOG"; }
log_has() { grep -qxF -- "$1" "$REMOTE_TEST_LOG"; }

# --- refusal when Tailscale is down: nothing at all may change ---------------
if TS_UP=0 "$setup" --yes >"$test_tmp/down.out" 2>&1; then
  fail "setup refuses when Tailscale is down"
fi
grep -q "Tailscale is not up" "$test_tmp/down.out" || fail "refusal explains Tailscale is down" "$(cat "$test_tmp/down.out")"
[[ ! -e $OMARCHY_REMOTE_AGENT_STATE ]] || fail "refusal leaves no state file"
! grep -qE '^(useradd|ufw|sudoers|tailscale set)' "$REMOTE_TEST_LOG" || fail "refusal runs no changing command" "$(cat "$REMOTE_TEST_LOG")"
pass "setup refuses to run when Tailscale is down, changing nothing"

# --- an existing user named agent is never taken over ------------------------
reset_log
if AGENT_EXISTS=1 "$setup" --yes >"$test_tmp/exists.out" 2>&1; then
  fail "setup refuses an existing agent user"
fi
! grep -q '^useradd' "$REMOTE_TEST_LOG" || fail "existing user: useradd not called"
pass "setup refuses to take over an existing 'agent' user"

# --- no auth key is accepted ------------------------------------------------
fake_authkey="tsk""ey-auth-FAKEFAKEFAKE12345"
if "$setup" "--authkey=$fake_authkey" >"$test_tmp/key.out" 2>&1; then
  fail "setup rejects an auth key argument"
fi
! grep -qF "$fake_authkey" "$test_tmp/key.out" || fail "auth key value is never echoed"
pass "setup rejects auth keys and never echoes them"

# --- default run: Tailscale SSH, no sudo -------------------------------------
reset_log
"$setup" --yes >"$test_tmp/setup.out" 2>&1 || fail "default setup succeeds" "$(cat "$test_tmp/setup.out")"
expected=$(cat <<'EXPECT'
tailscale status
tailscale ip -4
useradd --create-home --shell /bin/bash --comment Beararchy remote agent agent
tailscale debug prefs
tailscale set --ssh
ufw allow in on tailscale0 to any port 22 proto tcp comment omarchy-remote-agent
ufw status
EXPECT
)
[[ $(cat "$REMOTE_TEST_LOG") == "$expected" ]] || fail "default setup runs exactly the expected commands" "$(diff <(echo "$expected") "$REMOTE_TEST_LOG" || true)"
pass "default setup runs exactly the expected commands"

[[ ! -e $OMARCHY_REMOTE_AGENT_SUDOERS ]] || fail "no sudoers file without the sudo choice"
expected_state=$(cat <<'EXPECT'
version=1
user=agent
tailscale_ssh=set
tailscale_ssh_before=off
ufw_rule=allow in on tailscale0 to any port 22 proto tcp
EXPECT
)
[[ $(cat "$OMARCHY_REMOTE_AGENT_STATE") == "$expected_state" ]] || fail "state file records exactly what was done" "$(cat "$OMARCHY_REMOTE_AGENT_STATE")"
pass "state file records exactly what was done; no sudo by default"

grep -q "No sudo" "$test_tmp/setup.out" || fail "output states there is no sudo"
grep -q "omarchy-remote-agent-remove" "$test_tmp/setup.out" || fail "output says how to undo"
pass "output says what is reachable and how to undo"

# --- a second run is refused -------------------------------------------------
if "$setup" --yes >/dev/null 2>&1; then fail "second setup refused while state exists"; fi
pass "setup refuses to run twice"

# --- exact removal -----------------------------------------------------------
reset_log
"$remove" --yes >"$test_tmp/remove.out" 2>&1 || fail "removal succeeds" "$(cat "$test_tmp/remove.out")"
expected=$(cat <<'EXPECT'
ufw --force delete allow in on tailscale0 to any port 22 proto tcp
tailscale set --ssh=false
loginctl terminate-user agent
userdel --remove agent
EXPECT
)
[[ $(cat "$REMOTE_TEST_LOG") == "$expected" ]] || fail "removal runs exactly the expected commands" "$(diff <(echo "$expected") "$REMOTE_TEST_LOG" || true)"
[[ ! -e $OMARCHY_REMOTE_AGENT_STATE ]] || fail "removal deletes the state file"
pass "removal undoes exactly what was recorded and deletes the state file"

reset_log
"$remove" --yes >"$test_tmp/remove2.out" 2>&1 || fail "second removal is harmless"
[[ ! -s $REMOTE_TEST_LOG ]] || fail "second removal runs nothing"
pass "removal with no state file does nothing"

# --- Tailscale SSH that was already on is left on ----------------------------
reset_log
TS_RUNSSH=true "$setup" --yes >/dev/null 2>&1 || fail "setup with SSH already on"
reset_log
"$remove" --yes >"$test_tmp/remove3.out" 2>&1 || fail "removal with SSH already on"
! grep -q 'tailscale set --ssh=false' "$REMOTE_TEST_LOG" || fail "pre-existing Tailscale SSH is not turned off"
pass "removal leaves Tailscale SSH on when it was on before"

# --- sudo choice and sshd mode -----------------------------------------------
ssh-keygen -q -t ed25519 -N "" -f "$test_tmp/agent_key" >/dev/null
pubkey=$(cat "$test_tmp/agent_key.pub")
reset_log
"$setup" --yes --ssh=sshd --sudo "--key=$pubkey" >"$test_tmp/setup2.out" 2>&1 || fail "sshd + sudo setup succeeds" "$(cat "$test_tmp/setup2.out")"
log_has "sshd -t" || fail "sshd config validated"
log_has "systemctl enable sshd.service" || fail "sshd enabled"
log_has "systemctl reload-or-restart sshd.service" || fail "sshd reloaded"
grep -q '^visudo -cf ' "$REMOTE_TEST_LOG" || fail "sudoers validated"
grep -q "^ListenAddress 100.64.0.7$" "$OMARCHY_REMOTE_AGENT_SSHD_CONF" || fail "sshd listens on the tailnet address only"
grep -q "NOPASSWD: /usr/bin/systemctl status \*" "$OMARCHY_REMOTE_AGENT_SUDOERS" || fail "limited sudoers rule written"
! grep -q "NOPASSWD: ALL" "$OMARCHY_REMOTE_AGENT_SUDOERS" || fail "sudoers rule is not blanket"
[[ $(stat -c %a "$OMARCHY_REMOTE_AGENT_SUDOERS") == 440 ]] || fail "sudoers file mode is 440"
[[ $(cat "$REMOTE_TEST_HOME/.ssh/authorized_keys") == "$pubkey" ]] || fail "public key authorized"
! grep -q "ssh-ed25519\|AAAA" "$OMARCHY_REMOTE_AGENT_STATE" || fail "state file holds no key material"
pass "sshd mode: tailnet-only listen address, validated limited sudo, public key only"

reset_log
"$remove" --yes >/dev/null 2>&1 || fail "removal of sshd setup"
[[ ! -e $OMARCHY_REMOTE_AGENT_SSHD_CONF && ! -e $OMARCHY_REMOTE_AGENT_SUDOERS && ! -e $OMARCHY_REMOTE_AGENT_STATE && ! -d $REMOTE_TEST_HOME ]] || fail "removal deletes sshd conf, sudoers, state and home"
log_has "systemctl disable --now sshd.service" || fail "sshd that was off before is turned off again"
pass "removal of sshd mode restores sshd and removes sudoers, config and user"

# --- a private key is refused ------------------------------------------------
if "$setup" --yes --ssh=sshd "--key=-----BEGIN OPENSSH PRIVATE KEY-----" >"$test_tmp/priv.out" 2>&1; then
  fail "private key refused"
fi
[[ ! -e $OMARCHY_REMOTE_AGENT_STATE ]] || fail "refused private key leaves no state"
pass "a private key is refused before anything changes"

# --- nothing key-shaped anywhere ---------------------------------------------
key_shape='tskey-[A-Za-z0-9]{8,}|BEGIN [A-Z ]*PRIVATE KEY-----[A-Za-z0-9+/]'
if grep -rEq -- "$key_shape" "$test_tmp"/*.out "$REMOTE_TEST_LOG" "$ROOT/bin/omarchy-setup-remote-agent" "$ROOT/bin/omarchy-remote-agent-remove" "$ROOT/test/shell.d/remote-agent-test.sh" "$ROOT/docs/remote-agent.md"; then
  fail "no key-shaped string in fixtures, logs, scripts or docs"
fi
pass "no key-shaped string in fixtures, logs, scripts or docs"
