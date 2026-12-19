#!/usr/bin/env bash
# SPDX-License-Identifier: MPL-2.0
# Run from a fresh checkout. No system simulator or external prefix is used.
set -euo pipefail
cd "$(dirname "$0")/../../.."
unset RTBS_PREFIX RTBS_USE_SYSTEM

echo '== Original timing demo =='
python3 -B -m unittest discover -v -s demo/tests
(
    tmp=$(mktemp -d)
    trap 'rm -rf -- "$tmp"' EXIT
    mkdir "$tmp/demo"
    cp -R demo/__init__.py demo/src "$tmp/demo/"
    (
        cd "$tmp"
        python3 -B -m demo.src.replay
        python3 -B -m demo.src.edge_replay
        python3 -B -m demo.src.build_card
    )
    for output in data/trace.csv data/summary.csv data/edge.csv data/edge-summary.csv index.html; do
        cmp "demo/$output" "$tmp/demo/$output"
    done
)
echo 'PASS 4 demo CSVs and index.html match byte for byte.'

cd experiments/sumo-omnetpp
echo '== Archived S1 events and reference tables =='
sha256sum -c SHA256SUMS
bash scripts/run.sh verify
echo '== Build SUMO environment, OMNeT++, Veins and S1 =='
bash scripts/install.sh
echo '== Smoke test and demo compatibility =='
bash scripts/run.sh smoke
bash scripts/run.sh demo
echo '== Fresh S1 simulations and comparison =='
bash scripts/run.sh full
