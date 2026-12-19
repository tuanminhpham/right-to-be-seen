# What the scripted timing experiments can show

[Project overview](../README.md) · [Run the demo](../demo/README.md)

The project asks whether people who share a street benefit equally from cooperative perception. The first implementation isolates a smaller question. For the same scripted crossing, how much earlier does information arrive if the person also sends a location signal?

The [SUMO and OMNeT++ pilot](../experiments/sumo-omnetpp/) extends this example with mobility traces, a shared 802.11p channel and freshness checks. The assumptions and results below describe the original scripted demo.

## Common assumptions

Time is measured in milliseconds before a reference crossing at zero. The model steps through 50 slots from −5000 to −100. External sources first observe tracks A and B at −2300 and C at −2000. These are fixed inputs, with no motion solver or camera model.

The onboard observation normally arrives at −800. A roadside transmitter sends a report for one eligible track per slot, with a transmission delay of 100 ms. A separate personal beacon sends a report every eligible slot with a delay of 50 ms. The beacon consumes no roadside capacity.

Each paired observation has the same onboard and roadside inputs. The off case uses the earlier of those two sources. The on case adds the beacon. Every delivered observation is assumed correct and usable. This means the lead with a beacon is always at least as large as the lead without one.

## Experiment A — Message timing

[Source](../demo/src/replay.py) · [Paired data](../demo/data/trace.csv) · [Summary](../demo/data/summary.csv)

The first model tests an intact configuration, a roadside outage, a beacon outage, simultaneous outages, an early outage, loss of both external paths throughout the replay and a clear view. The late outage blocks send slots from −2300 to −1700 inclusive. The early outage occurs before any external observation. The clear-view case moves onboard observation to the first external observation time.

| Question | How to read the CSV |
| --- | --- |
| How large is the timing gap? | `h1_gap_ms` is the lead with the beacon minus the lead without it under cyclic scheduling. |
| Does disruption change the gap? | `h2_gap_change_ms` compares the gap with its matched intact reference. The clear-view case has its own reference. |
| Does changing the scheduler help every pair? | `h3_off_ms` and `h3_on_ms` are the change in lead from cyclic to longest waiting first. Negative values indicate a later arrival. |

Both scheduling rules send 23 roadside reports. They cannot see beacon state or delivery feedback. The alternative policy prioritises never-served tracks and then time since the last transmission, resolving ties in cyclic order. The per-condition check `h3_no_pair_worse` passes only if no individual lead decreases in either arm. In the summary, harm is lost lead in milliseconds, including zero when the case improves. With 18 observations the nearest-rank 95th percentile equals the maximum.

**Why the gap alone is insufficient.** The clear-view case and the loss of both external paths each give zero gap. Mean lead is 2200 ms for clear view and 800 ms for complete external loss. Under the roadside outage, the alternative policy leaves mean lead unchanged with the beacon off, yet four pairs lose up to 200 ms. Inspect both absolute values and individual changes.

## Experiment B — Edge processing

[Source](../demo/src/edge_replay.py) · [Paired data](../demo/data/edge.csv) · [Summary](../demo/data/edge-summary.csv)

The interactive demo adds a first-in, first-out processing queue. A policy selects a track **before** the sample enters the queue. A single worker takes 100 ms per sample when available. The busy condition removes six service opportunities, starting at −2200 and spaced 200 ms apart. The number of completed jobs falls from 23 to 17 by time zero. Pending samples wait in the queue.

The worker sends each completed job immediately. Loss depends on its send time. A seven-slot outage can drop fewer than seven packets when no job finishes in some slots. The early control shifts both disturbances before the first observation. The beacon remains unaffected in this experiment.

The first roadside report received before zero determines the recorded sample, queue wait and arrival. The job and loss counts refer to a whole run and repeat for its three tracks. A lead shorter than 1000, 1500, 1800 or 2000 ms counts as a miss for that target. The thresholds are illustrative. None represents a stopping-distance calculation or a safety standard.

## Limits of the scripted demo and proposed next tests

The two experiments use synthetic inputs and dependent examples. No data come from road users, deployed vehicles or commercial perception systems. The model omits sensor errors, stale observations, shared-channel contention and the effect of incorrect messages on fusion. It cannot establish that real vehicles systematically detect one group later.

Future tests could use community-selected cases with occlusions and negative controls. A suitable evaluation would include missed tracks, false reports, uncertainty and the effects of changing the receiver. A proposed improvement should reduce late observations for people without a signal while protecting other road users under a matched resource budget.
