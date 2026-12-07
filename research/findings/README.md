# Findings register

## 2026-12-07 · Phase 0 exploratory pilot

The existing Phase 0 pilot used seed 17, 128 units, two connection degrees (12 and 64), and four plasticity/rewiring conditions per degree. All eight runs reached 480 ticks. Each rewiring-enabled run replaced 160 contacts. Final energy was lower in the developing condition than in the frozen condition at both degrees on this seed. Some degree-12 controls reached the energy ceiling, limiting comparisons.

A fresh run on Windows with Python 3.12.10 and NumPy 2.2.6 reproduced all eight trace files and the manifest byte for byte. The [manifest](../../phase0/first_run/manifest.json) records the source and trace hashes. The [Phase 0 README](../../phase0/README.md) describes the conditions, commands and endpoints. One seed per condition provides no estimate of variation across initializations. A behavioral benefit would require multiple seeds and a separate evaluation.

## Proposed work

[Experiment 002](../../experiments/protocols/002.md) will test stimulus-specific retention. The standard-library smoke test verifies software behavior.

For each completed experiment, record the protocol revision, commit SHA, seeds, environment, raw output location, analysis, uncertainty and limitations. Include null and adverse outcomes.
