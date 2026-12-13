CREATE TABLE et_record(
 id TEXT PRIMARY KEY REFERENCES history(id),original_spelling TEXT,lemma_candidate TEXT,canonical_id TEXT,
 lemma_id TEXT,identity_status TEXT,lookup_forms TEXT,original_pos TEXT,original_gloss TEXT,sense_status TEXT,
 family_label TEXT,archived_model TEXT,correspondence_id TEXT,correspondence_form TEXT,correspondence_status TEXT,
 decision_id TEXT,working_decision TEXT,reason TEXT,correction_status TEXT,exclusion_class TEXT,
 original_status TEXT,source_status TEXT,locator TEXT) WITHOUT ROWID;
CREATE TABLE et_chain(
 id TEXT PRIMARY KEY REFERENCES et_record,ordinal INTEGER,evidence_id TEXT,formal_chain TEXT,
 semantic_chain TEXT,verification TEXT) WITHOUT ROWID;
CREATE TABLE et_citation(
 id TEXT REFERENCES et_record,ordinal INTEGER,evidence_id TEXT,field TEXT,raw_text TEXT,
 refs TEXT CHECK(json_valid(refs)),verification TEXT,PRIMARY KEY(id,ordinal)) WITHOUT ROWID;
CREATE INDEX et_form ON et_record(original_spelling);
CREATE VIEW et_reference AS
 SELECT t.id,t.evidence_id,t.field,t.ordinal,j.key ref_offset,j.value->>'$.source_id' source_id,
    j.value->>'$.article_id' article_id,j.value->>'$.raw' raw,t.verification
 FROM et_citation t JOIN json_each(t.refs) j;
CREATE VIEW record_path AS
 SELECT c.*,h.id archive_id,h.family archive_family,r.original_spelling,r.lemma_candidate,r.lookup_forms,
    r.canonical_id,r.lemma_id,r.identity_status,r.decision_id archive_decision,r.original_gloss,r.original_pos,
    r.correspondence_form,r.correspondence_status,r.locator,
    e.formal_chain,e.semantic_chain,e.verification chain_status
 FROM membership_register c LEFT JOIN owner_link o ON o.target_id=c.id
 LEFT JOIN history h ON h.id=coalesce(o.archive_id,c.id)
   AND h.language=c.language AND h.lexeme=c.lexeme AND h.sense=c.sense
 LEFT JOIN et_record r ON r.id=h.id LEFT JOIN et_chain e ON e.id=h.id;
