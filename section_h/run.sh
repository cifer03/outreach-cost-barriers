#!/usr/bin/env bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
root="$(dirname "$here")"
case "$PWD/" in "$root/"*) echo 'Run from a separate private data directory.' >&2; exit 1;; esac
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$root"
mode="${1:-full}"
keys=(HRS KHP SHARE CNperson CNhh MX)
if [[ "$mode" == full || "$mode" == prepared ]]; then
  if [[ ! -e src ]]; then ln -s "$root" src; fi
  [[ "$PWD/src" -ef "$root" ]] || { echo "Existing src does not point to the study code" >&2; exit 1; }
  mkdir -p out review
  if [[ "$mode" == full ]]; then
    python "$root/prepare_outreach.py" "${keys[@]}"
  fi
  python "$here/history.py"
  python "$here/scenarios.py"
  python "$here/values.py"
  for key in "${keys[@]}"; do
    python "$here/stability_new.py" "$key" 3
  done
  python "$here/paired_new.py"
elif [[ "$mode" != summary ]]; then
  echo 'Choose full, prepared or summary' >&2; exit 1
fi
for name in paired scenarios values cutoff reclass_parts history_parts "${keys[@]/#/refit_}"; do
  [[ -s "out/$name.csv" ]] || { echo "Missing out/$name.csv. Restore the complete private CSV set or run full." >&2; exit 1; }
done
for step in summarize inference audit art; do python "$here/$step.py"; done
