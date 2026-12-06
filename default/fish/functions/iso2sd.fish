# Write iso file to sd card (port of default/bash/fns/drives)

function iso2sd --description 'Write an iso file to an SD card'
  if test (count $argv) -lt 1
    echo "Usage: iso2sd <input_file> [output_device]"
    echo "Example: iso2sd ~/Downloads/ubuntu-25.04-desktop-amd64.iso /dev/sda"
    return 1
  end

  set -l iso "$argv[1]"
  set -l drive "$argv[2]"

  if test -z "$drive"
    set -l available_sds (lsblk -dpno NAME | string match -r '/dev/sd.*')

    if test -z "$available_sds"
      echo "No SD drives found and no drive specified"
      return 1
    end

    set drive (omarchy-drive-select $available_sds)

    if test -z "$drive"
      echo "No drive selected"
      return 1
    end
  end

  sudo dd bs=4M status=progress oflag=sync if="$iso" of="$drive"
  sudo eject "$drive"
end
