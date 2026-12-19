#!/usr/bin/env bash
# SPDX-License-Identifier: MPL-2.0
# Each invocation keeps previous results intact.
set -eo pipefail
cd "$(dirname "$0")/.."
mode=${1:-verify}
case "$mode" in
    verify)
        python3 -B -m unittest discover -v -s tools
        python3 -B tools/reproduce.py
        exit 0
        ;;
    smoke|full|demo) ;;
    *) echo "Usage: bash scripts/run.sh [verify|smoke|full|demo]" >&2; exit 2 ;;
esac
if [[ "${RTBS_USE_SYSTEM:-0}" != 1 ]]; then
    source scripts/env.sh
fi
: "${VEINS_HOME:?Set VEINS_HOME to the built Veins source tree}"
command -v opp_makemake >/dev/null || { echo 'OMNeT++ is missing from PATH' >&2; exit 1; }
bash omnet/build.sh
if [[ "$mode" == demo ]]; then
    python3 -B tools/verify_demo.py ../../demo/data/edge.csv
    exit 0
fi
python3 -B -m unittest discover -v -s sumo
mkdir -p runs
dest=$(mktemp -d "runs/$mode.XXXXXXXX")
echo "Output: $PWD/$dest"
{
    python3 --version
    sumo --version
    opp_run -v
    g++ --version
    git rev-parse HEAD 2>/dev/null || true
} > "$dest/versions.txt" 2>&1
if [[ "$mode" == smoke ]]; then
    python3 -B tools/run.py --out "$dest" --start 101 --count 1
    python3 -B tools/reproduce.py --smoke "$dest"
else
    python3 -B tools/run.py --out "$dest" --start 101 --count 30 --workers "${WORKERS:-3}"
    python3 -B tools/analyze.py "$dest"
    python3 -B tools/phase.py "$dest"
    python3 -B tools/paired.py "$dest"
    python3 -B tools/freshness.py "$dest"
    python3 -B tools/reproduce.py --compare "$dest"
fi
echo "Results: $PWD/$dest"
