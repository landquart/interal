#!/usr/bin/env python3
"""Independent exact lookup audit for the 23 version-locked Git corpus lists.
Does not update the source assertions or silently resolve spelling/sense conflicts.
Run on the actual repository checkout; never substitute a different blob.
"""
import argparse, collections, hashlib, json, unicodedata
from decimal import Decimal
from pathlib import Path

def norm(x):return unicodedata.normalize('NFC',str(x).strip().lower())
def num(x):
    try:
        d=Decimal(str(x));return d if d.is_finite() and d>0 else None
    except Exception:return None

def records(payload):
    def explicit(r):
        if not isinstance(r,dict):return None,None
        word=next((r[k] for k in ('word','lemma','form') if k in r and r[k] is not None),None)
        ipm=next((r[k] for k in ('ipm','IPM','frequency','freq') if k in r and r[k] is not None),None)
        return word,ipm
    if isinstance(payload,list):
        for r in payload:
            w,v=explicit(r)
            if w is not None and num(v) is not None:yield w,num(v)
    else:
        for k,r in payload.items():
            if not isinstance(r,dict):
                if num(r) is not None:yield k,num(r)
                continue
            w,v=explicit(r)
            if v is not None:
                if num(v) is not None:yield w or k,num(v)
            else:
                for w,v in r.items():
                    if isinstance(v,dict): _,v=explicit(v)
                    if num(v) is not None:yield w,num(v)

def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--database',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    sources=[r for r in map(json.loads,(a.database/'sources.jsonl').read_text().splitlines()) if r['kind']=='frequency_list']
    observed=collections.defaultdict(list)
    with (a.database/'frequency_records.jsonl').open() as f:
        for l in f:
            r=json.loads(l)
            if r['raw'] is not None:observed[r['source_id']].append(r)
    results=[];discrepancies=[]
    for s in sources:
        file=a.repo/s['repository_path'];b=file.read_bytes();git=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
        if git!=s['git_blob_sha']:raise SystemExit(f'locked source mismatch: {file}: {git}')
        payload=json.loads(b,parse_float=Decimal);vals={};collision=0;count=0
        for w,v in records(payload):
            k=norm(w);count+=1
            if k in vals and vals[k]!=v:collision+=1
            vals[k]=v
        checks=0;skips=0;diff=0
        for r in observed[s['id']]:
            if r.get('identity_conflict'):skips+=1;continue
            v=vals.get(norm(r['lookup_form']));expected=r['ipm'];status=r['status'];checks+=1
            ok=(v is None if status in ('observed_zero','truncated_absence') else expected is not None and v is not None and abs(v-Decimal(expected))<=Decimal('0.000000000001'))
            if not ok:
                diff+=1;discrepancies.append({'frequency_id':r['id'],'word':r['lookup_form'],'source':s['name'],'source_reported':expected,'actual':str(v) if v is not None else None,'status':status})
        results.append({'source':s['name'],'git_blob_sha':git,'sha256':hashlib.sha256(b).hexdigest(),'top_level_count':len(payload),'reported_count':s['record_count'],'positive_records':count,'normalized_collisions_different_value':collision,'checked':checks,'identity_conflict_skipped':skips,'discrepancies':diff})
        print(s['name'],checks,diff,flush=True)
    a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps({'sources':results,'discrepancies':discrepancies,'scope':'reported lookup_form, case-insensitive NFC; no sense-frequency claim'},ensure_ascii=False,indent=2)+'\n')
    print('Total discrepancies',len(discrepancies),'of',sum(r['checked'] for r in results))
    # Differences are findings, not corrections. A nonzero exit prevents a false CI pass.
    if discrepancies:raise SystemExit(2)
if __name__=='__main__':main()
