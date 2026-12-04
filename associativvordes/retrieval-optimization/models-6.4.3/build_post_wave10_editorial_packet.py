"""Re-use the pinned literal-slot/Latin-locus cache with new editorial chains.
This does not re-open raw native or Latin editions, nor certify frequencies.
"""
import argparse,gzip,hashlib,json,sqlite3
from pathlib import Path
from load_stage643_reviewed_model_batches import APPROVED, EXCLUSIONS
BASE='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
BLOCKERS='3a87d999cb8a858559eb7e2d963e3dd68b6b8ac198c90a06b259d67d430a4dcc'
LOCATORS='b1a3325c31aa666e496814431eea80c4527f11df84a4974d4d06cb1af5500cfd'
LATIN='933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32'
HEAD='74d395c1730d85f8e0c48cc7b1d4245ad921bfa9'
INTEGRATION='22f6ca9f42f0aa767d9aa996abe39d841bfc007f'

def sha(b): return hashlib.sha256(b).hexdigest()
def pinned_rows(path,pin):
    with gzip.open(path,'rb') as f: raw=f.read()
    if sha(raw)!=pin: raise ValueError(f'changed cache: {path}')
    return list(map(json.loads,raw.splitlines()))
def run(work,base,blockers,out):
    with base.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=BASE: raise ValueError('base changed')
    src=work/'post_wave10_editorial_reviews.json'; review=json.loads(src.read_bytes())
    if (review['head'],review['integration_sha'])!=(HEAD,INTEGRATION): raise ValueError('review base drift')
    ids={f'et11:membership:{x[0]}' for x in review['reviews']}
    holds={f'et11:membership:{x[0]}' for x in review['holds']}
    if len(ids)!=len(review['reviews']) or ids&holds: raise ValueError('duplicate or held scope')
    pending={i:g for g in pinned_rows(blockers,BLOCKERS) if g['first_actual_blocker']=='earliest_model_documentation_needed' for i in g['scopes_awaiting_current_formative_proof'] if i in ids}
    loc={r['scope']:r for r in pinned_rows(work/'stage643-classical-batch-source-locators.jsonl.gz',LOCATORS) if r['scope'] in ids}
    if set(pending)!=ids or set(loc)!=ids: raise ValueError('incomplete pinned scope inputs')
    excluded=set()
    for name in EXCLUSIONS:
        with gzip.open(work/name,'rt') as f: excluded.update((q['language'],q['word'].casefold()) for q in map(json.loads,f))
    records=[]
    with sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        for n,suffix,component,reason,refs in review['reviews']:
            i=f'et11:membership:{n}'; l=loc[i]; g=pending[i]
            a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not a or a[:3]!=(l['family'],l['language'],l['word']) or a[:2]!=(g['family'],g['language']) or a[5]=='base' or a[6:8]!=(g['old_model'],'derivative_working_only') or (a[1],a[2].casefold()) in excluded: raise ValueError(f'ineligible {i}')
            d=json.loads(a[8]); articles=l['pinned_native_articles']
            if d['source_status']!='confirmed' or len(articles)!=1 or l['lookup_diagnostic']!='one_literal_meaning_slot' or len(articles[0]['literal_archived_gloss_slots'])!=1 or not l['latin_source_loci'] or not l['latin_named_heads'] or not refs or not all(x.startswith('https://') for x in refs) or not component or not reason: raise ValueError(f'missing exact cache/authority {i}')
            edition,line,raw_hash=articles[0]['article']; slot=articles[0]['literal_archived_gloss_slots'][0]
            family=a[0].split(':')[-1]; key=f'stage643:model:{family}:{a[1]}:{suffix}'
            records.append(dict(scope=i,family=a[0],language=a[1],word=a[2],lexeme=a[3],sense=a[4],role=a[5],old_model=a[6],base_status=a[7],gloss=d['gloss'],documented_model=key,documented_first_component=component,development_only=True,authority='exact_confirmed_archive_scope',frequency_F=None,decision_reason=reason,source=dict(publisher=refs[0],publishers=refs,access_date=review['review_date'],native_edition_sha256=edition,line=line,slot=slot,raw_sha256=raw_hash,native_gloss=d['gloss'],identity_bridge=None,latin_edition_sha256=LATIN,earlier_cached_loci=l['latin_source_loci'],cached_latin_named_heads=l['latin_named_heads'],additional_editorial_locator=None,cached_native_locator_reused=True,cache_sha256=LOCATORS,original_native_bytes_replayed=False,original_latin_bytes_replayed=False)))
    packet=dict(head=HEAD,integration_sha=INTEGRATION,archival_blocker_input_sha256=BLOCKERS,review_case_file_sha256=sha(src.read_bytes()),cohort_metadata=dict(lane='post-wave10 independent editorial review with pinned exact slot cache',original_raw_bytes_replayed=False,source_cache_sha256=LOCATORS,holds=review['holds']),records=records,bindings=len(records),production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False)
    raw=(json.dumps(packet,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode();out.write_bytes(raw)
    print(json.dumps({'bindings':len(records),'sha256':sha(raw),'affected_groups':len({r['old_model'] for r in records}),'holds':len(holds),'raw_source_replayed':False}))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--blockers',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();run(Path(__file__).parent,a.base,a.blockers,a.out)
