# Project GENESIS

**Intelligence from birth.** An independent, simulation-only research project by Lakshay Goel exploring how adaptive behavior develops through experience in designed environments.

GENESIS starts with seeded initial conditions and explicit developmental rules. The initial design uses no pretrained weights, human training datasets or language inputs. The initial conditions and update rules are researcher-specified priors.

## Research status

Phase 0 is a completed, reproducible single-seed pilot of a simulated organism. In a separate rate-network experiment, stimulus-specific responses survived an activity reset across 30 paired seeds. See the [evidence register](research/findings/README.md) for the controls, effect sizes and saturation measurements.

The dense-network intake comparison was inconclusive on 64 fresh seeds. The [replication protocol and command](experiments/protocols/003.md) and [results](experiments/results/003/summary.csv) are available locally.

In the rate-network twin experiment, opposite training histories produced opposite post-reset probe preferences in 40 of 64 initially identical adaptive pairs. Fixed and balanced-exposure controls produced zero such reversals. [Twin protocol and command](experiments/protocols/004.md) · [Paired outcomes](experiments/results/004/pairs.csv)

When four of eight familiar inputs were replaced with previously undriven inputs, the twins retained 50.7% of their exact-pattern preference effect. A smaller preference was detectable with just one familiar input. [Partial-pattern results](experiments/results/005/summary.csv)

## Run locally

For the embodied simulator, controls and reference outputs, follow the [Phase 0 instructions](phase0/README.md). The smaller fixed-topology smoke test below uses the standard library and Python 3.10 or later.

```sh
python -m unittest discover -s tests -v
python -m genesis.simulation --seed 7
python -m genesis.simulation --seed 7 --fixed
```

The CLI reports a synthetic smoke run. With the same seed, the adaptive and fixed modes share the initial network and stimulus schedule. The smoke run checks wiring and produces diagnostic metrics.

## Research record

| Location | Contents |
| --- | --- |
| [Research framing](research/README.md) | Questions, hypotheses and scope |
| [Literature](research/literature/README.md) | Published precedents and limits |
| [Phase 0 pilot](phase0/README.md) | Completed single-seed run with four controls at each of two connectivity settings |
| [Retention protocol](experiments/protocols/002.md) | Completed experiment, controls, reproduction command and decision rule |
| [Journal](journal/2026-12-07.md) | Dated progress and decisions |
| [Maintenance](CONTRIBUTING.md) | Evidence and publication workflow |
