#!/bin/bash
# rec.sh '<yaml step>'  -> records one step into the open Argent recording
source "$(dirname "$0")/../env.sh"
argent run e2e-add-step --name icecubes-theme --project_root "$ROOT/argent" --udid "$UDID" --step "$1" "${@:2}" 2>&1
