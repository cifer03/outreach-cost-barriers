#!/usr/bin/env bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
root="$(dirname "$here")"
case "$PWD/" in "$root/"*) echo 'Run from a separate private data directory.' >&2; exit 1;; esac
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$root"
if [[ ! -e src ]]; then ln -s "$root" src; fi
[[ "$PWD/src" -ef "$root" ]] || { echo "Existing src does not point to the study code" >&2; exit 1; }
mkdir -p out review
if [[ "${1:-full}" == full ]]; then
  for key in HRS KHP SHARE CNperson CNhh MX; do
    python "$root/prepare_outreach.py" "$key"
    python "$here/stability_new.py" "$key" 3
  done
  python "$here/paired_new.py"
  python "$here/scenarios.py"
  python "$here/values.py"
elif [[ "$1" != summary ]]; then echo 'Choose full or summary' >&2; exit 1; fi
for step in summarize inference audit art; do python "$here/$step.py"; done
