# Fresh-shot test: memory-aware decoder and ancilla reset

- Provenance: **Post-hackathon development (not part of the submission)**
- IQM Emerald, 2026-12-25 13:13 UTC, one job (`01a2ad56-11ce-7061-9e2d-ac99008ae7d2`), 4 × 3000 shots, 10.8 s of QPU time
- Distance-9 repetition code, 17 rounds, both bases, without and with feed-forward ancilla reset. Calibration of the same day; 8 of the 17 qubits were also in the run the decoder was developed on.
- Predictions and criteria were merged before the job: [`../repetition_memory_prediction_20261225`](../repetition_memory_prediction_20261225/). The decoder was not changed.

## 1. The decoder works on fresh shots

Circuits without reset, both bases, 6000 shots. Each half is decoded with rates fitted to the other half; logical outcomes are never used for fitting.

| Decoder | LER d = 3 | d = 5 | d = 7 | d = 9 (failures) |
| --- | ---: | ---: | ---: | ---: |
| Current (calibration rates) | 0.1063 | 0.0360 | 0.0136 | 0.0053 (32) |
| Refitted rates | 0.0971 | 0.0350 | 0.0132 | 0.0058 (35) |
| **Memory-aware** | 0.0955 | **0.0313** | **0.0108** | 0.0025 (15) |
| Control: estimates of another shot | 0.0996 | 0.0363 | 0.0139 | 0.0055 (33) |
| Memory-aware against current | −10 %, 8.7σ | −13 %, 4.6σ | −21 %, 3.2σ | −53 %, 2.9σ |
| Memory-aware against refitted | −2 %, 1.4σ | −11 %, 4.0σ | −18 %, 2.8σ | −57 %, 3.7σ |

| Prediction | Result | Verdict |
| --- | --- | --- |
| Distance 5: 20 % lower (10–30 %), fails below 3σ | 13 % lower, 4.6σ | passed, at the low end |
| Distance 7: 23 % lower (5–40 %) | 21 % lower, 3.2σ | passed |
| Control not better than current at distances 5 and 7 | 1 % and 2 % worse | passed |

- The gain at distance 5 is smaller than on the shots the model was developed on (20 %), as is common for a first estimate.
- At distance 3 the gain comes from the refitted rates, not from memory.
- Distance 9 was declared too rare for a firm statement in advance, and 15 against 32 failures is still few. It points the same way.

## 2. Resets shorten the memory only a little

| | Without reset | Feed-forward reset |
| --- | ---: | ---: |
| Covariance of a check's detections 3+ rounds apart, x 10⁻⁴ | 33.3 ± 1.0 | 26.4 ± 0.9 |
| LER d = 3 / d = 9, memory_z | 0.106 / 0.0057 | 0.172 / 0.0190 |
| LER d = 3 / d = 9, memory_x | 0.107 / 0.0050 | 0.164 / 0.0153 |

- The covariance falls by 21 ± 4 % (5.1σ). The prediction was 28 %, 2.0σ away: the direction is right, the size somewhat smaller.
- About four fifths of the memory survives a reset, so most of it is not an ancilla simply left in 1. This is compatible with leakage but does not prove it.
- Caution: the reset also adds errors (the LER is about 1.5 times higher at distance 3 and 3 times at distance 9) and changes which records a detector compares, so the two covariances are not a clean measurement of one quantity.

## 3. The earlier findings repeat on a new chain

- From distance 3 to 9 the error per round falls 21 and 24 times; the calibration-based model says 120 and 224 (few simulated failures at distance 9). The model with bad states says 28 and 29.
- That model again describes unseen shots best (log-likelihood gain 1707 over the model without bad states).
- It still misses part of the memory: 10–14 rounds apart the hardware covariance is about 25 x 10⁻⁴, the model's about 10 (memory_z). A slower-fading bad state is the obvious next improvement.

## Not shown

- Same device and same day as the first run. Other devices, the surface code and circuits with reset are untested.
- The cause of the bad states is unknown.
- The rates must be fitted to raw shots of the same run; whether older rates would do was not tested.

## Files

- `none/`, `feedforward/`: raw shots and results of the current decoder
- `memory_aware_decoder/`: `scripts/decode_with_memory.py`; `error_memory/`: `scripts/analyze_error_memory.py`
