#!/usr/bin/env python3
"""Read-only evaluation of the existing reference archive and exact development scopes.
The 140-family archive is not used to tune or extend membership decisions.
The previous labels predate the revised eligibility policy and are not new independent gold.
"""
import collections, hashlib, importlib.util, json, sqlite3, sys, time, unicodedata, urllib.parse, zipfile
from pathlib import Path
R=Path(__file__).resolve().parent; O=R/'result'
PINS={'a':'f9ba4d811de592d016eaf5824f4f74bc65b73131efe39a9ca38e3afaffb383ee','b':'8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1','c':'5cf93dbb93188165d43ef6541096b63fbf0849858ccb8590df01493e1a321b6a'}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(b,m):
    if not b:raise ValueError(m)
def nfc(s):return unicodedata.normalize('NFC',s).lower()
def rows(z,n):return [json.loads(l) for l in z.read(n).splitlines() if l.strip()]
def unique(r):
    d={x['id']:x for x in r};need(len(d)==len(r),'duplicate IDs');return d
def save(n,x):(O/n).write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def metric(rows):
    # Identical known-inclusion confusion matrix to stage 3.3 reference.membership.
    t=collections.Counter((x['label'],x['prediction']) for x in rows)
    tp=t['confirmed','confirmed'];fp=t['rejected','confirmed'];fn=sum(v for (l,p),v in t.items() if l=='confirmed' and p!='confirmed');tn=sum(v for (l,p),v in t.items() if l=='rejected' and p!='confirmed')
    div=lambda a,b:a/b if b else None
    return {'TP':tp,'FP':fp,'FN':fn,'TN':tn,'precision':div(tp,tp+fp),'recall':div(tp,tp+fn),'F1':div(2*tp,2*tp+fp+fn),'known_labels':tp+fp+fn+tn,'rows':len(rows),'explicit_reject_TN':t['rejected','rejected'],'abstentions_known':sum(v for (l,p),v in t.items() if l in ('confirmed','rejected') and p not in ('confirmed','rejected'))}
