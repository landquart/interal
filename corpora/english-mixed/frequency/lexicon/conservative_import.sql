-- Conservative positive attestation only; caller retains independent contextual QA.
SELECT h.word AS lemma, h.upos, h.source_line
FROM exact_headwords h
JOIN ambiguity a USING(word)
WHERE a.upos_count=1
AND NOT EXISTS (
   SELECT 1 FROM entries e
   WHERE e.word=h.word AND (
      (','||e.class||',') LIKE '%,proper,%'
      OR       (','||e.class||',') LIKE '%,short,%'
      OR       (','||e.class||',') LIKE '%,short_sense,%'
      OR       (','||e.class||',') LIKE '%,redirect,%'
      OR       (','||e.class||',') LIKE '%,auxiliary_usage,%'
      OR       (','||e.class||',') LIKE '%,unmapped_pos,%'
      OR       (','||e.class||',') LIKE '%,form,%'
      OR       (','||e.class||',') LIKE '%,alternate,%'
      OR       (','||e.class||',') LIKE '%,misspelling,%')
)
ORDER BY h.word,h.upos;
