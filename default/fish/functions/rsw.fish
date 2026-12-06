# Rsync-on-change watchers: rsw starts one in the background, lsw lists, dsw stops
# (port of default/bash/fns/rsyncing)

function rsw --description 'Watch a directory and rsync it on every change'
  if test (count $argv) -ne 2
    echo "Usage: rsw <source> <destination>"
    return 1
  end
  set -l src (string trim --right --chars=/ -- "$argv[1]")
  set -l dest "$argv[2]"
  # Reuse one SSH connection per login, so 1Password only prompts once.
  set -l sockets (set -q XDG_RUNTIME_DIR; and echo $XDG_RUNTIME_DIR; or echo $HOME/.ssh/sockets)
  mkdir -p "$sockets"
  set -l rsh "ssh -o ControlMaster=auto -o ControlPath=$sockets/rsw-%r@%h:%p -o ControlPersist=yes"
  setsid --fork env RSYNC_RSH="$rsh" bash -c 'rsync -a "$1/" "$2"; while inotifywait -r -q -e modify,create,delete,move "$1"; do rsync -a "$1/" "$2"; done' rsw-watch "$src" "$dest" >/dev/null 2>&1
  echo "Watching $src -> $dest"
end

function lsw --description 'List active rsync-on-change watchers'
  set -l found 0
  for pid in (pgrep -f 'rsw-watch ')
    if not test -r /proc/$pid/cmdline
      continue
    end
    # /proc cmdline words are NUL-separated
    set -l args (string split0 < /proc/$pid/cmdline)
    for i in (seq (count $args))
      if test "$args[$i]" = rsw-watch; and test (math $i + 2) -le (count $args)
        echo "$pid: $args[(math $i + 1)] -> $args[(math $i + 2)]"
        set found 1
        break
      end
    end
  end
  if test $found -eq 0
    echo "No active watches"
  end
end

function dsw --description 'Stop rsync-on-change watchers'
  set -l found 0
  for pid in (pgrep -f 'rsw-watch ')
    # setsid forked the watcher into its own process group, named after its pid
    if command kill -- "-$pid" 2>/dev/null
      echo "Stopped watch (pid $pid)"
      set found 1
    end
  end
  if test $found -eq 0
    echo "No active watches"
  end
end
