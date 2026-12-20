#!/usr/bin/env python3
"""Stage7 error-sensitive independent full count/rounded IPM verification and corpus holdout scoring.
Never changes the release or analysis. Raw samples are private; only aggregate metrics are public."""
from __future__ import annotations
import argparse,collections,concurrent.futures,csv,hashlib,io,json,math,multiprocessing as mp,os,re,sys
from decimal import Decimal
from pathlib import Path
import zstandard as zstd
import stage1_build as base
import audit_stage5_final as audit
import english_context_patches as en
from draw_holdout import use as reserved_holdout
from draw_frequency_review import wanted as spot_heads

LEX=None
def init(path,extra):
    global LEX
    LEX=audit.Evidence(path,extra)
def parser(p):
    fs=collections.defaultdict(list)
    for r in base.zlines(p):
        k=(r['doc_id'],r['sentence_id']);fs[k].append(r)
    return fs
def independent(x):
    st4,st5,blk,patch,positions,full_stage2,wanted=x
    p=st4/f"annotations-{blk['block']:04d}.jsonl.zst";q=st5/patch['patch']['filename']
    if base.strong(p)!=patch['stage4_sha256'] or base.strong(q)!=patch['patch']['sha256']:raise ValueError('artifact hash changed')
    if base.strong(full_stage2/blk['filename'])!=blk['sha256']:raise ValueError('clean block hash changed')
    rules=parser(q);needed=collections.defaultdict(list)
    for cp,l in positions.items():needed[l['doc_id']].append((cp,l))
    upstream=patch['stage4_sha256'];C=collections.Counter();Uc=collections.Counter();N=collections.Counter();PN=collections.Counter();PZ=collections.Counter();FD=collections.Counter()
    ids=[]; dr={}; spot={}; np=0
    hid=hashlib.sha256()
    for d,clean in zip(base.zlines(p),base.zlines(full_stage2/blk['filename']),strict=True):
        k=d['id'];ids.append(k);hid.update(k.encode()+b'\n')
        if any(d[t]!=clean[t] for t in ('id','source','genre','sha256','license')):raise ValueError('different document in annotations')
        C['documents']+=1;genre,source=d['genre'],d['source']; eligible_spot=bool(wanted) and not reserved_holdout(k); fold=int(hashlib.sha256(('en-mixed-2026-fold\0'+k).encode()).hexdigest()[:16],16)%2
        for c,r in needed.get(k,[]):
            if r['raw_text_sha256']!=d['sha256']:raise ValueError('holdout context changed')
            dr[c]=[]
        for j,sent in enumerate(d['sentences'],1):
            rr=rules.pop((k,j),[]);upd=en.apply_exact_patches(sent,rr,doc_id=k,sentence_id=j)
            C['patched']+=len(rr)
            for before,t in zip(sent,upd,strict=True):
                C['tokens']+=1
                if before[0]!=t[0] or tuple(before[6:8])!=tuple(t[6:8]):raise ValueError('patch not offset-preserving')
                n=int(t[2] not in ('PUNCT','SYM'))
                C['denominator']+=n;N[('genre',genre)]+=n;N[('source',source)]+=n;FD[(source,genre,fold)]+=n
                l,pos,st=audit.classification(t,LEX);Uc[st]+=1
                if st=='observed_dictionary_head':
                    PN[(l,pos)]+=1;PZ[('genre',genre,l,pos)]+=1;PZ[('source',source,l,pos)]+=1
                    if eligible_spot and l in wanted and pos in wanted[l][2]:
                        capture_spot(spot,clean,d,t,l,pos)
                for c,z in needed.get(k,[]):
                    lo,hi=z['absolute_preliminary_word']
                    if t[6]<hi+12 and t[7]>lo-12:dr[c].append({'a':t[6],'b':t[7],'base':[before[1],before[2]],'corrected':[t[1],t[2]],'disposition':st})
    if rules:raise ValueError('patches without matching tokens')
    if len(set(ids))!=len(ids) or hid.hexdigest()!=patch['id_sequence_sha256'] or len(ids)!=blk['documents'] or dict(C).get('denominator',0)!=patch['post_totals']['denominator']:
        raise ValueError('block ID/count replay')
    if C['tokens']!=patch['post_totals']['tokens'] or C['patched']!=patch['total_applied_reversible_changes']:raise ValueError('block patch totals')
    return C,Uc,N,PN,PZ,FD,ids,dr,spot

