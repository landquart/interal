"""Conservative spelling screen for the complete recovered baseline proposal set
of the 12 finite-horizon leaders. No membership or model assignments.
Uses the original locked frequency implementation and existing rank output.
"""
import argparse,collections,hashlib,json,sqlite3,time,gzip,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'final-6.4'))
from frequency_lookup import lookup,ro,sha

def leaders(work):
    raw=gzip.decompress((work/'cross-source-model-frontier-ranking.jsonl.gz').read_bytes())
    pin=hashlib.sha256(raw).hexdigest()
    assert pin=='e40aedb0bf5a93065ce16ac7902d84f0312c0a2be08245be6a3192d5f947425e'
    rows=[json.loads(line) for line in raw.splitlines()]
    targets=[r for r in rows if r['working_ranking_status'] in ('archive_unique_finite_outside_clear_global_inventory_open','archive_unique_no_outside_evidence_global_inventory_open')]
    assert len(targets)==12
    return [(r['family'].split(':')[-1],r['language'],r['model'],r['observed_archive_leaders'][0][1],r['verified_floor']) for r in targets]

def run(base,frequency,out,work):
    start=time.monotonic()
    assert sha(base)=='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
    assert sha(frequency)=='17272a2d7e0790ab8e32fe851ff012e162ab1f436ad17e4eea576f6b90c805c4'
    rows=[];summary=[];cache={}
    with sqlite3.connect(ro(base),uri=True) as db, sqlite3.connect(ro(frequency),uri=True) as fd:
        for f,l,model,w0,floor in leaders(work):
            counts=collections.Counter()
            for w,mask in db.execute('select word,mask from proposal where query=? and language=? order by word',('et11:element:'+f,l)):
                k=(l,w)
                if k not in cache:cache[k]=lookup(fd,l,w)
                p=cache[k]; upper=p['F'][1];ambiguous=any(h['match']!='exact' for o in p['observations'] for h in o['hits'])
                if w==w0:state='incumbent_spelling_not_compared'
                elif ambiguous:state='alias_or_case_or_diacritic_needs_review'
                elif l=='ru' and all(ord(c)<128 for c in w):state='possible_transliteration_needs_review'
                elif upper<floor:state='strict_spelling_ceiling_below_floor'
                else:state='not_eliminated_by_spelling_frequency'
                counts[state]+=1
                rows.append(dict(model=model,language=l,word=w,proposal_mask=mask,incumbent=w0,incumbent_floor=floor,spelling_upper_F=upper,status=state,membership_or_model_assigned=False))
            summary.append(dict(model=model,leader=w0,verified_floor=floor,counts=dict(counts),proposal_rows=sum(counts.values()),final_representative=None))
    raw=''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for r in rows).encode()
    out.mkdir(exist_ok=True,parents=True)
    (out/'baseline-proposal-frequency-screen.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    result=dict(schema='stage643-baseline-proposal-frequency-screen/1',source_rank_sha256='e40aedb0bf5a93065ce16ac7902d84f0312c0a2be08245be6a3192d5f947425e',base_sha256=sha(base),frequency_db_sha256=sha(frequency),proposal_rows=len(rows),unique_spelling_profiles=len(cache),counts=dict(collections.Counter(r['status'] for r in rows)),models=summary,rows_sha256=hashlib.sha256(raw).hexdigest(),seconds=time.monotonic()-start,scope='all recovered baseline proposals for the 12 finite leaders, not complete source universe',membership_changes=0,model_assignments=0,final_representatives=0,production_changed=False,independent_test_used=False)
    (out/'baseline-proposal-frequency-screen-receipt.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('base',type=Path);p.add_argument('frequency',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--work',type=Path,default=Path(__file__).parent)
    a=p.parse_args();run(a.base,a.frequency,a.out,a.work)
