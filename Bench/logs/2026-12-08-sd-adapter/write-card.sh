#!/bin/sh
# Writes the ACE SD Adapter test image (cffs, 256 disks; DISK 1 holds file set B) to the
# 4 GB SDHC card in the USB reader, clears the card's last 1 MB (its backup GPT), reads
# everything back and compares. Run with sudo. Stops before writing if the disk isn't the card.
set -e
DISK=disk51
IMG=/private/tmp/claude-501/s/127354898923/scratchpad/card/card.img
WANT_BYTES=3965190144
WANT_SHA=af2d77ab970fa3a5d468a8faa09516fc2b9f864220867f6b602feb3e9bcea672

info=$(diskutil info $DISK)
echo "$info" | grep -q "($WANT_BYTES Bytes)" || { echo "STOP: $DISK is not the 4 GB card"; exit 1; }
echo "$info" | grep -q 'Removable Media: *Removable' || { echo "STOP: $DISK is not removable"; exit 1; }
echo "$info" | grep -q 'Device Location: *External' || { echo "STOP: $DISK is not external"; exit 1; }
[ "$(shasum -a 256 $IMG | cut -d' ' -f1)" = "$WANT_SHA" ] || { echo "STOP: the image changed"; exit 1; }

diskutil unmountDisk force /dev/$DISK
sleep 2
# macOS's FSKit FAT driver can keep the unmounted partition's device open, and then the
# whole disk is "Resource busy". Stop only that driver, and only its instance on this card.
holders=$(lsof -t /dev/${DISK}* /dev/r${DISK}* 2>/dev/null | sort -u)
if [ -n "$holders" ]; then
  echo "still open after the unmount:"
  lsof /dev/${DISK}* /dev/r${DISK}* 2>/dev/null
  for p in $holders; do
    name=$(ps -o comm= -p $p)
    case "$name" in
      *com.apple.fskit.msdos*) echo "stopping the FAT driver's instance for this card, PID $p"; kill $p ;;
      *) echo "STOP: held by $name (PID $p); nothing written"; exit 1 ;;
    esac
  done
  sleep 2
  if [ -n "$(lsof -t /dev/${DISK}* /dev/r${DISK}* 2>/dev/null)" ]; then echo "STOP: still held; nothing written"; exit 1; fi
fi
echo "writing 256 MB..."
dd if=$IMG of=/dev/r$DISK bs=1m
echo "clearing the last 1 MB..."
dd if=/dev/zero of=/dev/r$DISK bs=512 seek=7742464 count=2048
sync

echo "reading back..."
got=$(dd if=/dev/r$DISK bs=1m count=256 2>/dev/null | shasum -a 256 | cut -d' ' -f1)
tail_nonzero=$(dd if=/dev/r$DISK bs=512 skip=7742464 count=2048 2>/dev/null | tr -d '\000' | wc -c | tr -d ' ')
diskutil eject /dev/$DISK || true

if [ "$got" = "$WANT_SHA" ] && [ "$tail_nonzero" = "0" ]; then
  echo "PASS: 256 MB read back identical ($got), last 1 MB zero"
else
  echo "FAIL: read back $got, want $WANT_SHA; non-zero bytes in the last 1 MB: $tail_nonzero"
  exit 1
fi
