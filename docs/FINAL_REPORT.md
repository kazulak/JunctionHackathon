# Final report: quantum error correction on IQM Emerald

Tomasz Kazulak, 25 December 2026. Not peer reviewed.

This report covers the work done **after** Junction Quantum Hack 2026. The hackathon entry by team *gate_crushers* is frozen under its own tag ([PROVENANCE.md](../PROVENANCE.md)).

## Summary

1. **The hackathon circuit failed because of its design, and the design is fixed.** In June the stored information was lost within about three rounds. The current circuit still holds information after 13 rounds on the same qubits.
2. **A larger code helped, but less than predicted.** On a repetition code, going from distance 3 to 9 cut the error 14 to 24 times. The simulator predicted more than 100 times.
3. **One reason is that errors persist.** On this chip, a check that fires once is more likely to fire again for at least 10 to 14 rounds. The simulator had no such effect.
4. **A decoder can use this.** Estimating in every shot which qubits are temporarily bad cut the logical error by 13 % at distance 5 (4.6σ) and 21 % at distance 7 (3.2σ). This was measured on fresh shots, with pass and fail criteria fixed beforehand.

The physical cause of the persistent errors is not known. All results come from one device.

## 1. Setup

All runs used IQM Emerald, a superconducting processor. A *memory experiment* stores one logical bit, measures the error checks for a number of rounds, and then reads the bit out. A decoder uses the checks to correct it. The *logical error rate* (LER) is the fraction of shots in which the corrected bit is wrong; 0.5 means that the information is lost. "memory_z" and "memory_x" are the two bases in which the bit can be stored.

Two codes were used:

- a **distance-3 surface code**, which corrects any single error;
- a **repetition code** on 17 qubits (distance 9), which corrects only one type of error but shows how errors fall as a code grows.

From October to December 2026 the project ran 95,000 shots in 53.8 seconds of processor time ([job list](../baselines/post_hackathon/hardware_jobs.csv)). Predictions were archived before the main runs.

## 2. Fixing the circuit

In June one round took 7.6 µs, because the ancilla qubits were read out one after another and each reset added another measurement. Meanwhile the data qubits sat idle without protection. The current design has a 1.3 µs round. It makes three changes: no reset during the circuit [1], grouped readout, and dynamical decoupling (DD), which protects idle qubits with extra pulses.

Both designs were run on 12 October on the same qubits, within two minutes of each other:

| Design | Error per round, memory_z | memory_x |
| --- | ---: | ---: |
| June | lost by round 3 to 5 | lost by round 3 to 5 |
| Current, DD off | 0.078 ± 0.005 | 0.050 ± 0.003 |
| **Current** | **0.049 ± 0.002** | **0.038 ± 0.002** |

![Circuit designs and decoders](images/final_report.png)

*Left: the June design is close to random at round 3 and random at round 5; the current one is not. Right: only the memory-aware decoder improves clearly at distances 5 and 7. Bars are 68 % intervals (left) and ±1σ (right).*

Two later changes were tested on 25 December:

- **Reading the last ancillas together with the data qubits** halved the error after one round (0.054 → 0.026, 6.3σ). At nine rounds any gain was too small to see.
- **Resetting ancillas by feed-forward** made the error at nine rounds worse (0.30 → 0.35, 5.2σ).

## 3. A larger code helps less than predicted

The repetition code ran for 17 rounds, twice, on two different chains of qubits. Every increase in distance lowered the error.

| Drop in error per round from distance 3 to 9 | First run (Z / X) | Second run (Z / X) |
| --- | ---: | ---: |
| **Hardware** | **18 / 14** | **21 / 24** |
| Simulator with calibration data | about 200 (predicted), 301 / 414 (recomputed) | 120 / 224 |
| Model with temporarily bad qubits | 36 / 36 | 28 / 29 |

The large ratios are uncertain, because very few shots fail at distance 9. The conclusion does not depend on their exact size.

**The simulator treats errors as independent, and on the chip they are not.** The figure below shows how strongly two detections of the same check are related, against the number of rounds between them. In the simulator the relation ends after two rounds. On hardware it lasts at least 10 to 14. It also appears in every surface-code run of five or more rounds since October.

![Persistent errors](../baselines/post_hackathon/hw_20261225_fresh/error_memory/error_memory.png)

*Second repetition-code run, memory_z. The orange model has better error rates but no bad states; the green one lets qubits go bad for several rounds.*

Better error rates alone did not close the gap. A model in which qubits can go bad for several rounds came much closer and described unseen shots best in both runs. It is still incomplete: its memory fades faster than the hardware's.

**Resetting the ancillas removed only 21 ± 4 % of this memory.** Most of it is therefore not an ancilla simply left in state 1. Leakage out of the two qubit states would fit, but the data contain only 0 and 1 and cannot show it. The reset also adds errors of its own, so this comparison is not a clean one.

## 4. A decoder that uses the memory

The new decoder estimates, for every shot, which qubits were probably bad and when. The standard matching decoder then trusts those qubits less. It never sees the logical outcomes, and each half of the shots is decoded with rates fitted to the other half.

