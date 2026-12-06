# Compression (port of default/bash/fns/compression)

function compress --description 'Tar-gzip a directory'
  set -l d (string trim --right --chars=/ -- "$argv[1]")
  tar -czf "$d.tar.gz" "$d"
end
