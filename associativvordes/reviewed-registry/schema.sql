PRAGMA foreign_keys=ON;
CREATE TABLE target(id TEXT PRIMARY KEY,form TEXT NOT NULL,meaning TEXT);
CREATE TABLE element_review(family TEXT PRIMARY KEY REFERENCES target,element TEXT NOT NULL CHECK(element IN('root','preposition')),evidence TEXT NOT NULL REFERENCES evidence);
CREATE TABLE language(id TEXT PRIMARY KEY);
INSERT INTO language VALUES('en'),('de'),('fr'),('es'),('it'),('ru');
CREATE TABLE binding(id TEXT PRIMARY KEY, family TEXT NOT NULL REFERENCES target,lang TEXT NOT NULL REFERENCES language,word TEXT NOT NULL,sense TEXT NOT NULL,lexeme TEXT NOT NULL,model TEXT NOT NULL,gloss TEXT);
CREATE INDEX binding_lookup ON binding(family,lang);
-- Historical leads, never automatic assessments or exclusions. Preserve origin and disposition.
CREATE TABLE historical_lead(id TEXT PRIMARY KEY,old_family TEXT,word TEXT,lang TEXT,source_pos TEXT,source_role TEXT,et_family TEXT,correction TEXT,working_status TEXT);
CREATE TABLE evidence(id TEXT PRIMARY KEY,locator TEXT NOT NULL CHECK(length(trim(locator))>0),explanation TEXT NOT NULL CHECK(length(trim(explanation))>0));
CREATE TABLE applicability(family TEXT NOT NULL REFERENCES target,lang TEXT NOT NULL REFERENCES language,pos TEXT NOT NULL CHECK(pos IN('N','V')),applicable INTEGER NOT NULL CHECK(applicable IN(0,1)),evidence TEXT NOT NULL REFERENCES evidence,PRIMARY KEY(family,lang,pos));
CREATE TABLE pos_target(family TEXT NOT NULL REFERENCES target,pos TEXT NOT NULL CHECK(pos IN('N','V')),meaning TEXT NOT NULL,evidence TEXT NOT NULL REFERENCES evidence,PRIMARY KEY(family,pos));
CREATE TABLE reading(id TEXT PRIMARY KEY,family TEXT NOT NULL REFERENCES target,lang TEXT NOT NULL REFERENCES language,pos TEXT NOT NULL CHECK(pos IN('N','V')),word TEXT NOT NULL,sense TEXT NOT NULL,target_sense TEXT NOT NULL);
CREATE TABLE check_fact(reading TEXT NOT NULL REFERENCES reading,criterion TEXT NOT NULL CHECK(criterion IN('national_correspondence','morphology','equivalent_forward','equivalent_reverse','current_sense')),passed INTEGER NOT NULL CHECK(passed IN(0,1)),evidence TEXT NOT NULL REFERENCES evidence,PRIMARY KEY(reading,criterion));
-- Bounds are for a specific equivalent sense and POS in an identified population, never general lemma frequency or F.
CREATE TABLE sense_frequency(reading TEXT PRIMARY KEY REFERENCES reading,population TEXT NOT NULL CHECK(length(trim(population))>0),method TEXT NOT NULL CHECK(method IN('sense_annotated','validated_classifier','wilson_sample','pos_upper_bound')),lo REAL NOT NULL CHECK(lo>=0 AND lo<=1000000),hi REAL NOT NULL CHECK(hi>=lo AND hi<=1000000),evidence TEXT NOT NULL REFERENCES evidence,CHECK(method!='pos_upper_bound' OR lo=0));
CREATE TABLE population_scope(reading TEXT PRIMARY KEY REFERENCES sense_frequency,comparability TEXT NOT NULL CHECK(length(trim(comparability))>0));
CREATE TABLE sample(reading TEXT PRIMARY KEY REFERENCES sense_frequency,pos_ipm REAL NOT NULL CHECK(pos_ipm BETWEEN 0 AND 1000000),successes INTEGER NOT NULL,total INTEGER NOT NULL CHECK(total>0 AND successes BETWEEN 0 AND total));
-- Absence in the entire applicable slot needs independent evidence; a single rejected reading never proves it.
CREATE TABLE absence(family TEXT NOT NULL REFERENCES target,lang TEXT NOT NULL REFERENCES language,pos TEXT NOT NULL CHECK(pos IN('N','V')),evidence TEXT NOT NULL REFERENCES evidence,PRIMARY KEY(family,lang,pos));
CREATE TABLE support(family TEXT NOT NULL REFERENCES target,lang TEXT NOT NULL REFERENCES language,confirmed INTEGER NOT NULL CHECK(confirmed IN(0,1)),evidence TEXT NOT NULL REFERENCES evidence,PRIMARY KEY(family,lang));
CREATE TABLE weak_path(lang TEXT NOT NULL REFERENCES language,family TEXT NOT NULL,lemma_id TEXT NOT NULL,word TEXT NOT NULL,base TEXT NOT NULL,PRIMARY KEY(lang,family,lemma_id));
CREATE VIEW primary_result AS SELECT r.*,CASE
 WHEN EXISTS(SELECT 1 FROM check_fact c WHERE c.reading=r.id AND c.passed=0) OR q.hi < CASE r.pos WHEN 'N' THEN 3 ELSE 0.5 END THEN 'rejected'
 WHEN (SELECT count(*) FROM check_fact c WHERE c.reading=r.id AND c.passed=1)=5 AND EXISTS(SELECT 1 FROM pos_target p WHERE p.family=r.family AND p.pos=r.pos AND p.meaning=r.target_sense) AND q.lo>=CASE r.pos WHEN 'N' THEN 3 ELSE 0.5 END THEN 'confirmed'
 ELSE 'unresolved' END decision FROM reading r LEFT JOIN sense_frequency q ON q.reading=r.id;
CREATE VIEW slots AS SELECT t.id family,l.id lang,p.pos,a.applicable,
 EXISTS(SELECT 1 FROM primary_result r WHERE r.family=t.id AND r.lang=l.id AND r.pos=p.pos AND r.decision='confirmed') present,
 EXISTS(SELECT 1 FROM absence n WHERE n.family=t.id AND n.lang=l.id AND n.pos=p.pos) absent
 FROM target t CROSS JOIN language l CROSS JOIN (SELECT 'N' pos UNION ALL SELECT 'V') p LEFT JOIN applicability a ON a.family=t.id AND a.lang=l.id AND a.pos=p.pos WHERE EXISTS(SELECT 1 FROM element_review er WHERE er.family=t.id AND er.element='root');
CREATE VIEW chains AS SELECT s.family,s.lang,CASE
 WHEN max(s.present*s.absent)>0 OR max(CASE WHEN applicable=0 AND present=1 THEN 1 ELSE 0 END)>0 THEN 'conflict'
 WHEN count(applicable)=2 AND sum(applicable)>0 AND sum(CASE WHEN applicable=1 AND present=1 THEN 1 ELSE 0 END)=sum(applicable) THEN 'primary_complete'
 WHEN max(CASE WHEN applicable=1 AND absent=1 THEN 1 ELSE 0 END)=1 THEN CASE u.confirmed WHEN 1 THEN 'associative' WHEN 0 THEN 'no_associative_support' ELSE 'search_support' END
 ELSE 'unresolved' END status FROM slots s LEFT JOIN support u ON u.family=s.family AND u.lang=s.lang GROUP BY s.family,s.lang;
