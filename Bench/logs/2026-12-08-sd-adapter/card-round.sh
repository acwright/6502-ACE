#!/bin/sh
# The SanDisk 16 GB card's trip through the Mac for K33's cffs checks. Run with sudo.
#  1. Reads the card's first 256 MB (the BIOS's 256 disks) into back.img, twice, and checks the reads agree.
#  2. Copies it to new.img and adds file set B (B0-B4) on DISK 1 there with cffs.
#  3. Writes new.img's 256 MB to the card and reads it back to compare.
# Finds the card by its size; writes nothing to any other disk.
set -e
OUT=/private/tmp/claude-501/s/127354898923/scratchpad/card
CFFS=/Users/acwright/Developer/NodeJS/cffs/dist/cli.js
SETB=/private/tmp/claude-501/s/127354898923/scratchpad/k33B
WANT_BYTES=15931539456        # 31,116,288 sectors (the adapter's IDENTIFY gives 15,193 whole 1 MB disks of them)
ME=${SUDO_USER:-$(whoami)}

DISK=""
for d in $(diskutil list external physical | awk '/^\/dev\/disk/{print $1}'); do
  info=$(diskutil info $d)
  echo "$d: $(echo "$info" | grep 'Disk Size' | sed 's/ *Disk Size: *//')"
  if echo "$info" | grep -q "($WANT_BYTES Bytes)" && echo "$info" | grep -q 'Removable Media: *Removable' \
     && echo "$info" | grep -q 'Device Location: *External'; then
    DISK=${d#/dev/}
  fi
done
[ -n "$DISK" ] || { echo "STOP: no removable external disk of $WANT_BYTES bytes; nothing read or written"; exit 1; }
echo "the card is $DISK"

diskutil unmountDisk force /dev/$DISK >/dev/null 2>&1 || true
sleep 2
if [ -n "$(lsof -t /dev/${DISK}* /dev/r${DISK}* 2>/dev/null)" ]; then
  echo "STOP: something holds the card open:"; lsof /dev/${DISK}* /dev/r${DISK}* 2>/dev/null; exit 1
fi

echo "1. reading 256 MB, twice..."
dd if=/dev/r$DISK of=$OUT/back.img bs=1m count=256
a=$(shasum -a 256 $OUT/back.img | cut -d' ' -f1)
b=$(dd if=/dev/r$DISK bs=1m count=256 2>/dev/null | shasum -a 256 | cut -d' ' -f1)
[ "$a" = "$b" ] || { echo "FAIL: the two reads differ ($a, $b); nothing written"; exit 1; }
echo "PASS 1: two reads agree ($a)"

echo "2. adding file set B on DISK 1 with cffs..."
cp $OUT/back.img $OUT/new.img
for i in 0 1 2 3 4; do node $CFFS add $OUT/new.img $SETB/B$i.bin --name B$i --disk 1; done
node $CFFS list $OUT/new.img --disk 1
want=$(shasum -a 256 $OUT/new.img | cut -d' ' -f1)

echo "3. writing 256 MB and reading it back..."
dd if=$OUT/new.img of=/dev/r$DISK bs=1m
sync
got=$(dd if=/dev/r$DISK bs=1m count=256 2>/dev/null | shasum -a 256 | cut -d' ' -f1)
chown $ME $OUT/back.img $OUT/new.img
diskutil eject /dev/$DISK || true
if [ "$got" = "$want" ]; then echo "PASS 3: 256 MB read back identical ($got)"; else echo "FAIL 3: read back $got, want $want"; exit 1; fi
