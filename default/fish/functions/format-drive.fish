# Format an entire drive for a single partition using exFAT
# (port of default/bash/fns/drives)

function format-drive --description 'Format an entire drive for a single exFAT partition'
  if test (count $argv) -ne 2
    echo "Usage: format-drive <device> <name>"
    echo "Example: format-drive /dev/sda 'My Stuff'"
    echo
    echo "Available drives:"
    lsblk -d -o NAME -n | awk '{print "/dev/"$1}'
  else if not test -b "$argv[1]"
    echo "Error: $argv[1] is not a block device."
    return 1
  else
    echo "WARNING: This will completely erase all data on $argv[1] and label it '$argv[2]'."
    read -l -P "Are you sure you want to continue? (y/N): " confirm

    if string match -qr '^[Yy]$' -- $confirm
      sudo wipefs -a "$argv[1]"; or begin; echo "Error: failed to wipe $argv[1]."; return 1; end
      sudo dd if=/dev/zero of="$argv[1]" bs=1M count=100 status=progress; or begin; echo "Error: failed to zero $argv[1]."; return 1; end
      sudo parted -s "$argv[1]" mklabel gpt mkpart primary 1MiB 100% set 1 msftdata on; or begin; echo "Error: failed to partition $argv[1]."; return 1; end

      if string match -q '*[0-9]' -- "$argv[1]"
        set partition "$argv[1]p1"
      else
        set partition "$argv[1]1"
      end
      sudo partprobe "$argv[1]" 2>/dev/null
      sudo udevadm settle 2>/dev/null

      if sudo mkfs.exfat -n "$argv[2]" "$partition"
        echo "Drive $argv[1] formatted as exFAT and labeled '$argv[2]'."
      else
        echo "Error: failed to format $partition as exFAT."
        return 1
      end
    end
  end
end