def capture_spot(spot,clean,d,t,l,p):
    i=d['id'];start,end=t[6:8]
    score=hashlib.sha256(('en-s7-head-spot-dev:'+l+':'+i+':'+str(start)).encode()).hexdigest()
    prior=spot.get(l)
    if prior and score>=prior[0]:return
    u=clean['text'];a=max(0,start-120);z=min(len(u),end+120)
    while a and u[a-1].isalnum():a-=1
    while z<len(u) and u[z].isalnum():z+=1
    if start>=end or end>len(u):raise ValueError('frequency review target location mismatch')
    visible={'text':u[a:z],'relative_target':[start-a,end-a],'genre':d['genre'],'surface':u[start:end]}
    spot[l]=(score,visible,(i,start,end,l,p))

def save_spot(spot,w,out):
    out.mkdir(exist_ok=True,parents=True);packets=[[],[],[]];hidden={};stats=collections.Counter()
    for c,(l,(_,visible,loc)) in enumerate(sorted(spot.items()),1):
        case=f'freq-spot-{c:03}';grp,count,_=w[l]
        packets[(c-1)%len(packets)].append(dict(case=case,**visible))
        hidden[case]={'stratum':grp,'lemma_count':count,'opaque_ref':loc};stats[grp]+=1
    rec=[]
    for i,rs in enumerate(packets,1):
        p=out/f'frequency-spot-{i}.json';base.put_json(p,rs);rec.append([i,base.strong(p),len(rs)])
    base.put_json(out/'private-locator.json',hidden)
    base.put_json(out/'selection-receipt.json',{'subsample':'Exact approved occurrence from independent frequency-stratified review, not population accuracy. Uses accepted counts only and excludes 800 holdout documents.',
       'requested':len(w),'real_contexts_materialized':len(spot),'unavailable_in_disjoint_fold':len(w)-len(spot),'by_coverage_group':dict(stats),'reviewer_packet_sha_and_count':rec})

def todec(n,d):return (Decimal(n)*Decimal(1000000)/Decimal(d)).quantize(Decimal('0.000001'))
def readpairs(path,d):
    got={}
    with path.open() as f:
        for r in csv.DictReader(f,delimiter='\t'):
            i=r['lemma'],r['upos'];n=int(r['count'])
            if int(n)<=0 or i in got or Decimal(r['ipm'])!=todec(n,d) or len(r['ipm'].split('.')[-1])!=6:raise ValueError('bad or duplicate final POS row')
            got[i]=n
    return got
def pair_str(x):
    return audit.key(x[0]),x[1]
def wilson(good,n):
    if not n:return None
    z=1.959963984540054;q=good/n;a=(q+z*z/(2*n))/(1+z*z/n);r=z*math.sqrt((q*(1-q)+z*z/(4*n))/n)/(1+z*z/n)
    return [round(100*(a-r),4),round(100*(a+r),4)]
def counts_msg(c):
    return {f:{'agree':c[f],'total':c['n'],'percent':round(100*c[f]/c['n'],4),'wilson95':wilson(c[f],c['n'])} for f in ('lemma','upos','joint','joint_with_permitted_conventions','exact_span') if c['n']}
