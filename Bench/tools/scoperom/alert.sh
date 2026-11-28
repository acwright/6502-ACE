#!/bin/zsh
# alert.sh "message" ackfile [quiet]: say the message every 30 s until ackfile exists; gives up after 8 hours.
# Started by watch.py on a leg's first alert (SCOPEROM.md, *The watcher*). With "quiet", prints instead of speaking.
msg=$1
ack=$2
quiet=${3:-}
end=$(( $(date +%s) + 8*3600 ))
while [ ! -f "$ack" ] && [ $(date +%s) -lt $end ]; do
  if [ -n "$quiet" ]; then
    echo "ALERT: $msg"
  else
    caffeinate -u -t 6 & sleep 2      # wake the display first: its speakers carry the voice
    say "$msg"
  fi
  for i in {1..28}; do [ -f "$ack" ] && exit 0; sleep 1; done
done
