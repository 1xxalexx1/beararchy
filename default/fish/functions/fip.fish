# SSH Port Forwarding Functions (port of default/bash/fns/ssh-port-forwarding)

function fip --description 'Forward local ports to a host over ssh'
  if test (count $argv) -lt 2
    echo "Usage: fip <host> <port1> [port2] ..."
    return 1
  end
  set -l host "$argv[1]"
  for port in $argv[2..]
    ssh -f -N -L "$port:localhost:$port" "$host"; and echo "Forwarding localhost:$port -> $host:$port"
  end
end

function dip --description 'Stop ssh port forwards'
  if test (count $argv) -eq 0
    echo "Usage: dip <port1> [port2] ..."
    return 1
  end
  for port in $argv
    if pkill -f "ssh.*-L $port:localhost:$port"
      echo "Stopped forwarding port $port"
    else
      echo "No forwarding on port $port"
    end
  end
end

function lip --description 'List active ssh port forwards'
  pgrep -af "ssh.*-L [0-9]+:localhost:[0-9]+"; or echo "No active forwards"
end