def linguistic(blind,pos,marks):
    q=collections.defaultdict(collections.Counter);facts=collections.Counter();files=[]
    lock=json.loads((blind/'selection-lock.json').read_text())
    for pp in sorted(blind.glob('holdout-*-gold*.json')):
        files.append({'file':pp.name,'sha256':base.strong(pp),'role':'independent model adjudication'})
    if not files:return {'status':'not-assessed','reason':'reviewer files have not arrived','preregistered_holdout_positions':sum(lock['quotas'].values())}
    labels={}
    for f in files:
        for z in json.loads((blind/f['file']).read_text()):
            i=z['case']
            if i in labels or i not in pos:raise ValueError('duplicate or foreign holdout label')
            labels[i]=z
    visible=set();pro=collections.Counter();spanissue=collections.Counter()
    for ID,r in labels.items():
        g=pos[ID]['genre'];visible.add(ID);fault=r.get('note')
        if not r['annotations']:facts['abstention']+=1;continue
        facts['labeled_contexts']+=1; rel=pos[ID]['context_start']; rec={(x['a'],x['b']):x for x in marks.get(ID,[])}
        for w in r['annotations']:
            ka=(w['a']+rel,w['b']+rel);expected=pair_str((w['lemma'],w['upos'])); alt={pair_str(z) for z in w.get('alt',[])}
            sample_k='lexical_gold_positions' if w['upos'] in audit.LEX else 'other_gold_positions'
            labels0=((g,'corpus',sample_k,'maybe_ambiguous') if alt else (g,'corpus',sample_k))
            for r0 in ('base','corrected'):
                out=rec.get(ka)
                valid=out is not None
                if valid:
                    h=pair_str(out[r0]);lm=h[0]==expected[0];ps=h[1]==expected[1];jn=h==expected
                else:
                    lm=ps=jn=False;h=None
                    if r0=='corrected':spanissue[g]+=1
                for dim in labels0:
                    c=q[(r0,dim)];c['n']+=1;c['exact_span']+=valid;c['lemma']+=lm;c['upos']+=ps;c['joint']+=jn;c['joint_with_permitted_conventions']+=valid and (jn or h in alt)
    ag=q['corrected','corpus'];sc=counts_msg(ag);passed=bool(sc and sc['lemma']['wilson95'][0]>=99 and sc['upos']['wilson95'][0]>=98)
    return {'scored_by_independent_model_reviewers':True,'human_validation':False,'target_numeric_on_model_only_independent_review':passed,
      'release_decision_not_human_certified':True,'expected_contexts':len(pos),'reviewed_contexts':len(visible),'missing_contexts':len(pos)-len(visible),
      'reviewer_packets':files,'scoring_policy':'gloss convention strict; alignment failures count as errors; Wilson approximate only (not model reviewer uncertainty, stratification/dependence); no human verdict',
      'blind_counts':dict(facts),'scores':{kind+':'+scope:counts_msg(c) for (kind,scope),c in sorted(q.items())},'unmatched_by_genre':spanissue}

