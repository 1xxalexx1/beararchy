#!/bin/bash

# omarchy-remote turns remote SSH access on and off: sshd plus UFW rules that
# accept SSH from the private networks only, never the internet. systemctl and
# ufw are stubbed, so what gets asserted is the exact sequence of privileged
# commands for on, off and status, and that running them again changes nothing.

set -euo pipefail

source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/base-test.sh"

test_dir=$(mktemp -d)
trap 'rm -rf "$test_dir"' EXIT

stub_bin="$test_dir/bin"
home="$test_dir/home"
mkdir -p "$stub_bin" "$home"

# The sudo stub logs the exact privileged command before running it, and marks
# the exec'd child so the systemctl and ufw stubs do not log the same invocation
# twice; the unprivileged status queries still log their own lines.
cat >"$stub_bin/sudo" <<'STUB'
#!/bin/bash
printf 'sudo %s\n' "$*" >>"${CALL_LOG:?}"
export VIA_SUDO=1
exec "$@"
STUB
cat >"$stub_bin/systemctl" <<'STUB'
#!/bin/bash
if [[ ${VIA_SUDO:-} != 1 ]]; then
  printf 'systemctl %s\n' "$*" >>"${CALL_LOG:?}"
fi
case "$1 $2 $3" in
"is-enabled --quiet sshd") [[ ${SSHD_ENABLED:-0} == 1 ]] ;;
"is-active --quiet sshd") [[ ${SSHD_ACTIVE:-0} == 1 ]] ;;
*) exit 0 ;;
esac
STUB
cat >"$stub_bin/ufw" <<'STUB'
#!/bin/bash
if [[ ${VIA_SUDO:-} != 1 ]]; then
  printf 'ufw %s\n' "$*" >>"${CALL_LOG:?}"
fi
exit 0
STUB
cat >"$stub_bin/ssh-keygen" <<'STUB'
#!/bin/bash
exit 0
STUB
cat >"$stub_bin/ip" <<'STUB'
#!/bin/bash
printf '%s\n' \
  "wlp1s0      UP             192.168.1.50/24" \
  "tailscale0  UP             100.101.102.103/32" \
  "enp3s0      UP             172.20.10.2/24"
