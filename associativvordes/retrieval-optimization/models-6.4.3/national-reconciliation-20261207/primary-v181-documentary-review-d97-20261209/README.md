# Experimental comparison of state and one stade reading (D97)

The confirmed archived *state* reading here means a condition or set of circumstances, not a country or the verb “declare.” The locked archive connects exact membership 11137 to the Latin *status* model. This receipt retains its payload hash rather than assigning membership by spelling.

A conservative review selects **107 occurrences in 107 separate BNC documents**. Each original XML token is an exact lowercase noun with the meaning “condition,” verified by the surrounding phrase (e.g. condition of mind or health, or physical condition). Two disjoint legacy/XML controls and an independent reviewer confirm the document IDs and token locations. The four complete raw spelling contributors reproduce the approved BNC row when their IPMs are rounded separately and summed; rounding a single aggregate introduces a one-millionth difference. The **1.116955 IPM** lower bound is not a point estimate or a frequency for other *state* senses.

Using only this source for the positive floor and preserving the same locked weights, the eligible *state* condition reading has **F ≥ 4.380376411416482**. The D94 upper bound on the exact chief-town *stade* key is **F ≤ 3.105208566549666** under the same fixed source configuration. The lower bound is strictly greater than the upper bound. **If that exact *stade* key were admitted to the Latin *status* model, it could not become that model's most frequent representative.** This is a proof about one conditional comparison. The competing Dutch route remains open, *stade* is not included or excluded by this result, and neither the model's representative nor any top-five set is certified.

Two output files were byte-identical (proof SHA-256 642623c3511f5df9da633bf33cff5800b4db6005ef897e016666c6a5d9c663b8); the independently reviewed 107-locus selection SHA-256 was d2e201bed7a07e96856866a5f6f806415edc379f900b35bd4dd9facefedd1514. No canonical scope, stored frequency or ranking was altered. Documentary queue: **499 of 551**, 52 open.

Reproduce:
1. `python -B approved-state.py --code FROZEN_STAGE643_ENGINE --registry FROZEN_REGISTRY_SQLITE --context-bounds D94_BOUNDS_JSON --source-lock LOCK --source-root LIST_DIR --output STATE_ANCHORS_JSON`
2. `python -B replay_state.py --raw LOCKED_BNC_INPUTS --code FROZEN_STAGE643_ENGINE --source-lock LOCK --source-root LIST_DIR --sensitivity STATE_ANCHORS_JSON --manifest state-manifest.json --output OUT_JSON`
