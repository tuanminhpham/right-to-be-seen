#!/usr/bin/env bash
# SPDX-License-Identifier: MPL-2.0
# Build the pinned headless stack in a user-owned directory.
set -eo pipefail
cd "$(dirname "$0")/.."
export RTBS_PREFIX="${RTBS_PREFIX:-$PWD/.local}"
jobs="${JOBS:-4}"
if [[ $(uname -sm) != "Linux x86_64" ]]; then
    echo "The full build targets Linux x86_64. For offline analysis use python3 -B tools/reproduce.py." >&2
    exit 1
fi
if [[ $RTBS_PREFIX != /* || "$RTBS_PREFIX$PWD" == *[[:space:]]* ]]; then
    echo "Use absolute paths without spaces for the repository and RTBS_PREFIX." >&2
    exit 1
fi
for tool in gcc g++ bison flex m4 make pkg-config perl python3 curl tar sha256sum; do
    command -v "$tool" >/dev/null || { echo "Missing $tool. See the prerequisites in README.md." >&2; exit 1; }
done
mkdir -p "$RTBS_PREFIX/downloads"
install_source() {
    local dest="$RTBS_PREFIX/$1" archive="$RTBS_PREFIX/downloads/$1.tgz" url="$2" digest="$3"
    if [[ -e "$dest" ]]; then
        if [[ ! -f "$dest/.rtbs-source" || $(cat "$dest/.rtbs-source") != "$digest" ]]; then
            echo "Preserving existing directory $dest. Choose another RTBS_PREFIX." >&2
            exit 1
        fi
        return
    fi
    if [[ ! -f "$archive" ]]; then
        curl --fail --location --retry 3 --silent --show-error "$url" -o "$archive.part"
        printf '%s  %s\n' "$digest" "$archive.part" | sha256sum --check -
        mv "$archive.part" "$archive"
    fi
    printf '%s  %s\n' "$digest" "$archive" | sha256sum --check -
    local stage
    stage=$(mktemp -d "$RTBS_PREFIX/unpack.XXXXXXXX")
    tar -xzf "$archive" --no-same-owner --strip-components=1 -C "$stage"
    printf '%s\n' "$digest" > "$stage/.rtbs-source"
    mv "$stage" "$dest"
}
install_source omnetpp-6.1.0 \
    https://github.com/omnetpp/omnetpp/releases/download/omnetpp-6.1.0/omnetpp-6.1.0-core.tgz \
    ed1ba8297f4e5888ff5fe875d5054a9fc78eee50d280eed974f5ee2231d0061e
install_source veins-5.3.1 \
    https://codeload.github.com/sommer/veins/tar.gz/refs/tags/veins-5.3.1 \
    755e7cde15abcd09ee2eda183ca54ea37d389e9f134590e6eb7a9dda6629177a
if [[ ! -x "$RTBS_PREFIX/venv/bin/python3" ]]; then python3 -m venv "$RTBS_PREFIX/venv"; fi
"$RTBS_PREFIX/venv/bin/python3" -m pip install --disable-pip-version-check 'eclipse-sumo==1.22.0'
source scripts/env.sh
sumo --version
netconvert --version
(
    cd "$OMNETPP_ROOT"
    sed -Ei 's/^(PREFER_CLANG|PREFER_LLD|WITH_QTENV|WITH_OSG|WITH_SCAVE_PYTHON_BINDINGS|WITH_BACKTRACE|USE_CCACHE_PREFIX)=yes$/\1=no/' configure.user
    CFLAGS_RELEASE='-O0 -DNDEBUG=1 -ffp-contract=off' ./configure
    make MODE=release -j"$jobs"
)
(
    cd "$VEINS_HOME"
    ./configure
    make MODE=release -j"$jobs"
)
bash omnet/build.sh
echo "Built the S1 experiment. Run bash scripts/run.sh smoke"
