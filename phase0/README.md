# Project GENESIS · Phase 0

Can a small recurrent nervous system change through its own activity and its body's sensory experience? This first experiment tests the mechanisms with one organism per run. The outcome measures are wiring turnover, weight change on retained contacts, activity, movement, and energy.

## Run locally on Windows

Open PowerShell in the folder containing `genesis.py`. These commands use a local Python 3.12 installation. Initial setup downloads one free dependency. Once NumPy is installed, experiments run offline on the CPU.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe genesis.py --seed 17 --steps 480 --degrees 12 64 --out replay
```

Each invocation requires a fresh destination. To repeat at a different seed or explore the sparse range, change the seed, output folder, and degree list (for example, `--degrees 8 16`). The packaged reference run is in `first_run`. To compare a replay on the same software stack:

```powershell
Get-ChildItem first_run -File | ForEach-Object {
    if ((Get-FileHash $_.FullName).Hash -ne (Get-FileHash (Join-Path replay $_.Name)).Hash) {
        throw "Replay differs in $($_.Name)"
    }
}
```

## From genome to behavior

| Biological inspiration | Computational abstraction |
|---|---|
| Developmental constraints on nervous-system wiring | A small parameter record sets neuron count, outgoing contact budget, leak, noise, learning rate, and remodeling gates. A seeded birth procedure instantiates all neurons and samples distinct non-self targets. The model starts after neuron formation. Cell division, gene expression, and tissue formation are outside Phase 0. |
| Endogenous activity and sensory feedback | Leaky, continuous signed neural states integrate recurrent input, Gaussian intrinsic drive, and three numeric measurements. Two sensors sample the local resource field on opposite sides of the body. A third senses internal energy. Each feeds two designated cells. |
| Embodied movement and metabolism | Four motor cells drive opposing movement on a one-dimensional periodic habitat. Available energy scales displacement. Local field strength supplies energy, while basal metabolism, activity, motion, and new contacts consume it. Energy is clipped to [0, 1]. Exhaustion ends the run. The resource field is renewable and static. |
| Activity-dependent synaptic efficacy | Each existing weight receives a bounded Oja-style update using the previous source state and current target state. This is unsupervised local plasticity. Experience includes self-generated activity as well as sensory input. |
| Activity-dependent pruning and sprouting | Every 24 ticks, if energy permits, eight sampled source cells each drop their least-used contact. Use is an exponentially smoothed absolute pre/post activity product. Each cell grows one weak contact to a randomly chosen available target. Growth changes partners within a fixed material budget. |

Network, intrinsic noise, remodeling, and initial position have separate seeded random streams. Each control at a given degree starts with identical wiring, weights, and position and receives the same sequence of intrinsic noise draws. Movement can subsequently change its sensory history. Degree 64 shares the degree-12 newborn contacts and their weights because both use the same ranked target pool. Recurrent current is scaled by the square root of the outgoing degree.

The organism receives three numbers and acts only through its motor cells. Habitat coordinates, condition names, and logs are available to the experimenter. The code contains no pretrained weights, text inputs, task rewards, datasets, network calls, or tool-use interface.

## First experiment

Seed 17, 128 neurons, 480 ticks. Degree 12 gives 1,536 directed contacts (9.45% of possible non-self edges). Degree 64 gives 8,192 (50.39%). All eight independent runs reached the time limit. Initial energy was 0.65.

| Condition | Weight updates | Contact replacement | Final energy, degree 12 | Final energy, degree 64 |
|---|---|---|---:|---:|
| Developing | On | On | 0.978136 | 0.418797 |
| Fixed topology | On | Off | 0.971717 | 0.434346 |
| Structure only | Off | On | 1.000000 | 0.469728 |
| Frozen | Off | Off | 1.000000 | 0.481018 |

Both remodeling conditions replaced 160 contacts at each degree. At degree 12, the fixed-topology condition changed weights by 0.07822 on average in absolute units while its partners stayed fixed. Frozen networks retained their birth weights throughout. Final energy was lower with both mechanisms enabled than in the frozen control at both degrees on this seed. Energy saturation limits comparisons at the upper bound. Establishing a behavioral benefit would require multiple seeds and a separate evaluation of the developed networks.

## Logs and verification

Each CSV row describes one completed tick. Position, energy, and mean absolute activity are post-step values. Displacement is signed travel before wrapping. Intake and cost are recorded before energy clipping. Pruned and grown are event counts for that tick. The manifest stores the genome, seed, runtime versions, source and trace hashes, and endpoint network hashes. Its weight-change statistic compares slots with the same starting and ending target, including a contact if it returned to its original target.

Verified with Python 3.12.10 and NumPy 2.2.6 on Windows. Six unit tests passed. A separate invocation reproduced the eight CSV files and manifest byte for byte. Tests cover topology bounds, endogenous activity, sensitivity of synapses to different sensory histories under matched noise, all four controls, energy accounting, low-energy growth gating, replay and seed sensitivity. Exact file hashes can vary across platforms or software versions.
