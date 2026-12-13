CREATE TABLE formation_record(
 census_id TEXT,slot INTEGER,original_status TEXT,whole_status TEXT,whole_model TEXT,
 original_model TEXT,conditional_model TEXT,alt_of TEXT,form_of TEXT,slot_hash TEXT NOT NULL,
 PRIMARY KEY(census_id,slot),FOREIGN KEY(census_id,slot) REFERENCES national(census_id,slot)) WITHOUT ROWID;
CREATE TABLE formation_proof(
 census_id TEXT,slot INTEGER,ordinal INTEGER,documented_model TEXT,method TEXT,
 explicit_coordinates INTEGER CHECK(explicit_coordinates IN (0,1)),proof_hash TEXT NOT NULL,
 PRIMARY KEY(census_id,slot,ordinal),FOREIGN KEY(census_id,slot) REFERENCES formation_record) WITHOUT ROWID;
CREATE TABLE formation_anchor(
 census_id TEXT,slot INTEGER,pointer TEXT,membership TEXT REFERENCES entry,recorded_model TEXT,
 first_component TEXT,membership_hash TEXT NOT NULL,
 PRIMARY KEY(census_id,slot,pointer),FOREIGN KEY(census_id,slot) REFERENCES formation_record) WITHOUT ROWID;
CREATE TABLE earlier_evidence(
 census_id TEXT,slot INTEGER,pointer TEXT,source_table TEXT,source_key TEXT,source_model TEXT,
 classification TEXT,record_hash TEXT NOT NULL,
 PRIMARY KEY(census_id,slot,pointer),FOREIGN KEY(census_id,slot) REFERENCES formation_record) WITHOUT ROWID;
CREATE TABLE formation_route(
 census_id TEXT,slot INTEGER,field TEXT,source_table TEXT,source_id TEXT,method TEXT,reason TEXT,
 record_hash TEXT NOT NULL,
 PRIMARY KEY(census_id,slot,field),FOREIGN KEY(census_id,slot) REFERENCES formation_record) WITHOUT ROWID;
CREATE TABLE scope_overlay(
 census_id TEXT,slot INTEGER,disposition TEXT,formation TEXT,analysis TEXT,overlay_hash TEXT NOT NULL,
 PRIMARY KEY(census_id,slot),FOREIGN KEY(census_id,slot) REFERENCES formation_record) WITHOUT ROWID;
CREATE TABLE overlay_reference(
 census_id TEXT,slot INTEGER,ordinal INTEGER,url TEXT,locator TEXT,
 PRIMARY KEY(census_id,slot,ordinal),FOREIGN KEY(census_id,slot) REFERENCES scope_overlay) WITHOUT ROWID;

CREATE INDEX anchor_membership ON formation_anchor(membership);
CREATE VIEW anchor_path AS
 SELECT n.family,n.language,n.reference,n.status,n.model scope_model,a.census_id,a.slot,a.pointer,
   a.membership,a.recorded_model,a.first_component,a.membership_hash,e.model current_model,e.word,
   e.lexeme,e.sense,e.gloss,coalesce(m.canonical,a.recorded_model) resolved_model
 FROM formation_anchor a JOIN national n USING(census_id,slot)
 JOIN entry e ON e.id=a.membership LEFT JOIN model_alias m ON m.alias=a.recorded_model;

-- Do not join the four independent one-to-many relations to one another.
CREATE VIEW formation_history AS
 SELECT n.*,r.original_status,r.original_model,r.conditional_model,r.whole_status,r.whole_model,
   r.alt_of,r.form_of,r.slot_hash,o.disposition,o.formation,o.analysis,o.overlay_hash,
   (SELECT count(*) FROM formation_proof p WHERE p.census_id=n.census_id AND p.slot=n.slot) proofs,
   (SELECT count(*) FROM formation_anchor a WHERE a.census_id=n.census_id AND a.slot=n.slot) anchor_links,
   (SELECT count(*) FROM earlier_evidence e WHERE e.census_id=n.census_id AND e.slot=n.slot) earlier_links,
   (SELECT count(*) FROM formation_route t WHERE t.census_id=n.census_id AND t.slot=n.slot) routes
 FROM national_dictionary n JOIN formation_record r USING(census_id,slot)
 LEFT JOIN scope_overlay o USING(census_id,slot);

CREATE VIEW hold_path AS
 SELECT n.census_id,n.slot,n.family,n.language,n.word,n.pos,n.glosses,n.source_line,n.sense_offset,
    e.source_table,e.source_key,e.source_model,e.classification,e.record_hash,e.pointer
 FROM national_dictionary n JOIN earlier_evidence e USING(census_id,slot)
 WHERE n.status='prior_exact_scope_hold' AND
  (e.pointer LIKE '/holds/%' OR e.pointer LIKE '/v156_exact_prior_holds/%' OR e.pointer LIKE '/v157_exact_prior_holds/%')
 UNION ALL
 SELECT n.census_id,n.slot,n.family,n.language,n.word,n.pos,n.glosses,n.source_line,n.sense_offset,
    t.source_table,t.source_id,NULL,n.status,t.record_hash,'/'||t.field
 FROM national_dictionary n JOIN formation_route t USING(census_id,slot)
 WHERE n.status='prior_exact_scope_hold' AND t.field='v158_review_id';