STUB
cat >"$stub_bin/omarchy-pkg-present" <<'STUB'
#!/bin/bash
[[ ${OPENSSH_INSTALLED:-0} == 1 ]]
STUB
cat >"$stub_bin/omarchy-pkg-add" <<'STUB'
#!/bin/bash
printf 'omarchy-pkg-add %s\n' "$*" >>"${CALL_LOG:?}"
STUB
cat >"$stub_bin/omarchy-runs-tailscale" <<'STUB'
#!/bin/bash
[[ ${TAILSCALE_UP:-0} == 1 ]]
STUB
# ufw presence goes through these helpers, so a machine with ufw installed
# cannot leak the real binary into the without-ufw scenarios.
cat >"$stub_bin/omarchy-cmd-present" <<'STUB'
#!/bin/bash
[[ $1 == ufw ]] && [[ ${UFW_INSTALLED:-1} == 1 ]]
STUB
cat >"$stub_bin/omarchy-cmd-missing" <<'STUB'
#!/bin/bash
[[ $1 == ufw ]] && [[ ${UFW_INSTALLED:-1} != 1 ]]
STUB
chmod +x "$stub_bin"/*

CALL_LOG="$test_dir/calls"

run_action() {
  HOME="$home" CALL_LOG="$CALL_LOG" \
    OPENSSH_INSTALLED="${OPENSSH_INSTALLED:-1}" \
    SSHD_ENABLED="${SSHD_ENABLED:-0}" SSHD_ACTIVE="${SSHD_ACTIVE:-0}" \
    TAILSCALE_UP="${TAILSCALE_UP:-0}" UFW_INSTALLED="${UFW_INSTALLED:-1}" \
    PATH="$stub_bin:$ROOT/bin:$PATH" \
    bash "$ROOT/bin/omarchy-remote" "$@"
}

assert_calls() {
  [[ $(<"$CALL_LOG") == "$1" ]] || fail "$2" "$(cat "$CALL_LOG")"
}

expected_on=$'sudo systemctl enable sshd.service\nsudo systemctl reload-or-restart sshd.service\nsudo ufw allow in proto tcp from 10.0.0.0/8 to any port 22 comment omarchy-remote\nsudo ufw allow in proto tcp from 172.16.0.0/12 to any port 22 comment omarchy-remote\nsudo ufw allow in proto tcp from 192.168.0.0/16 to any port 22 comment omarchy-remote\nsudo ufw reload'
expected_off=$'sudo systemctl disable --now sshd.service\nsudo ufw --force delete allow in proto tcp from 10.0.0.0/8 to any port 22\nsudo ufw --force delete allow in proto tcp from 172.16.0.0/12 to any port 22\nsudo ufw --force delete allow in proto tcp from 192.168.0.0/16 to any port 22\nsudo ufw reload'

# on enables and starts sshd, and opens exactly the three private networks.
: >"$CALL_LOG"
output=$(run_action on) || fail "remote on runs"
assert_calls "$expected_on" "on enables sshd and opens ufw for the private networks only"
[[ $output == *'Remote access is on.'* ]] || fail "on reports that remote access is on"
pass "on enables sshd and opens ufw for the private networks only"

# on is idempotent: running it again issues the same commands and still works.
first_run=$(<"$CALL_LOG")
: >"$CALL_LOG"
output=$(run_action on) || fail "remote on runs a second time"
assert_calls "$expected_on" "on is idempotent"
[[ $first_run == "$expected_on" ]] || fail "the first on run issued the expected commands"
pass "on is idempotent"

# on installs the SSH server first when the package is missing.
OPENSSH_INSTALLED=0
: >"$CALL_LOG"
output=$(run_action on) || fail "remote on runs without openssh installed"
assert_calls $'omarchy-pkg-add openssh\nsudo ssh-keygen -A\n'"$expected_on" \
  "on installs openssh and its host keys before enabling sshd"
[[ $output == *'Installing the OpenSSH server...'* ]] || fail "on says it is installing the server"
pass "on installs openssh and its host keys before enabling sshd"
OPENSSH_INSTALLED=1

# on without ufw still enables sshd, and touches no firewall.
UFW_INSTALLED=0
: >"$CALL_LOG"
output=$(run_action on) || fail "remote on runs without ufw"
assert_calls $'sudo systemctl enable sshd.service\nsudo systemctl reload-or-restart sshd.service' \
  "on skips the firewall when ufw is missing"
[[ $output == *'UFW is not installed; skipping firewall rules.'* ]] || fail "on says the firewall is skipped"
pass "on skips the firewall when ufw is missing"
UFW_INSTALLED=1

# off stops and disables sshd, and removes exactly the rules on added.
: >"$CALL_LOG"
output=$(run_action off) || fail "remote off runs"
assert_calls "$expected_off" "off disables sshd and removes the local-network firewall rules"
[[ $output == *'Remote access is off.'* ]] || fail "off reports that remote access is off"
pass "off disables sshd and removes the local-network firewall rules"

# off is idempotent: deleting absent rules and disabling a stopped service are
# both tolerated, so the second run issues the same commands.
: >"$CALL_LOG"
run_action off >/dev/null || fail "remote off runs a second time"
assert_calls "$expected_off" "off is idempotent"
pass "off is idempotent"

# off without ufw only stops the service.
UFW_INSTALLED=0
: >"$CALL_LOG"
run_action off >/dev/null || fail "remote off runs without ufw"
assert_calls $'sudo systemctl disable --now sshd.service' "off skips the firewall when ufw is missing"
pass "off skips the firewall when ufw is missing"
UFW_INSTALLED=1

# status, everything on: says on, lists only the private-network interfaces
# (Tailscale's 100.x address stays out of the local network list), and reports
# Tailscale.
SSHD_ENABLED=1 SSHD_ACTIVE=1 TAILSCALE_UP=1
: >"$CALL_LOG"
output=$(run_action status) || fail "remote status runs"
expected_status_on=$'Remote access: on\nSSH server: enabled and running\nFirewall: local network only (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16)\nReachable from the local network:\n  wlp1s0: 192.168.1.50/24\n  enp3s0: 172.20.10.2/24\nTailscale: up'
[[ $output == "$expected_status_on" ]] || fail "status reports on with the local interfaces" "$output"
assert_calls $'systemctl is-enabled --quiet sshd\nsystemctl is-active --quiet sshd' \
  "status only asks systemctl about the sshd state"
pass "status reports on with the local interfaces and Tailscale up"

# status, everything off.
SSHD_ENABLED=0 SSHD_ACTIVE=0 TAILSCALE_UP=0
: >"$CALL_LOG"
output=$(run_action status) || fail "remote status runs when off"
[[ $output == $'Remote access: off\nSSH server: not running\nTailscale: not running' ]] ||
  fail "status reports off plainly" "$output"
pass "status reports off plainly"

# status, enabled but stopped: off, with the discrepancy spelled out.
SSHD_ENABLED=1 SSHD_ACTIVE=0
: >"$CALL_LOG"
output=$(run_action status) || fail "remote status runs with sshd stopped"
[[ $output == $'Remote access: off\nSSH server: enabled but not running\nTailscale: not running' ]] ||
  fail "status reports a stopped sshd" "$output"
pass "status reports a stopped sshd"
SSHD_ENABLED=0

# An unknown action is a usage error, not a best guess.
: >"$CALL_LOG"
status=0
output=$(run_action sideways 2>&1) || status=$?
(( status == 2 )) || fail "an unknown action exits 2, not $status"
[[ $output == *'Usage: omarchy-remote <on|off|status>'* ]] || fail "an unknown action prints the usage" "$output"
[[ -s $CALL_LOG ]] && fail "an unknown action changes nothing"
pass "an unknown action prints the usage and changes nothing"
