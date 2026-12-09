# Findings register

## 2026-12-07 · Phase 0 exploratory pilot

The existing Phase 0 pilot used seed 17, 128 units, two connection degrees (12 and 64), and four plasticity/rewiring conditions per degree. All eight runs reached 480 ticks. Each rewiring-enabled run replaced 160 contacts. Final energy was lower in the developing condition than in the frozen condition at both degrees on this seed. Some degree-12 controls reached the energy ceiling, limiting comparisons.

A fresh run on Windows with Python 3.12.10 and NumPy 2.2.6 reproduced all eight trace files and the manifest byte for byte. The [manifest](../../phase0/first_run/manifest.json) records the source and trace hashes. The [Phase 0 README](../../phase0/README.md) describes the conditions, commands and endpoints. One seed per condition provides no estimate of variation across initializations. A behavioral benefit would require multiple seeds and a separate evaluation.

## 2026-12-08 · Experiment 003, dense-network replication

The primary comparison asked whether developmental history had a larger effect on short-term intake when a dense network could change connection weights than when it could replace contact partners. Intake gain after the shift was adjusted for gain in a matched sham trial. The original exploratory estimate was +0.00002601 intake per tick across 16 seeds. On 64 independent seeds the estimate was +0.00000729 (paired 95% interval −0.00000486 to +0.00002202). The estimate was positive for 33 of 64 seeds. The prespecified positive replication criterion was unmet. A small benefit or disadvantage remains compatible with these data.

All 8,192 evaluation probes completed. Within the 1,024 developmental runs, seed 202 in the degree-64 stable habitat exhausted its energy at tick 455 with both mechanisms enabled. Its endpoint was retained by design. Both arms in the primary contrast completed development for all seeds. Frozen-control matched histories produced identical outcomes. An independent reduction of raw rows reproduced the primary estimate and interval. Exact replay and reproducibility metadata are recorded in the [manifest](../../experiments/results/003/manifest.json). The independent unit of analysis was the birth seed. The result concerns a 40-tick response to one isolated shift. [Protocol and command](../../experiments/protocols/003.md) · [Raw probes](../../experiments/results/003/trials.csv) · [All paired estimates](../../experiments/results/003/summary.csv)

## 2026-12-09 · Experiment 002, stimulus-specific retention

Across 30 paired seeds, each sparse 128-unit rate network received 20 exposures to one input pattern. After a 20-step washout, we reset activity to zero separately before each five-step familiar or novel probe. The table reports mean activity in the 112 units outside both input groups. For the balanced arm the two labels follow the matched seed assignment and each pattern was experienced ten times.

| Exposure and plasticity | Familiar-assigned probe | Novel-assigned probe | Difference |
|---|---:|---:|---:|
| One pattern, adaptive weights | 0.25396 | 0.22433 | +0.02963 |
| One pattern, fixed weights | 0.08203 | 0.08583 | −0.00380 |
| Both patterns equally, adaptive weights | 0.25346 | 0.26075 | −0.00729 |

The familiar-minus-novel difference increased by **0.03342** relative to the fixed-weight control (paired 95% bootstrap interval 0.02568–0.04162, positive in 28 of 30 seeds). It increased by **0.03691** relative to balanced exposure (0.03009–0.04388, positive in 30 of 30). Both lower bounds exceeded zero under the decision rule committed at `868c983`. The result supports a stimulus-specific trace in the weights under this particular co-activity update rule. The experiment measured network response only.

Washout alone left substantial activity. The one-pattern adaptive arm ended washout at mean activity 0.873, and 67.25% of unit-steps reached the activity ceiling during washout. On average 40.24% of its final weights reached their cap. The explicit reset removed residual activity before probing. Ceiling effects and general amplification limit how broadly the result transfers. All seeds completed with finite, bounded states and weights. Python 3.12.10 reproduced the four output files byte for byte in a separate run. [Protocol and command](../../experiments/protocols/002.md) · [Probe records](../../experiments/results/002/probes.csv) · [Seed contrasts](../../experiments/results/002/seed_effects.csv) · [Stage diagnostics](../../experiments/results/002/diagnostics.csv) · [Manifest](../../experiments/results/002/manifest.json)

