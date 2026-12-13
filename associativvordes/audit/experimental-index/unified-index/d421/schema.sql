CREATE TABLE scope_finding(
 census_id TEXT,slot INTEGER,section INTEGER UNIQUE NOT NULL,kind TEXT NOT NULL
 CHECK(kind IN ('family_supported','other_branch','definition_defect','meaning_open','path_open')),
 explanation TEXT NOT NULL,remaining_issue TEXT NOT NULL,article_key TEXT NOT NULL,
 reading_key TEXT NOT NULL,section_hash TEXT NOT NULL,
 PRIMARY KEY(census_id,slot),FOREIGN KEY(census_id,slot) REFERENCES review) WITHOUT ROWID;
CREATE TABLE archive_reference(
 section INTEGER REFERENCES scope_finding(section),ordinal INTEGER,url TEXT NOT NULL,
 PRIMARY KEY(section,ordinal)) WITHOUT ROWID;
CREATE TABLE reading_source(
 id INTEGER PRIMARY KEY,source_group TEXT NOT NULL,url TEXT NOT NULL,locator TEXT NOT NULL);
CREATE TABLE reading_attestation(
 section INTEGER REFERENCES scope_finding(section),source_id INTEGER REFERENCES reading_source,
 scope TEXT NOT NULL,PRIMARY KEY(section,source_id)) WITHOUT ROWID;
CREATE TABLE family_route(
 section INTEGER REFERENCES scope_finding(section),ordinal INTEGER,
 carrier TEXT NOT NULL,route TEXT NOT NULL,PRIMARY KEY(section,ordinal)) WITHOUT ROWID;
CREATE TABLE route_source(
 section INTEGER,ordinal INTEGER,source_id INTEGER REFERENCES reading_source,
 PRIMARY KEY(section,ordinal,source_id),FOREIGN KEY(section,ordinal) REFERENCES family_route) WITHOUT ROWID;

CREATE VIEW scope_review AS
 SELECT n.family,n.language,n.word,n.pos,n.glosses,n.source_edition,n.source_line,n.sense_offset,n.row_hash,
 n.dictionary_id,n.status AS prior_status,n.model,n.census_id,n.slot,f.article_key,f.reading_key,
 f.section,f.kind,f.explanation,f.remaining_issue,f.section_hash
 FROM scope_finding f JOIN national_dictionary n USING(census_id,slot);
CREATE VIEW supported_reading AS
 SELECT * FROM scope_review WHERE kind='family_supported';
CREATE VIEW route_evidence AS
 SELECT f.family,f.language,f.word,f.glosses,f.article_key,f.reading_key,f.census_id,f.slot,
 f.section,r.ordinal,r.carrier,r.route,s.id AS source_id,s.source_group,s.url,s.locator
 FROM supported_reading f JOIN family_route r USING(section)
 JOIN route_source l USING(section,ordinal) JOIN reading_source s ON s.id=l.source_id;
CREATE VIEW scope_sources AS
 SELECT f.census_id,f.slot,f.section,f.word,f.reading_key,'archived' AS role,
   NULL AS source_group,r.url,NULL AS locator
 FROM scope_review f JOIN archive_reference r USING(section)
 UNION ALL
 SELECT f.census_id,f.slot,f.section,f.word,f.reading_key,'reading',s.source_group,s.url,a.scope
 FROM scope_review f JOIN reading_attestation a USING(section) JOIN reading_source s ON s.id=a.source_id
 UNION ALL
 SELECT DISTINCT census_id,slot,section,word,reading_key,'route',source_group,url,locator FROM route_evidence;
