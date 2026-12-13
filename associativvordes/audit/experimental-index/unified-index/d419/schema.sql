CREATE TABLE intake_detail(
 id TEXT PRIMARY KEY REFERENCES intake, reason TEXT NOT NULL, authority TEXT,
 previous_membership TEXT REFERENCES intake, head_binding TEXT, reading_tags TEXT NOT NULL,
 source_aliases TEXT NOT NULL, archive_group TEXT, identity_hash TEXT NOT NULL);
CREATE TABLE prior_hold(
 id TEXT REFERENCES intake, old_decision TEXT, old_status TEXT, decision_hash TEXT,
 PRIMARY KEY(id,old_decision));
CREATE TABLE intake_origin(
 id TEXT PRIMARY KEY REFERENCES intake, original_id TEXT REFERENCES history(id),
 no_automatic_transfer INTEGER CHECK(no_automatic_transfer IN (0,1)));
CREATE TABLE review_event(
 id TEXT PRIMARY KEY REFERENCES intake, status TEXT NOT NULL, reason TEXT,
 prior_status TEXT, prior_reason TEXT, event_hash TEXT NOT NULL, replay_hash TEXT NOT NULL);
CREATE TABLE evidence_target(
 evidence_id TEXT PRIMARY KEY REFERENCES witness, family TEXT NOT NULL REFERENCES family,
 language TEXT NOT NULL, source_word TEXT NOT NULL, pos TEXT, original_status TEXT,
 details TEXT NOT NULL CHECK(json_valid(details)));
CREATE TABLE reading_boundary(
 id TEXT PRIMARY KEY REFERENCES intake, original_id TEXT REFERENCES correction(target),
 admitted_reading TEXT NOT NULL, held_reading TEXT NOT NULL, owner_condition TEXT NOT NULL,
 CHECK(admitted_reading<>held_reading));
CREATE INDEX intake_by_head ON intake(head,lexeme,sense);
CREATE INDEX intake_by_word ON intake(word,language,family);
CREATE INDEX evidence_by_source ON evidence_target(source_word,language);
CREATE INDEX witness_by_evidence ON witness_link(evidence_id,id);

CREATE VIEW evidence_path AS
 SELECT i.family,i.language,i.word,i.pos,i.lexeme,i.sense,i.head,i.id,i.decision_id,w.evidence_id,
   e.source_word,e.pos source_pos,CASE WHEN i.word=e.source_word THEN 'same_label' ELSE 'different_label' END label_match,
   e.original_status,e.details,wit.kind,wit.source_file,wit.source_row,wit.file_hash,wit.row_hash,wit.record_hash
 FROM intake i JOIN witness_link w USING(id) JOIN evidence_target e USING(evidence_id)
 JOIN witness wit ON wit.id=e.evidence_id;

CREATE VIEW intake_path AS
 SELECT i.id,i.family,i.language,i.word,i.pos,i.lexeme,i.sense,i.head,i.source_loci,
   i.decision_id,r.status intake_status,r.recorded_gloss,d.reason intake_reason,
   d.previous_membership,d.source_aliases,d.reading_tags,o.original_id,h.family original_family,
   h.word original_label,h.gloss original_gloss,o.no_automatic_transfer,i.active,c.model,
   v.status review_status,v.reason review_reason,b.held_reading,
   CASE WHEN i.active THEN 'catalogue'
        WHEN b.id IS NOT NULL THEN 'split_reading'
        WHEN v.id IS NOT NULL THEN 'reviewed_outside'
        WHEN o.no_automatic_transfer=1 THEN 'separate_family_scope'
        ELSE 'intake_only' END disposition
 FROM intake i JOIN intake_record r USING(id) JOIN intake_detail d USING(id)
 LEFT JOIN intake_origin o USING(id) LEFT JOIN history h ON h.id=o.original_id
 LEFT JOIN entry c ON c.id=i.id LEFT JOIN review_event v ON v.id=i.id
 LEFT JOIN reading_boundary b ON b.id=i.id;

-- Each row preserves one identity. Eligibility stays in the source layer.
CREATE VIEW membership_register AS
 SELECT c.id,c.family,c.language,c.word,c.lexeme,c.sense,c.gloss,c.model,c.kind,
   'catalogue' disposition,1 active,i.head,i.decision_id intake_decision,o.decision_id owner_decision
 FROM catalogue c LEFT JOIN intake i USING(id) LEFT JOIN owner_link o ON o.target_id=c.id
 UNION ALL
 SELECT id,family,language,word,lexeme,sense,
   CASE WHEN json_type(recorded_gloss)='text' THEN json_extract(recorded_gloss,'$') ELSE recorded_gloss END,
   NULL,'experimental_intake',disposition,0,head,decision_id,NULL FROM intake_path WHERE active=0;

CREATE VIEW membership_coverage AS
 SELECT c.*,coalesce(x.outside,0) outside_catalogue,coalesce(x.with_review,0) reviewed_outside,
   coalesce(x.without_review,0) without_direct_review
 FROM coverage c LEFT JOIN (
   SELECT family,language,count(*) outside,count(review_status) with_review,
         count(*)-count(review_status) without_review
   FROM intake_path WHERE active=0 GROUP BY family,language
 ) x USING(family,language);
