# Per-tier models

Trained models for a stage × tier go in this folder. The AI workers see it as `/models`
(`compose.yaml`, `MODELS_DIR`). A file here does nothing until it is registered in
`shared/tier-profiles.json` under `models`:

```json
"models": {
  "p_pick": { "high": { "file": "p_pick_high.h5", "model_id": "ppick-cnn-v2" } },
  "locmag": { "extra_high": { "file": "locmag_xh.h5", "model_id": "locmag-v3" } },
  "phase_arrival": { "extra_high": { "entry": "pa_xh:run", "model_id": "pa-transformer-v1" } },
  "association": { "extra_high": { "entry": "assoc_xh:run", "model_id": "gamma-v1" } }
}
```

- `file` (Keras `.h5`): replaces the stage's CNN at that tier. It must keep the builtin model's
  input and output shape: P-Pick `(160, 3)` → probability; LocMag `(160, 3)` → 5 scaled values.
- `entry` (`module:function`, a `.py` file in this folder): replaces the stage's algorithm.
  The call contract per stage is in `docs/DESIGN.md` §5.4.
- When the file is missing the worker logs it and uses the builtin algorithm.
- Restart the AI workers after registering a model. Then set the tier's status with
  `/admin/catalog` (`preview` → `available` only after the benchmark in DESIGN §5.3).

Model files are not committed to git.
