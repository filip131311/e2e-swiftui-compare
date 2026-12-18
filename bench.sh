#!/bin/bash
# bench.sh [rounds]  - interleaved rounds so drift hits every tool equally
cd "$(dirname "$0")"
for r in $(seq 1 "${1:-5}"); do for t in argent maestro appium detox e2e; do echo -n "round $r  "; ./run.sh $t; done; done