It was developed on the first run. It was then tested unchanged on a new job, after the criteria had been published in this repository:

| LER, 17 rounds, 6000 fresh shots | Distance 3 | Distance 5 | Distance 7 | Distance 9 |
| --- | ---: | ---: | ---: | ---: |
| Current decoder | 0.1063 | 0.0360 | 0.0136 | 0.0053 |
| Same decoder, refitted rates | 0.0971 | 0.0350 | 0.0132 | 0.0058 |
| **Memory-aware decoder** | 0.0955 | **0.0313** | **0.0108** | 0.0025 |
| Control: estimates from another shot | 0.0996 | 0.0363 | 0.0139 | 0.0055 |

- **It passed.** The main criterion was an improvement of at least 3σ at distance 5; the result was 4.6σ.
- **The gain comes from knowing the individual shot.** With another shot's estimates it disappears at distances 5 and 7.
- **It also beats refitted rates**, by 11 % at distance 5 (4.0σ) and 18 % at distance 7 (2.8σ).
- **At distance 3** nearly all of the gain comes from the refitted rates. **At distance 9** there are too few failures (15 against 32) for a firm statement.

## 5. Predictions against results

| Prediction, archived before the run | Result | |
| --- | --- | --- |
| October 4: error per round 0.039 (Z), 0.059 (X) | 0.033, 0.040 | Z close, X too high |
| October 12: DD does not matter for Z and halves the error for X | Error without DD 62 ± 15 % (Z) and 52 ± 15 % (X) higher | wrong for Z |
| Feed-forward reset is worse by 0.06 at nine rounds | 0.055 ± 0.010 | right |
| Merged readout makes no difference (main model); up to 0.025 better if waiting counts as idle time | 0.028 ± 0.004 better after one round | main model wrong, variant right |
| Repetition code improves about 200 times | 14 to 18 times | wrong |
| New decoder: 20 % better at distance 5 (10–30 %) | 13 % | right, low end |
| Reset lowers the memory by 28 % | 21 ± 4 % | right direction, smaller |

The simulator was useful for ranking designs, but it was unreliable for the size of effects. Its failures led to the most interesting result.

An audit also found errors in the project's own numbers. Examples are idle noise that grew with the square of the number of rounds, and decoders chosen on the same shots they were scored on. They are listed with their corrections in [ERRATA.md](../ERRATA.md).

## 6. Limits

- **One device.** Both repetition-code runs were on the same day, and their chains share 8 of 17 qubits.
- **Repetition code only.** The new decoder has not been tested on a surface code. Nothing here shows that a larger surface code would beat distance 3 on this chip.
- **Rates fitted to the same run.** Whether rates from an earlier run would work is untested.
- **Unknown cause.** "Bad state" is a statistical description, not an identified physical process.
- **No claim of novelty.** Only a short literature search was made.

## 7. Related work and next step

Selected pages of these papers were read, not the full texts. Google Quantum AI reports errors that persist for about 10 to 15 rounds on its own chips, traces them to a higher excited state and suppresses them with a different circuit [2]. Other work locates faulty qubits and bursts from error-correction data [3], adds correlated errors to a fixed decoder model [4], or detects leakage with hidden Markov models in simulation [5].

The open question is how much a decoder can gain by inferring bad qubits in each shot, on other devices and against the strongest existing decoders. Public data from Google could test this without new hardware time. It should be a separate project and start with a systematic literature review.

## 8. Reproducing the results

The raw shots of all October and December runs are in [`baselines/post_hackathon`](../baselines/post_hackathon/), and the index is in [baselines/README.md](../baselines/README.md). No hardware access is needed to decode the fresh shots again or to redraw the first figure:

```bash
python scripts/decode_with_memory.py baselines/post_hackathon/hw_20261225_fresh/none --output results/memory_aware
python scripts/plot_final_report.py
```

The challenge baseline came from Niklas Steinmann (Fraunhofer FOKUS) and the organizers; see [NOTICE](../NOTICE). The code, analysis and text of the later work were prepared with Claude (Anthropic) under the author's direction. No one outside the project has reviewed them.

## References

1. G. P. Gehér et al., *To reset, or not to reset—that is the question*, [arXiv:2408.00758](https://arxiv.org/abs/2408.00758).
2. A. Eickbusch et al., *Resolving and Suppressing Temporally Correlated Noise in Quantum Error Correction*, [arXiv:2611.21578](https://arxiv.org/abs/2611.21578).
3. S. Baral, *Quantum chip seismology: Locating and classifying correlated errors from error-correction syndromes*, [arXiv:2612.09243](https://arxiv.org/abs/2612.09243).
4. Z. Schwartzman-Nowik et al., *Discovering correlated error mechanisms: data-driven augmentation of detector error models improving decoding*, [arXiv:2611.06605](https://arxiv.org/abs/2611.06605).
5. B. M. Varbanov et al., *Leakage detection for a transmon-based surface code*, [arXiv:2002.07119](https://arxiv.org/abs/2002.07119).
