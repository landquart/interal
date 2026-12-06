# Stage 6.4.3 reviewed historical anchor replay

Development-only delta from dbeb90a. 89 new exact scope bindings, 30 additional models. 6.4.2 decisions and 56,650 existing source-specific IPM rows unchanged. Two sequential reviewed deltas, with exact family, lexeme, sense, source identity and documentary provenance. No global representative certification.

Run the `probe_*` scripts with the source-lock inputs specified by their CLI, then `make_route_delta.py`, `apply_route_delta.py`, `make_second_delta.py`, `apply_second_delta.py` in order. The second stage requires the exact first-stage output. Both apply scripts use the existing `propagate_confirmed_suffix_models.py` and `model_frequency_proof_gate.py` from the repository. See the receipt for input and output SHA-256. Do not use the published delta on any other base. The supplement `editorial-erratum.json` corrects a live source URL for magnification without altering the immutable delta.

Second-stage replay byte-identical; 265 existing local tests passed. 2030 admitted scopes and 39 owner model requests remain. No production change.
