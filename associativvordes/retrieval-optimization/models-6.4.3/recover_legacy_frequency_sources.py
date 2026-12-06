#!/usr/bin/env python3
"""Recover explicitly reviewed IPM floors from the pinned 6.4.3 replay packets."""
import argparse, gzip, hashlib, io, json, math, tarfile, zipfile
from pathlib import Path
from automatic_frequency import check, canon, load_lock, dbread, recalc, LEGACY_LOCK
CAPTURE='64a51b945f898e4621280955520b2ec55239324e94f075ff7191b3b03e28c42c'
ARCHIVE='419d3efcafe8293bfbf5c507c53cc726aaa825b148bbd3deebab8693f44e9dec'
OVERLAY='97fcf304c52117f47c7748cf2538dcf328933a811826d1c079d5b90c309c0923'
def extract(r):
    if 'typed_corpus_counts' in r:return [(x['source'],float(x['exact_IPM'])) for x in r['typed_corpus_counts']]
    if 'observations' in r:return [(x['source'],float(x['ipm'])) for x in r['observations']]
    for key in ('lexical_lower_IPM','typed_corpus_ipm','lower_ipm','ipm'):
        if key in r:return [(r.get('source_id',r.get('source')),float(r[key]))]
    raise ValueError('unknown prior frequency evidence shape')
def run(a):
    check(a.capture,CAPTURE);check(a.archive,ARCHIVE);check(a.overlay,OVERLAY);src=load_lock(a.lock,LEGACY_LOCK)
    with gzip.open(a.capture,'rt') as f:cap=json.load(f)
    freq=cap['frequencies'];c=dbread(a.overlay);ids={i:(lex,l,w,s,f) for i,lex,l,w,s,f in c.execute('SELECT m.id,m.lexeme_id,m.language,l.word,m.sense_id,m.family FROM membership m JOIN lexical_identity l ON l.id=m.lexeme_id')};c.close()
    seen=set();rows=[];files={}
    with zipfile.ZipFile(a.archive) as z,tarfile.open(fileobj=io.BytesIO(z.read('stage643-replay-snapshot.tar.gz')),mode='r:gz') as t:
        for p in t:
            if not p.isfile() or not p.name.endswith('.json') or '/models-6.4.3/' not in p.name:continue
            raw=t.extractfile(p).read();doc=json.loads(raw)
            if not isinstance(doc,dict):continue
            for key in ('records','rows','frequency_records','frequencies'):
                if not isinstance(doc.get(key),list):continue
                for r in doc[key]:
                    if not isinstance(r,dict):continue
                    i=r.get('scope',r.get('id',r.get('membership_id')))
                    if not isinstance(i,str) or i not in freq or r.get('F')!=freq[i]:continue
                    if i in seen:raise ValueError('ambiguous prior evidence '+i)
                    lex,l,w,s,f=ids[i]
                    for k,v in [('word',w),('lexeme',lex),('language',l),('sense',s),('family',f)]:
                        if k in r and r[k]!=v:raise ValueError('identity drift '+i+' '+k)
                    entries=extract(r);cfg={k:v for k,v in src.items() if v['language']==l};obs={k:[0,None] for k in cfg}
                    if len({k for k,_ in entries})!=len(entries):raise ValueError('duplicate source evidence')
                    for sid,x in entries:obs[sid]=[x,None]
                    lower=recalc(cfg,obs)[0][0]
                    if not math.isclose(lower,freq[i][0],rel_tol=1e-12,abs_tol=1e-12):raise ValueError(f'IPM does not replay {i}: {lower} != {freq[i][0]}')
                    h=hashlib.sha256(raw).hexdigest();files[p.name]=h;seen.add(i)
                    for sid,x in entries:rows.append(dict(lexeme=lex,language=l,word=w,source=sid,source_sha256=cfg[sid]['sha256'],IPM=[x,None],scope='verified_lexeme_not_sense',evidence_id=i+':'+sid,membership_id=i,original_packet=p.name,original_packet_sha256=h,prior_F=freq[i],original_record=r))
    if seen!=set(freq):raise ValueError('incomplete reviewed packet replay '+str(set(freq)-seen))
    a.out.write_bytes(gzip.compress((''.join(canon(r)+'\n' for r in sorted(rows,key=lambda x:x['evidence_id']))).encode(),mtime=0))
    print(json.dumps({'scopes':len(seen),'observations':len(rows),'packet_files':len(files),'sha256':hashlib.sha256(a.out.read_bytes()).hexdigest()},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('capture','archive','overlay','lock','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
