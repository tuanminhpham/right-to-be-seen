#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Additional offline endpoint. Does ego have fresh information at a fixed decision time?"""

import argparse
import json
from pathlib import Path

from analyze import ingest, local_control
from run import ARMS, CASES, POLICIES, write


def fresh_at(events, deadline=-1500, ttl=500, mask=False):
    # Sampled, received and recent enough AT deadline, not merely at reception.
    return int(
        any(
            i == 0
            and (k in ("road_rx", "local") or (not mask and k == "beacon_rx"))
            and deadline - ttl <= s <= t <= deadline
            for k, i, s, t in events
        )
    )


def audit(root):
    rows = []
    for path in sorted(root.iterdir()):
        if not path.is_dir() or not path.name.isdigit():
            continue
        sc = json.loads((path / "scene.json").read_text())
        controls = {
            "main": None,
            "clear40": local_control(path, sc, 40, True),
            "range75": local_control(path, sc, 75, False),
        }
        for case in CASES:
            for rule in POLICIES:
                ev = {a: ingest(path, case, rule, a)[0] for a in ARMS}
                for v, loc in controls.items():
                    r = dict(seed=sc["seed"], case=case, policy=rule, variant=v)
                    for arm in ARMS:
                        events = (
                            ev[arm]
                            if loc is None
                            else [e for e in ev[arm] if e[0] != "local"] + loc
                        )
                        r[arm + "_no_fresh_1500"] = 1 - fresh_at(events)
                    rows.append(r)
    write(root / "freshness.csv", rows)
    out = []
    for v in ("main", "clear40", "range75"):
        for case in CASES:
            for rule in POLICIES:
                ls = [r for r in rows if (r["case"], r["policy"], r["variant"]) == (case, rule, v)]
                out.append(
                    dict(
                        variant=v,
                        case=case,
                        policy=rule,
                        n=len(ls),
                        **{
                            a + "_no_fresh_1500_n": sum(r[a + "_no_fresh_1500"] for r in ls)
                            for a in ARMS
                        },
                    )
                )
    write(root / "freshness-summary.csv", out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    audit(p.parse_args().root)
