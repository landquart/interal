-- Current documented candidate fields; preserve structural and archival payloads.
-- Group scopes in consumers by exact (model_id, lexeme_id), never by spelling.
-- A true conflict or mismatched binding/profile fails closed.
SELECT b.model_id,m.family,m.language,m.lexeme_id,m.id AS membership_id,
       m.sense_id,l.word,f.F_lower,f.F_upper,b.typed_frequency
FROM binding b
JOIN membership m ON m.id=b.membership_id
JOIN lexical_identity l ON l.id=m.lexeme_id AND l.language=m.language
JOIN ipm_lexeme f ON f.id=m.lexeme_id AND f.language=m.language AND f.word=l.word
JOIN model md ON md.id=b.model_id AND md.family=m.family AND md.language=m.language
WHERE abs(b.F_lower-f.F_lower)<=1e-10 AND abs(b.F_upper-f.F_upper)<=1e-10
  AND b.typed_frequency=CAST(json_extract(f.payload,'$.typed_frequency') AS INTEGER)
  AND (json_type(f.payload,'$.conflicts') IS NULL OR json_array_length(f.payload,'$.conflicts')=0)
ORDER BY b.model_id,m.lexeme_id,m.id;