## Experiment 004 · Do opposite experiences reverse twin preferences?

Each of 64 new seeds supplied identical copies of a 128-unit network. One adaptive twin received A for 20 steps, the other received B. After washout and an independent activity reset for each probe, we measured the first five steps of activity in the 112 units outside both input groups. A preference means a higher mean response to one probe. A strict reversal requires both twins to prefer their own training pattern. The analysis and decision rules were fixed in commit `48074fb`.

| Histories of each matched pair | Strict aligned reversals | Both preferred A | Both preferred B | Mean shift toward assigned pattern |
|---|---:|---:|---:|---:|
| Opposite single-pattern exposure, adaptive weights | 40/64 | 12 | 12 | +0.03817 |
| Opposite single-pattern exposure, fixed weights | 0/64 | 30 | 34 | 0 |
| Equal A/B exposure, opposite final channels, adaptive weights | 0/64 | 29 | 35 | −0.00063 |

All adaptive pairs shifted in the assigned direction. The mean adaptive shift exceeded the balanced control by 0.03880 on the unit activity scale (paired 95% bootstrap interval 0.03508–0.04252). The fixed twins had exactly matching traces. The adaptive strict reversal rate was 62.5% (95% Wilson interval 50.25%–73.33%), narrowly clearing the prespecified majority criterion. No ties or opposite-to-training reversals occurred. All seeds completed. There was substantial saturation: an average of 38.37% of the adaptive twins' weights reached their ceiling. The effect demonstrates that exposure can change which input evokes the larger response under this rule. Behavioral use of that difference remains untested.

All 16 repository tests passed. A second invocation reproduced all four result files byte for byte. The two signed preferences for every seed and arm were reconstructed independently from the probe records. [Protocol and command](../../experiments/protocols/004.md) · [Per-pair outcomes](../../experiments/results/004/pairs.csv) · [Probe traces](../../experiments/results/004/probes.csv) · [Manifest](../../experiments/results/004/manifest.json)

## Experiment 005 · How much of the familiar input is necessary?

Across 64 fresh wiring seeds (288–351), each probe drove exactly eight units. We replaced zero to eight trained-group inputs with previously undriven inputs, balancing inclusion of every cell across rotations. Both twins received the same probes after separate activity resets. The readout excluded all 24 candidate input cells. Scores measure the shift toward the assigned training pattern after subtracting the balanced-exposure control. The protocol and analysis were committed at `a2ed91b` before collecting outcomes.

| Familiar inputs retained | Mean preference effect | Interval adjusted across eight overlap levels |
|---:|---:|---:|
| 1 of 8 | +0.00528 | +0.00478 to +0.00578 |
| 2 of 8 | +0.01054 | +0.00950 to +0.01156 |
| 4 of 8 | +0.02090 | +0.01881 to +0.02304 |
| 6 of 8 | +0.03111 | +0.02799 to +0.03447 |
| 8 of 8 | +0.04120 | +0.03698 to +0.04583 |

The primary four-input contrast passed its prespecified test (unadjusted paired 95% interval +0.01944 to +0.02237). Its estimate was 50.7% of the exact-pattern estimate. All eight nonzero levels had positive multiplicity-adjusted lower bounds. At zero overlap both alternatives used the identical C pattern, so their within-copy difference was exactly zero by design. The graded curve is compatible with contributions from individual trained inputs. Detecting sensitivity to combinations would require matching individual exposure while varying which inputs occur together.

Fixed twins matched exactly on every probe. All seeds completed, with an average 35.9% of final weights at the cap in the single-pattern adaptive arm. All 18 repository tests passed. A separate run reproduced all five files byte for byte. All 1,728 arm-by-seed overlap contrasts were independently rebuilt from 44,160 mask-level responses. [Protocol and reproduction command](../../experiments/protocols/005.md) · [All overlap levels](../../experiments/results/005/summary.csv) · [Probe records](../../experiments/results/005/probes.csv) · [Manifest](../../experiments/results/005/manifest.json)
