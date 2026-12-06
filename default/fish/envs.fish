# Port of default/bash/envs (and the parts of default/bash/env-bootstrap it
# sources; fish cannot source that bash file, so the PATH surgery is
# duplicated here — keep the two in sync).

# Editor used by CLI
if not set -q EDITOR
  set -gx EDITOR "omarchy-launch-editor --inline"
end
set -gx SUDO_EDITOR "$EDITOR"

# Used by terminal programs (like gh) to open URLs detached from the terminal
# process tree. Shell-scoped on purpose: exporting BROWSER session-wide makes
# xdg-settings refuse to change the default browser.
if not set -q BROWSER
  set -gx BROWSER omarchy-launch-browser
end
set -gx BAT_THEME ansi

# Color man pages with bat
set -gx MANROFFOPT -c
set -gx MANPAGER "sh -c 'col -bx | bat -l man -p'"

# /etc/omarchy.conf is written by omarchy-dev-link and reset by
# omarchy-dev-unlink. When absent, keep an inherited OMARCHY_PATH (the conf.d
# drop-in already defaults it to /usr/share/omarchy; bash clobbers it here, but
# fish honours what the session started with) instead of a stale one.
if test -f /etc/omarchy.conf
  while read -l line
    if string match -qr '^[A-Za-z_][A-Za-z0-9_]*=' -- $line
      set -l kv (string split -m 1 '=' -- $line)
      set -l value (string trim --chars='"' -- $kv[2])
      set -gx $kv[1] $value
    end
  end </etc/omarchy.conf
  set -q OMARCHY_PATH; or set -gx OMARCHY_PATH /usr/share/omarchy
end

# Only prepend in dev-link mode. On a production install, the binaries are
# already on PATH as /usr/bin/omarchy-* via the omarchy package — prepending
# /usr/share/omarchy/bin would just be noise.
if test "$OMARCHY_PATH" != /usr/share/omarchy; and not contains -- "$OMARCHY_PATH/bin" $PATH
  set -gx PATH "$OMARCHY_PATH/bin" $PATH
end

# The subscription account dispatchers for claude, codex and grok must precede
# real tool directories inherited from a parent shell, so scripts follow account
# switches without shell functions. mise's command wrappers did this once; that
# directory is dropped wherever an older session left it. mise's shims go just
# ahead of the system directories, as in the uwsm session, so a version pinned
# with mise wins in login shells too while anything a parent put first stays first.
set -l wrapper_dir $HOME/.local/state/omarchy/agent-accounts/bin
set -l mise_data_dir (set -q MISE_DATA_DIR; and echo $MISE_DATA_DIR; or echo (set -q XDG_DATA_HOME; and echo $XDG_DATA_HOME; or echo $HOME/.local/share)/mise)
set -l old_wrapper_dir $mise_data_dir/command-wrappers/bin
set -l shims_dir $HOME/.local/share/mise/shims
set -l system_dirs /usr/local/sbin /usr/local/bin /usr/sbin /usr/bin /sbin /bin
set -l new_path $wrapper_dir
set -l shims_placed 0
for d in $PATH
  contains -- $d $wrapper_dir $old_wrapper_dir; and continue
  if test $shims_placed -eq 0; and contains -- $d $system_dirs
    set -a new_path $shims_dir
    set shims_placed 1
  end
  set -a new_path $d
end
if test $shims_placed -eq 0
  set -a new_path $shims_dir
end
set -gx PATH $new_path

# Arch's ROCm packages keep their commands in /opt/rocm/bin, which rocm-core's
# /etc/profile.d/rocm.sh adds only for login shells.
if test -d /opt/rocm/bin
  set -q ROCM_PATH; or set -gx ROCM_PATH /opt/rocm
  if not contains -- /opt/rocm/bin $PATH
    set -gx PATH $PATH /opt/rocm/bin
  end
end

# ~/.local/bin is appended, so system binaries keep precedence over it. Keep
# this order in sync with the PAM PATH line from install/config/ssh-command-path.sh,
# which covers SSH commands that run no shell setup at all.
if not contains -- $HOME/.local/bin $PATH
  set -gx PATH $PATH $HOME/.local/bin
end

# /etc/profile.d/locale.sh is what puts /etc/locale.conf into the environment,
# and it only runs for login shells. Fish started by SSH or herdr's remote
# bridge misses it and lands in the C locale, where printf emits \u/\U escapes
# literally instead of the character. Mirror locale.sh for those sessions.
if not set -q LANG
  if test -r /etc/locale.conf
    while read -l line
      if string match -qr '^[A-Za-z_][A-Za-z0-9_]*=' -- $line
        set -l kv (string split -m 1 '=' -- $line)
        set -gx $kv[1] (string unescape -- $kv[2])
      end
    end </etc/locale.conf
  end
  set -q LANG; or set -gx LANG C.UTF-8
  for lcvar in LANGUAGE LC_CTYPE LC_NUMERIC LC_TIME LC_COLLATE LC_MONETARY LC_MESSAGES LC_PAPER LC_NAME LC_ADDRESS LC_TELEPHONE LC_MEASUREMENT LC_IDENTIFICATION
    set -q $lcvar; or set -gx $lcvar $LANG
  end
end

# A herdr server started over SSH has no WAYLAND_DISPLAY, so its panes can't
# read the desktop clipboard once you attach locally. Inherit the live graphical
# session's Wayland display inside herdr panes without exporting it to plain
# SSH sessions (where omarchy-launch-editor falls back to vi).
if test "$HERDR_ENV" = 1; and not set -q WAYLAND_DISPLAY
  set -l runtime_dir (set -q XDG_RUNTIME_DIR; and echo $XDG_RUNTIME_DIR; or echo /run/user/(id -u))
  set -l wayland_display (systemctl --user show-environment 2>/dev/null | string replace -rf '^WAYLAND_DISPLAY=' '')
  if test -n "$wayland_display"; and test -S "$runtime_dir/$wayland_display"
    set -gx WAYLAND_DISPLAY $wayland_display
  end
end
