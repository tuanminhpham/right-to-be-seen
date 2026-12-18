# Paired information timing demo

[Project overview](../README.md) · [Method and assumptions](../docs/methodology.md) · [Interactive HTML file](index.html)

The demo compares information arrival with a personal location signal **off** and **on**. It uses three synthetic tracks labelled A, B and C. Each track appears in six possible starting orders. The 18 matched examples per condition share the same scripted assumptions.

## View the demo offline

1. Save [index.html](index.html) using **Download raw file** on GitHub, or open the copy in a local checkout.
2. Open the file in a browser. The page starts in Vietnamese. Use **English** or **Tiếng Việt** to switch language without changing the selection.
3. Select a test condition and a lead target. Compare the two scheduling rules in the chart.
4. Select a rule and a starting order to inspect individual arrival times. Changing the order only affects the detail table.

The page embeds the rows from [data/edge.csv](data/edge.csv). It needs no network connection, Python installation or separate CSV download. Changing a control filters precomputed results. Rebuild the page to display changes to the simulation.

## Read the chart

The crossing takes place at time zero. An arrival time of −1500 ms means the report arrived 1500 ms before the crossing. **Lead** is the time remaining until the crossing. A lead equal to the target meets it. A shorter lead counts as a miss.

The chart gives total misses for each policy with the signal off and on. Each filled square represents one miss. Square positions do not identify tracks. The paired count shows how many examples meet the target only when the signal is on. Under this model, adding the signal cannot make the first report arrive later.

| Condition in the interface | CSV identifier | Change to the roadside path |
| --- | --- | --- |
| Reference | `reference` | All processing slots and transmissions available |
| Busy edge processor | `edge_busy` | Six processing slots unavailable |
| Roadside packet loss | `link_loss` | Transmissions during a seven-slot window lost |
| Busy edge and packet loss | `both` | Both disturbances occur |
| Early control before visibility | `early_control` | Both disturbances occur before the first sample |

**Cyclic** rotates through eligible tracks. **Longest waiting first** selects previously unserved tracks first, then the track that has waited longest since its previous selection. Neither rule knows whether the personal signal is active. Both receive the same service slots in each condition.

### Worked example

Choose **Busy edge processor**, starting order **ABC** and track **C**. Under cyclic selection the first roadside sample for C waits 400 ms in the queue and arrives at −1300 ms. Under longest waiting first it waits 300 ms and arrives at −1500 ms. With the signal off, the latter meets a 1500 ms target exactly. Neither meets an 1800 ms target. With the signal on, the separate path provides 1950 ms of lead in both runs.

See [paired records](data/edge.csv) for individual values and [the summary](data/edge-summary.csv) for the full set of counts.

## Regenerate the files

Run these commands **from the repository root** with Python 3.9 or later. They overwrite the generated CSV and HTML files. The inputs are fixed in the Python modules, so no download or random seed is needed.

```sh
python3 -B -m demo.src.replay
python3 -B -m demo.src.edge_replay
python3 -B -m demo.src.build_card
```

| Module | Output | Rows excluding the header |
| --- | --- | ---: |
| [replay.py](src/replay.py) | [trace.csv](data/trace.csv) | 126 |
| [replay.py](src/replay.py) | [summary.csv](data/summary.csv) | 7 |
| [edge_replay.py](src/edge_replay.py) | [edge.csv](data/edge.csv) | 180 |
| [edge_replay.py](src/edge_replay.py) | [edge-summary.csv](data/edge-summary.csv) | 40 |
| [build_card.py](src/build_card.py) | [index.html](index.html) | 180 embedded pairs |

The first experiment has seven conditions. The second adds a processing queue and uses five conditions. Only the second feeds the interactive page. Their reference timings differ.

To change the interface, edit [card.template.html](src/card.template.html) and run the builder. Editing the generated page directly will leave it inconsistent with its source.

## Run all 12 tests

From the repository root, run the following commands to test the demo and check for changes in the regenerated outputs.

```sh
python3 -B -m unittest discover -s demo/tests -v
git diff --exit-code -- demo/data demo/index.html
```

In a clean checkout with unchanged inputs, the tests should report `Ran 12 tests` and `OK`. The Git command should produce no differences.

| Suite | Checks | Coverage |
| --- | ---: | --- |
| [test_replay.py](tests/test_replay.py) | 6 | Timing, matching, service budgets, disruption effects, per-pair regressions and CSV consistency |
| [test_edge_replay.py](tests/test_edge_replay.py) | 5 | Queue ordering, capacity, hand-checked values, control, thresholds and exports |
| [test_card.py](tests/test_card.py) | 1 | Generated HTML matches the template and data, contains both language labels and has no external HTTP links |

These tests check the internal consistency of an AI-generated illustration. Independent evaluation of real perception software would require validated observations and a separate protocol.
