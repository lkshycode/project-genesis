# Findings register

## 2026-12-07 · Phase 0 exploratory pilot

The existing Phase 0 pilot used seed 17, 128 units, two connection degrees (12 and 64), and four plasticity/rewiring conditions per degree. All eight runs reached 480 ticks. Each rewiring-enabled run replaced 160 contacts. Final energy was lower in the developing condition than in the frozen condition at both degrees on this seed. Some degree-12 controls reached the energy ceiling, limiting comparisons.

A fresh run on Windows with Python 3.12.10 and NumPy 2.2.6 reproduced all eight trace files and the manifest byte for byte. The [manifest](../../phase0/first_run/manifest.json) records the source and trace hashes. The [Phase 0 README](../../phase0/README.md) describes the conditions, commands and endpoints. One seed per condition provides no estimate of variation across initializations. A behavioral benefit would require multiple seeds and a separate evaluation.

## Proposed work

[Experiment 002](../../experiments/protocols/002.md) will test stimulus-specific retention. The standard-library smoke test verifies software behavior.

For each completed experiment, record the protocol revision, commit SHA, seeds, environment, raw output location, analysis, uncertainty and limitations. Include null and adverse outcomes.

## 2026-12-08 · Experiment 003, dense-network replication

The primary comparison asked whether developmental history had a larger effect on short-term intake when a dense network could change connection weights than when it could replace contact partners. Intake gain after the shift was adjusted for gain in a matched sham trial. The original exploratory estimate was +0.00002601 intake per tick across 16 seeds. On 64 independent seeds the estimate was +0.00000729 (paired 95% interval −0.00000486 to +0.00002202). The estimate was positive for 33 of 64 seeds. The prespecified positive replication criterion was unmet. A small benefit or disadvantage remains compatible with these data.

All 8,192 evaluation probes completed. Within the 1,024 developmental runs, seed 202 in the degree-64 stable habitat exhausted its energy at tick 455 with both mechanisms enabled. Its endpoint was retained by design. Both arms in the primary contrast completed development for all seeds. Frozen-control matched histories produced identical outcomes. An independent reduction of raw rows reproduced the primary estimate and interval. Exact replay and reproducibility metadata are recorded in the [manifest](../../experiments/results/003/manifest.json). The independent unit of analysis was the birth seed. The result concerns a 40-tick response to one isolated shift. [Protocol and command](../../experiments/protocols/003.md) · [Raw probes](../../experiments/results/003/trials.csv) · [All paired estimates](../../experiments/results/003/summary.csv)
