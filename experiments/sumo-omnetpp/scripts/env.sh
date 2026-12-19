# SPDX-License-Identifier: MPL-2.0
# Source from Bash. Upstream OMNeT++ setenv accesses optional variables.
_rtbs_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export RTBS_PREFIX="${RTBS_PREFIX:-$_rtbs_dir/.local}"
export OMNETPP_ROOT="$RTBS_PREFIX/omnetpp-6.1.0"
export VEINS_HOME="$RTBS_PREFIX/veins-5.3.1"
if [[ ! -f "$OMNETPP_ROOT/setenv" ]]; then
    echo "Run bash scripts/install.sh first." >&2
    return 1
fi
if [[ "${__omnetpp_root_dir:-}" != "$OMNETPP_ROOT" ]]; then
    case "$-" in
        *u*) set +u; source "$OMNETPP_ROOT/setenv" -q; set -u ;;
        *) source "$OMNETPP_ROOT/setenv" -q ;;
    esac
fi
export PATH="$RTBS_PREFIX/venv/bin:$VEINS_HOME/bin:$PATH"
export LD_LIBRARY_PATH="$VEINS_HOME/src:$OMNETPP_ROOT/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
unset _rtbs_dir
