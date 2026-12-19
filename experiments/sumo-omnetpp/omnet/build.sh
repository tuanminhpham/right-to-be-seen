#!/usr/bin/env bash
# SPDX-License-Identifier: MPL-2.0
set -euo pipefail
cd "$(dirname "$0")"
: "${VEINS_HOME:?Set VEINS_HOME to the Veins 5.3.1 source tree}"
opp_makemake -f -o rtbs -I"$VEINS_HOME/src" -L"$VEINS_HOME/src" -lveins
make MODE=release -j"${JOBS:-2}"
