#!/bin/bash
# Wait until the bot ends, or stalls while the game is in front. Prints the latest actions.
N=$(grep -n START bot.log | tail -1 | cut -d: -f1); Q=0
for i in $(seq 1 115); do
  tail -n +$N bot.log | grep -qE 'STOP|finished|Traceback' && break
  if [ $(( $(date +%s) - $(stat -c %Y bot.log) )) -gt ${1:-100} ] && SCREEN=$(python now.py "${TMP:-.}/hsr_now.jpg" 2>/dev/null) && [ "${SCREEN%% *}" != battle ]; then
    Q=$((Q+1)); [ $Q -gt ${2:-20} ] && { echo "NO ACTION WITH THE GAME IN FRONT: $SCREEN"; break; }
  else Q=0; fi
  sleep 5
done
date +%T; tail -n 30 bot.log | cut -c1-160; ls -t shots | head -3
