# Project GENESIS

**Intelligence from birth.** An independent, simulation-only research project by Lakshay Goel exploring how adaptive behavior develops through experience in designed environments.

GENESIS starts with seeded initial conditions and explicit developmental rules. The initial design uses no pretrained weights, human training datasets or language inputs. The initial conditions and update rules are researcher-specified priors.

## Day 0 status

The research framing and literature notes are recorded. The Python prototype and its tests check implementation behavior. Experiment 001 is proposed. See the [evidence register](research/findings/README.md) for the status of project claims.

## Run locally

Use Python 3.10 or later. The prototype uses the standard library.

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
| [Experiment 001](experiments/protocols/001.md) | Proposed controls, metrics and decision rule |
| [Journal](journal/2026-12-07.md) | Dated progress and decisions |
| [Maintenance](CONTRIBUTING.md) | Evidence and publication workflow |
