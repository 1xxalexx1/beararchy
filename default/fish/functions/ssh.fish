# Wrap ssh to clean up the terminal and reconnect when a connection drops.
#
# A remote tmux, herdr, or editor arms terminal modes over the SSH pipe (mouse
# tracking, focus reporting, the alternate screen) that only it can disarm. If
# the connection dies instead of exiting cleanly, those modes stay armed on the
# local terminal, and every mouse move floods the prompt with escape junk.
# (port of default/bash/fns/ssh-reconnect)

function ssh --description 'ssh that cleans up the terminal and reconnects dropped interactive sessions'
  set -l started (date +%s)
  command ssh $argv
  set -l rc $status

  if not isatty 1
    return $rc
  end
  _ssh_disarm

  # Reconnect only when an interactive session drops: ssh exits 255 for
  # transport failures, but a fast 255 with no established session is a
  # connect/auth failure, a remote command's own 255 passes through
  # indistinguishably and must not replay its side effects, and redirected
  # stdin would feed the remaining piped input to a fresh remote shell.
  if test $rc -ne 255; or not isatty 0; or not _ssh_interactive $argv; or test (math (date +%s) - $started) -lt 30
    return $rc
  end

  # Keep retrying fast failures, since a rebooting server refuses connections
  # too. Ctrl-C reaches the whole foreground process group, so it cancels both
  # the in-flight attempt and the loop itself.
  while true
    echo "Connection lost. Reconnecting (Ctrl-C to stop)..."
    sleep 2
    command ssh $argv
    set rc $status
    _ssh_disarm
    if test $rc -ne 255
      return $rc
    end
  end
end

function _ssh_disarm --description 'Disarm remote terminal modes left armed by a dead ssh session'
  # Disarm mouse tracking (1000/1002/1003, 1006 encoding), focus reporting
  # (1004), and the alternate screen (1049), and show the cursor again.
  printf '\033[?1000l\033[?1002l\033[?1003l\033[?1006l\033[?1004l\033[?1049l\033[?25h'
end

# True for an interactive session: a destination and no remote command. The
# letters are the ssh(1) options that consume a value, so their arguments are
# not mistaken for the destination.
function _ssh_interactive
  set -l value_opts BbcDEeFIiJLlmOoPpQRSWw
  set -l orig $argv
  set -l dest ""
  set -l opts_done 0

  while set -q argv[1]
    set -l arg "$argv[1]"
    set -e argv[1]

    if test $opts_done -eq 0; and test "$arg" = --
      set opts_done 1
    else if test $opts_done -eq 0; and string match -qr -- '^-.+' "$arg"
      set -l letters (string sub -s 2 -- "$arg")
      for i in (seq (string length "$letters"))
        set -l letter (string sub -s $i -l 1 -- "$letters")
        if string match -q "*$letter*" -- $value_opts
          # The value is glued to the letter (-p2222) unless the letter ends
          # the argument, in which case it consumes the next one (-p 2222).
          if test $i -eq (string length "$letters")
            set -e argv[1]
          end
          break
        end
      end
    else if test -z "$dest"
      set dest "$arg"
    else
      return 1
    end
  end

  test -n "$dest"; or return 1

  # A RemoteCommand from ssh_config or -o replays on reconnect just like a
  # positional command; ssh -G resolves the effective configuration for this
  # exact invocation without connecting. Fail closed when it cannot resolve,
  # since an undetected RemoteCommand must not replay. The explicit "none"
  # cancels a configured command, and some versions emit it when unset.
  set -l resolved (command ssh -G $orig 2>/dev/null); or return 1
  for line in (string match -ri '^remotecommand ' -- $resolved)
    if not string match -qi '^remotecommand none$' -- "$line"
      return 1
    end
  end
  return 0
end