def run(m,stage2,st4,st5,st6,blind,lex,extra,out,workers,spot_dir=None):
    clean_m=stage2/'clean-manifest.json';s2=json.loads(clean_m.read_text());s5=json.loads((st5/'stage5-manifest.json').read_text());s6=json.loads((st6/'stage6-receipt.json').read_text());pos=json.loads((blind/'positions-private.json').read_text())
    lock=json.loads((blind/'selection-lock.json').read_text())
    if base.strong(clean_m)!=lock['source_manifest_sha256'] or base.strong(blind/'positions-private.json')!=lock['positions_signature']:raise ValueError('held-out sample drift')
    seen=set();C=collections.Counter();U=collections.Counter();den=collections.Counter();pair=collections.Counter();prof=collections.Counter();fold=collections.Counter();obs={};spots={};w=spot_heads(st6/'accepted-headwords.tsv') if spot_dir else {}
    a=[]
    for b in s2['blocks']:
        n=b['block'];mm=json.loads((st5/f'st5-{n:04d}.json').read_text())
        a.append((st4,st5,b,mm,{k:z for k,z in pos.items() if z['block']==n},stage2,w))
    t=0
    with concurrent.futures.ProcessPoolExecutor(workers,initializer=init,initargs=(lex,extra),mp_context=mp.get_context('fork')) as pr:
        for q in pr.map(independent,a,chunksize=1):
            cs,u,n,p,p2,df,ids,marks,possible=q;t+=1
            if len(set(ids))!=len(ids) or seen.intersection(ids):raise ValueError('duplicate ID independent replay')
            seen.update(ids); C.update(cs);U.update(u);den.update(n);pair.update(p);prof.update(p2);fold.update(df);obs.update(marks)
            for k,val in possible.items():
                if k not in spots or val[0]<spots[k][0]:spots[k]=val
            if t%32==0:print(base.dump({'stage':7,'independent_replayed_blocks':t,'total_blocks':len(a)}),flush=True)
    if C['documents']!=s6['documents'] or C['denominator']!=s6['denominator'] or C['tokens']!=s6['tokens'] or C['patched']!=sum(s5['context_patch_counts'].values()) or U!=s6['word_dispositions']:
        raise ValueError('stage6 totals differ')
    if obs.keys()!=pos.keys():raise ValueError('blind positions lost')
    if dict(fold)!={(src,g,fl):n for src,g,fl,n in s6['counts_by_source_genre_fold_denominators']}:
        raise ValueError('independent source × genre × fold denominators differ')
    sub=json.loads((st6/'subcorpus-statistics.json').read_text())
    if dict(den)!={(scope,name):n for scope in ('source','genre') for name,n in sub['denominators'][scope].items()}:
        raise ValueError('independent subcorpus denominator differs')
    profile_rows=collections.Counter();row_count=0
    with zstd.open(st6/'profiles-by-genre-source.tsv.zst','rt',encoding='utf-8') as fp:
        for r in csv.DictReader(fp,delimiter='\t'):
            scope,name,l,p=r['scope'],r['subcorpus'],r['lemma'],r['upos'];d=den[(scope,name)]; n=int(r['count'])
            if int(r['D'])!=d or n<=0 or prof.pop((scope,name,l,p),None)!=n or Decimal(r['ipm'])!=todec(n,d) or len(r['ipm'].split('.')[-1])!=6:
                raise ValueError('incorrect or duplicate subcorpus IPM row')
            profile_rows[scope]+=1;row_count+=1
    if prof or dict(profile_rows)!=sub['profile_rows']:raise ValueError('lost source/genre profile rows')
    confirmed=readpairs(st6/'accepted-lemma-pos.tsv',C['denominator'])
    if confirmed!=dict(pair):raise ValueError('counts/IPM pair mismatch')
    t0=collections.Counter()
    dmax={};dpos=collections.defaultdict(set)
    for (l,p),n in pair.items():
        t0[l]+=n;old=dmax.setdefault(l,0)
        if n>old:dmax[l]=n;dpos[l]={p}
        elif n==old:dpos[l].add(p)
    with (st6/'accepted-headwords.tsv').open() as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
        if sorted(t0)!=sorted(r['lemma'] for r in rows):raise ValueError('wrong headwords')
        for r in rows:
            l=r['lemma'];n=t0[l];d=C['denominator'];rmax=dmax[l]
            if int(r['count'])!=n or int(r['dominant_count'])!=rmax or r['dominant_upos']!='|'.join(sorted(dpos[l])) or Decimal(r['ipm'])!=todec(n,d) or Decimal(r['dominant_ipm'])!=todec(rmax,d):
                raise ValueError('wrong summary rows')
    data=json.loads((st6/'english_mixed.lemma.cleaned_ipm6.json').read_text(),parse_float=Decimal)
    keys=sorted(t0,key=lambda z:(-(dmax[z] if s6.get('rank_uses_dominant_pos') else t0[z]),z))
    if list(data)!=list(map(str,range(1,len(t0)+1))):raise ValueError('nonconsecutive ranks')
    for j,k in enumerate(keys,1):
        wanted=dmax[k] if s6.get('rank_uses_dominant_pos') else t0[k]
        if data[str(j)]!={k:todec(wanted,C['denominator'])}:raise ValueError('list discrepancy')
    for name,val in s6['artifact_sha256'].items():
        if base.strong(st6/name)!=val:raise ValueError('artifact hash')
    out.mkdir(exist_ok=True,parents=True)
    base.put_json(out/'blind-predictions-private.json',obs)
    if spot_dir:save_spot(spots,w,spot_dir)
    rpt={'stage':7,'independent_mechanical_replay':'passed','blocks_checked':t,'documents':C['documents'],'valid_ids':len(seen),'denominator':C['denominator'],
          'lemma_pos_pairs':len(pair),'headwords':len(t0),'sha256_of_stage6':base.strong(st6/'stage6-receipt.json'),'recomputed_patches':C['patched'],'dispositions':U,'counts_and_IPM_by_subcorpus_checked':row_count,'profile_rows_checked':dict(profile_rows),
          'ipm_math':'Decimal independent check of global TSVs, rank JSON, and every source/genre TSV row','agreement_of_full_absolute_counts':True,'unexplained_arithmetic_differences':0,'missing_records':0,
          'linguistic_holdout':linguistic(blind,pos,obs)}
    base.put_json(out/'mechanical-and-blind.json',rpt);print(base.dump({k:v for k,v in rpt.items() if k not in ('linguistic_holdout','dispositions')}),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    for name in ('stage2','stage4','stage5','stage6','blind','lexicon','out'):a.add_argument('--'+name,required=True,type=Path)
    a.add_argument('--extra-heads',type=Path);a.add_argument('--frequency-review-dir',type=Path);a.add_argument('--workers',type=int,default=5);x=a.parse_args()
    run(None,x.stage2,x.stage4,x.stage5,x.stage6,x.blind,x.lexicon,x.extra_heads,x.out,x.workers,x.frequency_review_dir)

