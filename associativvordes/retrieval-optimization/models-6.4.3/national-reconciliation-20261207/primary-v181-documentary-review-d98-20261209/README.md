# Original BNC contributor preflight (D98)

D96 found verified original tokens whose membership in an approved frequency row could not be established. D97 found that the approved target table may sum form-level six-decimal IPMs. This preflight applies those checks before spending time on XML contexts.

One locked raw token-lookup pass checks **37 spellings**: residual English spellings covered by D90/D94, plus 11 controls from existing models. Twenty-four match the sum of individually rounded form counts. Eleven lack an approved row; that is not zero. Two (*fine*, *void*) disagree with the complete expected lookup under both rounding routes. Do not spend on context-to-frequency transfer for either without evidence of the original transformation. These are aggregate diagnostics only: per-form numerical agreement admits further targeted proof, not an assignment to an unreviewed meaning, all admissible occurrences, a model or a representative.

The raw table, pinned lookup, two documentary scope inputs and approved BNC source are checked by SHA-256. The repeated preflight output is identical (SHA-256 8ef691b2edadc307dbc1a51d8ba9fd45d5d13193e60a7635a91fc4317d34f9fa). No canonical or documentary counts change.

Reproduce with:
`python -B replay.py --raw LOCKED_BNC_INPUTS --approved APPROVED_BNC_JSON --d90 D90_SENSITIVITY_JSON --d94 D94_SPELLING_JSON --output OUT_JSON`
