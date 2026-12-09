# Stage 6.4.3: reproduce the complete German and Russian approved web sources

Building on the independent English replay D129, recover the original
deWaC and ruWaC archives, respecting each source's original encoding and
language-specific admission rules. Neither run changes the methodology,
lexeme memberships, frequency points or the production index.

- deWaC: verify all 14,793,403 original rows. Rebuild all 208,732 approved
  ranks and every six-decimal IPM, byte for byte, using denominator
  1,146,309,487. Also retain read-only named-form upper envelopes for six German
  candidate/anchor spelling inventories. A raw aggregate is not an
  exact lexeme or sense allocation, and an absent spelling is not an
  unconditional frequency zero.
- ruWaC: verify all 493,246 original lines and preserve original source POS
  labels. Soft-hyphen normalization, published POS eligibility and exact
  integer denominators reproduce both archived output files byte for byte:
  approved min100 (162,487 rows) and unthresholded cleaned (358,070 rows).
  The full source match does not turn a POS bucket into a sense frequency.

Two runs of each source produce identical receipts. Overall V181
documentary tally stays 505 out of 551; none of the seven open German
entries is admitted automatically by a frequency result.
