#!/bin/bash
# run.sh <tool> [--record]   tool = argent | maestro | appium | detox | e2e
# Fresh-installs Ice Cubes, then times only the tool's own test command.
# Daemons each tool normally keeps warm (Argent tool-server, Appium server,
# agent-device daemon) are assumed running; their startup is not timed.
# Prints: RESULT <tool> <pass|FAIL> <seconds>
cd "$(dirname "$0")"; source ./env.sh
tool=$1; record=$2
mkdir -p results/logs recordings/raw
log="results/logs/$tool-$(date +%H%M%S).log"
./reset-app.sh; sleep 2
now() { python3 -c 'import time; print(time.time())'; }
if [ "$record" = "--record" ]; then
  rm -f "recordings/raw/$tool.mov"
  xcrun simctl io "$UDID" recordVideo --codec h264 --force "recordings/raw/$tool.mov" 2>"recordings/raw/$tool.rec.log" &
  rec=$!
  # the recorder announces its first frame; that instant is the video's t=0
  until grep -q "Recording started" "recordings/raw/$tool.rec.log" 2>/dev/null; do sleep 0.05; done
  rec_start=$(now); sleep 1
fi
start=$(now)
case $tool in
  argent)  (cd argent  && argent e2e run icecubes-theme --platform ios --device "$UDID") >"$log" 2>&1 ;;
  maestro) "$HOME/.maestro/bin/maestro" --device "$UDID" test maestro/icecubes-theme.yaml >"$log" 2>&1 ;;
  appium)  (cd appium  && node icecubes-theme.test.mjs) >"$log" 2>&1 ;;
  detox)   (cd detox   && npx detox test -c ios.sim --reuse) >"$log" 2>&1 ;;
  e2e)     (cd e2e-com && npx e2e run) >"$log" 2>&1 ;;
  *) echo "unknown tool $tool"; exit 2 ;;
esac
rc=$?; end=$(now)
secs=$(python3 -c "print(f'{$end-$start:.1f}')")
if [ -n "$rec" ]; then sleep 1.5; kill -INT $rec; wait $rec 2>/dev/null; echo "$tool $secs $rc $(python3 -c "print(f'{$start-$rec_start:.3f}')")" > "recordings/raw/$tool.meta"; fi
[ $rc -eq 0 ] && st=pass || st=FAIL
echo "RESULT $tool $st $secs"
echo "$(date +%FT%T),$tool,$st,$secs,$log" >> results/timings.csv
