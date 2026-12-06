"""Preserve exact current intake decisions and distinguish them from archive-side non-membership."""
from pathlib import Path
import collections, gzip, hashlib, json, sqlite3, sys, unicodedata
directory, owner, out = map(Path,sys.argv[1:])
def sql(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def dig(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def norm(s):return unicodedata.normalize('NFC',s).casefold()
with sql(directory/'index.sqlite') as c, sql(owner) as o:
    archive={i:json.loads(p) for i,p in o.execute('select id,payload from archival_diagnostic')}
    intake={i:json.loads(p) for i,p in c.execute('select id,payload from intake_identity')}
    bound={i:(f,l,w,p) for i,f,l,w,p in c.execute(
       'select b.membership_id,m.family,m.language,l.word,b.model_id from binding b join membership m on b.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id')}
    negatives={(f,l,norm(w)) for f,l,w in o.execute(
       "select d.family_id,e.language,e.word from owner_decision d join owner_entry e on e.id=d.entry_id where d.status='excluded'")}
    rows = {r['id']:r for r in map(json.loads,gzip.open(directory/'remaining.jsonl.gz','rt'))}
    protected={i for i, in c.execute('select id from residual')}
    archived_removed=[]; owner_negative_bindings=[]
    for i, d in sorted(archive.items()):
        if d['status']!='excluded_from_working_register' or (i not in rows and i not in bound):continue
        x=intake.get(i); assert x and x['production'] is False
        assert x['sense_id']==d['sense_id'] and x['lexeme_id']==d['lexeme_id'] and x['word']==d['word']
        assert i in bound or rows[i]['authority']=='fixed_642_intake'
        assert (x['family'],x['language'],x['word'])==(tuple(bound[i][:3]) if i in bound else (rows[i]['family'],rows[i]['language'],rows[i]['word']))
        negative=(x['family'],x['language'],norm(x['word'])) in negatives
        archived_removed.append(dict(scope=i,word=x['word'],language=x['language'],family=x['family'],sense=x['sense_id'],
             archive_state=d['effective_state'],archive_locator=d['locator'],archive_previous_family=d.get('family_id'),
             later_decision_id=x['decision_id'],later_decision_evidence_ids=x['evidence_ids'],intake_source_loci=x['source_loci'],
             stage642_intake_validated=True,production=False,current_owner_negative=negative,
             model=bound[i][3] if i in bound else None,protected=i in protected))
    for i,(f,l,w,m) in bound.items():
        if (f,l,norm(w)) in negatives:owner_negative_bindings.append(dict(scope=i,word=w,family=f,language=l,model=m))
    assert not owner_negative_bindings,owner_negative_bindings
report={'schema':'stage643-admission-lineage/1','index_sqlite_sha256':dig(directory/'index.sqlite'),
        'owner_base_sha256':dig(owner),'eligible_legacy_archive_nonmembers':archived_removed,
        'covered_by_phase642_intake_only':sum(x['model'] is None for x in archived_removed),
        'bound_preexisting_despite_archive_removal':sum(x['model'] is not None for x in archived_removed),
        'explicit_owner_exclusions_in_current_bindings':owner_negative_bindings,
        'effects':'read-only; prior archive non-inclusion is not a newer owner exclusion and supplies no model evidence; protected holds remain unchanged'}
out.write_bytes(gzip.compress((json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode(),mtime=0))