def main():
    t=time.monotonic();archives={k:R.parent/f'stage64-eval-{k}.zip' for k in PINS}
    for k,p in archives.items():need(sha(p)==PINS[k],'reference archive hash '+k)
    z=zipfile.ZipFile(archives['b']);d=sqlite3.connect((O/'experimental-index.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
    # Carrier presence is a source inventory statistic, not family/sense retrieval recall.
    candidates={(l,nfc(w)) for l,w in d.execute('select distinct language,word from candidate')};dictionary={(l,nfc(w)) for l,w in d.execute('select distinct language,word from source_article')}
    allids=collections.defaultdict(set);allfamilies=set();coverage=[];by_family=collections.defaultdict(collections.Counter);by_lang=collections.defaultdict(collections.Counter);split_stats={}
    for split in ('development','internal_validation','archive_quarantine'):
        pre='projections/'+split+'/'
        ledger=json.loads(z.read(pre+'SHA256SUMS.json'))
        for f,h in ledger.items():need(hashlib.sha256(z.read(pre+f)).hexdigest()==h,'archive ledger '+pre+f)
        tables={n:unique(rows(z,pre+n+'.jsonl')) for n in ('families','elements','lexemes','senses','memberships','models','representatives','evidence','decisions')}
        for n,r in tables.items():
            # Family/model labels may intentionally repeat across archived projections;
            # record global unique counts, without changing original partitions.
            allids[n].update(r)
        allfamilies.update(tables['families']);states=collections.Counter()
        for m in rows(z,pre+'effective_memberships.jsonl'):
            x=tables['lexemes'][m['lexeme_id']];s=tables['senses'][m['sense_id']];need(s['lexeme_id']==x['id'],'sense/lexeme link')
            key=(x['language'],nfc(x['lemma_candidate']));r={'id':m['id'],'family_id':m['family_id'],'language':x['language'],'lemma':x['lemma_candidate'],'lexeme_id':x['id'],'sense_id':s['id'],'split':split,'source_status':m.get('source_status'),'candidate_spelling_present':key in candidates,'dictionary_spelling_present':key in dictionary,'scientific_label':m.get('scientific_label')}
            coverage.append(r);states['records']+=1;states['candidate_spelling_present']+=r['candidate_spelling_present'];states['dictionary_spelling_present']+=r['dictionary_spelling_present'];states['scientific_label_available']+=r['scientific_label'] is not None
            for c in (by_family[(split,m['family_id'])],by_lang[(split,x['language'])]):
                c['records']+=1;c['candidate_spelling_present']+=r['candidate_spelling_present'];c['dictionary_spelling_present']+=r['dictionary_spelling_present']
        split_stats[split]=dict(states)
    need(len(allfamilies)==140 and len({r['id'] for r in coverage})==len(coverage)==13240,'etalon identity inventory')
    za=zipfile.ZipFile(archives['c']);cases=unique(rows(za,'reviewed.jsonl'));p=sqlite3.connect((O/'prior-decisions.sqlite').resolve().as_uri()+'?mode=ro',uri=True);results=[]
    for i,b,s in p.execute('select id,bucket,payload from scoped_decision order by id'):
        x=json.loads(s);q=x['scope'];l=q['lexemeId'];obj=json.loads(urllib.parse.unquote(l.split('stage42:lexeme:',1)[1])) if l.startswith('stage42:lexeme:') else None
        if not obj or obj[0]!='stage3.2-review':continue
        c=cases[obj[-2]];need(all(c[k]==q[kk] for k,kk in [('family_id','familyId'),('language','language'),('lemma','lemma')]),'reference scope mismatch')
        need((x.get('identity') or {}).get('gloss')==c['sense'],'reference sense mismatch')
        state=d.execute('select eligibility,working_membership from decision where id=?',('prior:'+i,)).fetchone();need(state is not None,'missing replay decision')
        pred={'eligible':'confirmed','excluded':'rejected','unresolved':'unresolved','conflict':'conflicting_information'}[state[0]]
        results.append({'id':c['id'],'family_id':c['family_id'],'language':c['language'],'lemma':c['lemma'],'lexeme_id':c['lexeme_id'],'sense_id':c['sense_id'],'label':c['membership_status'],'prediction':pred,'working_membership':bool(state[1]),'scope_checked':True,'original_reasons':x['reasons']})
    need(len(results)==len(cases)==93 and len({x['id'] for x in results})==93,'development cases')
    # Optionally compare to the unmodified stage 3 reference kernel from a checkout.
    m=metric(results);oracle=None
    if len(sys.argv)>1:
        sp=importlib.util.spec_from_file_location('reference',sys.argv[1]);mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod);oracle=mod.membership(results)['known_inclusion'];need(all(oracle[k]==m[k] for k in ('TP','FP','FN','TN','precision','recall','F1')),'stage3 oracle differs')
    report={'schema':'stage64-reference-replay/1','input_archive_pins':PINS,'archived_unique_ids':{k:len(v) for k,v in allids.items()},'etalon_families':len(allfamilies),'etalon_memberships':len(coverage),'archive_hashes_verified':True,'split_carrier_inventory':split_stats,'by_language':[{'split':k[0],'language':k[1],**v} for k,v in sorted(by_lang.items())],'by_family':[{'split':k[0],'family_id':k[1],**v} for k,v in sorted(by_family.items(),key=lambda kv:(kv[0][0],kv[0][1] or ""))],'development_old_policy_diagnostic':m,'by_language_old_policy_diagnostic':{l:metric([r for r in results if r['language']==l]) for l in sorted({r['language'] for r in results})},'reference_kernel_replayed':oracle is not None,'new_policy_independent_metrics':None,'note':'Archived labels and predictions share previous development evidence; no blind scientific acceptance. Carrier availability is not family-scoped recall. No label changes, training or new canonical decisions.','seconds':time.monotonic()-t}
    save('reference-audit.json',report);save('reference-development-rows.json',results)
    with (O/'reference-carrier-rows.jsonl').open('w',encoding='utf-8') as f:
        for r in sorted(coverage,key=lambda x:x['id']):f.write(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('by_family','by_language')},ensure_ascii=False))
if __name__=='__main__':main()
