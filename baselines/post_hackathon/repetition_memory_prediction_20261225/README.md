# Predictions: memory-aware decoder and ancilla reset on fresh repetition-code shots

- Provenance: **Post-hackathon development (not part of the submission)**
- Written on 2026-12-25, before the job was submitted. The decoder (`qec_pipeline/decoders/memory_aware.py`) is not changed between this file and the test.

## Job

Distance-9 repetition code, 17 rounds, both bases, without and with feed-forward ancilla reset, 4 × 3000 shots in one job (about 6 s of QPU time, at most about 10):

```bash
python scripts/sweep_rounds.py configs/hw_repetition_d9_iqm.yaml --rounds 17 17 1 --set backend.shots=3000 \
    --variant none:code.mid_circuit_reset=none --variant feedforward:code.mid_circuit_reset=feedforward
```

## 1. Decoder (circuits without reset, `scripts/decode_with_memory.py`, cross-fitted on the new shots)

| | Prediction | Counts as failed if |
| --- | --- | --- |
| **Main test:** LER at distance 5, memory-aware against current | 20 % lower (10–30 %) | less than 3σ better |
| LER at distance 7, memory-aware against current | 23 % lower (5–40 %) | not better |
| Distances 5 and 7, control with estimates of another shot | not better than current | better by more than 2σ |

Distance 9 will have too few failures for a firm statement (about 34 of 6000 with the current decoder, 22 with the new one).

## 2. Ancilla reset (`scripts/analyze_error_memory.py --compare`)

Quantity: covariance of one check's detections three or more rounds apart, now 36 x 10⁻⁴ without reset.

- If only the ancillas' 0/1 state carried the memory that reset can clear, the fitted model gives that part about 28 %: the covariance should fall to about 26 x 10⁻⁴. The surface code showed a drop of 27 %. **This is the prediction.**
- A drop of more than half would mean that most of the "bad states" are cleared by a reset, which speaks against leakage.
- No drop would mean that the state of the ancilla plays no role.

**Note added on 2026-12-25 after 13:00 UTC, before the job was submitted.** Emerald was recalibrated at 05:16 UTC. With that calibration the job runs on another chain (QB3, 4, 10, 18–21, 29, 37, 43–45, 49–53; 8 of the 17 qubits of the first run). The covariance depends on the qubits, so the values 36 and 26 x 10⁻⁴ no longer apply. What counts is the **relative drop** between the two circuits of the new job: 28 % predicted, with "more than half" and "none" read as above. The decoder and the criteria of section 1 are unchanged. The LER is not expected to equal the December values.

A prediction that comes true does not prove leakage; it only excludes causes that a reset would clear.
