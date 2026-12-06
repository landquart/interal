"""Export exact later-intake records whose old archive roles were unresolved."""
from pathlib import Path
import gzip, hashlib, json, sqlite3, sys
from zipfile import ZipFile
INDEX,HANDOFF,OWNER,OUT=map(Path,sys.argv[1:])
def dig(f):
    with f.open('rb') as z:return hashlib.file_digest(z,'sha256').hexdigest()
def db(f):return sqlite3.connect(f.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def ch(d):return hashlib.sha256(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
zsha='1d4dd4be6ec974066f2e53e61fb59d6c99e4a2caa5e4b61b87294958f25039a2'
assert dig(HANDOFF)==zsha
assert dig(OWNER)=='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
raw=ZipFile(HANDOFF).read('stage642-model-frequency-handoff.jsonl.gz')
sealed={x['id']:x for x in map(json.loads,gzip.decompress(raw).splitlines())}
with db(INDEX) as c,db(OWNER) as o:
    accepted={i:json.loads(p) for i,p in c.execute('select id,payload from intake_identity')}
    rows=[]
    for i,p in o.execute('select id,payload from archival_diagnostic order by id'):
        a=json.loads(p)
        if i not in accepted or a['effective_state']!='role_unresolved':continue
        if not (a['status']=='excluded_from_working_register'
                or (a['status']=='working_included' and a['family_id']==accepted[i]['family'] and accepted[i]['source_loci'])):continue
        d=accepted[i]; frozen=sealed[i]
        assert d=={k:v for k,v in frozen.items() if k!='gloss'}
        assert a['gloss']==frozen['gloss'] and d['id']==a['id'] and d['lexeme_id']==a['lexeme_id'] and d['sense_id']==a['sense_id']
        assert d['production'] is False
        rows.append(dict(scope=i,current_intake_identity_sha256=ch(d),current_intake_row_sha256=ch(frozen),current_decision_id=d['decision_id'],
          current_evidence_ids=d['evidence_ids'],archive_identity_sha256=ch(a),archive_locus=a['locator'],archive_gloss=a['gloss'],
          archive_status=a['status'],archive_family=a['family_id'],current_source_loci=d['source_loci'],
          word=d['word'],language=d['language'],family=d['family'],lexeme=d['lexeme_id'],sense=d['sense_id']))
doc=dict(schema='stage643-admitted-archive-bridge/1',source_handoff_sha256=zsha,source_member_sha256=hashlib.sha256(raw).hexdigest(),
         owner_snapshot_sha256=dig(OWNER),records=rows)
OUT.write_text(json.dumps(doc,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
print(len(rows),dig(OUT))
