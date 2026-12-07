#!/usr/bin/env python3
"""New source-specific POS evidence from locked CORPES scope ledger and LIFCACH 1.1.
LIFCACH's original type-tagged data are applied only in the conditional lane.
No extrapolation to sense frequencies or other spellings. Shared-head groups held
unless a separate group-wide proof is supplied; no modification of prior points.
"""
import argparse,collections as C,decimal,gzip,json,sqlite3,hashlib
from pathlib import Path
from full_scan import sha,check,canon,gzread,gzwrite,meet,recalc
from resolve_head_ipm import require
from raw_pos_update import unique_head,key,read_raw,strata,SOURCES
from archive_pos import records_all,archive_rows,scope_pos

D=decimal.Decimal; Q=D('.000001')
COR='es/corpes_xxi.lemma.cleaned_ipm6.json'; LIF='es/lifcach_1.1_all.lemma.cleaned_ipm6.json'
PINS={'less':'f13d43845ffe6731f05ebcf99a3c334d8279a28df091bfadbb14b7a4363793e8','cond':'8a5a5e373e59daa2fd034d9c3cc315bb9628769fae0f1d650cb7f9e4df10c222'}
COR_SHA='91166ccb68bafe84e21d080d0d0e408781c69fb773f2ef389ca09299dc401ecc'; LIF_SHA='ba0c31ee36139c8365f10180a4a2c13c8ec4a18f9a383d0794fb5e2dde57d967'; DEN=D(451339902)
TAGS={COR:dict(noun='N',verb='V',adj='A',adv='R'),LIF:dict(noun='N',verb='V',adj='AJ',adv='AV')}
def qround(x):return float(x.quantize(Q,rounding=decimal.ROUND_HALF_UP))
def ceiling(x):return float(x.quantize(Q,rounding=decimal.ROUND_CEILING))
def lif_strata(word,rows,aggregate):
 if not rows or any(r[1]!=word for r in rows):return None
 d=C.defaultdict(lambda:D(0))
 for _,w,t,n,_ in rows:d[t]+=D(n)*D(1000000)/DEN
 return d if qround(sum(d.values(),D(0)))==aggregate else None

def run(base,folder,extra,archive_file,raw,cor,lif,out,lane):
 check(base,PINS[lane]); body=gzip.decompress(cor.read_bytes());require(hashlib.sha256(body).hexdigest()==COR_SHA,'CORPES ledger digest');check(lif,LIF_SHA)
 c=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);cfg={i:json.loads(p)['lock'] for i,p in c.execute('select id,payload from ipm_source')};lex={i:(l,w,json.loads(p)) for i,l,w,p in c.execute("select id,language,word,payload from ipm_lexeme where language in ('es','fr','ru')")};ms=C.defaultdict(list);groups=C.defaultdict(set);stats=C.Counter();proposals=[];rec,locks=records_all([folder,extra]);archive=archive_rows(archive_file);proof={};heads={}
 for i,s,p in c.execute("select m.lexeme_id,m.id,m.payload from membership m where m.language in ('es','fr','ru') order by 1,2"):ms[i].append((s,json.loads(p)))
 for i,(l,w,v) in lex.items():
  groups[l,key(w)].add(i)
  if not ms[i]:continue
  q=[(s,scope_pos(p,rec.get((l,key(w)),[]),archive)) for s,p in ms[i]]
  if any(x is None for _,x in q) or len({x['pos'] for _,x in q})!=1:stats['unresolved_POS']+=1;continue
  proof[i]=q
 for i,q in proof.items():
  l,w,v=lex[i];pos=q[0][1]['pos'];ids=set().union(*(set(x['matched_records']) for _,x in q));h=unique_head(rec.get((l,key(w)),[]),w,l,pos,ids)
  if h and all(j in proof and (proof[j][0][1]['pos']!=pos or set().union(*(set(x['matched_records']) for _,x in proof[j]))&{x['raw_sha256'] for x in h}) for j in groups[l,key(w)]-{i}):heads[i]=h
 corrows=C.defaultdict(list)
 for r in map(json.loads,body.splitlines()):
  if r['source_status']=='reconciled_labeled_lemma_POS':corrows[r['lexeme_id']].append(r)
 lifrows={r['word']:r for r in gzread(lif)}
 shared={i for i, in c.execute('select lexeme_id from stage643_shared_head_identity')}
 raw_tables={sid:read_raw(conf,raw,{lex[i][1] for i in proof if lex[i][0]==cfg[sid]['language']})[0] for sid,conf in SOURCES.items()}
 for i,q in sorted(proof.items()):
  l,w,v=lex[i];pos=q[0][1]['pos'];mids={s:p for s,p in ms[i]}
  if i in shared or v.get('conflicts'):stats['protected_shared_or_conflicting']+=1;continue
  for sid in ((COR,LIF) if lane=='cond' else (COR,)) if l=='es' else tuple(s for s in SOURCES if cfg[s]['language']==l):
   lo,hi,pt,o=c.execute('select a.ipm_lower,a.ipm_upper,a.lexical_point_ipm,b.payload from ipm_lexeme_source a join stage643_ipm_rescan b using(lexeme_id,source_id) where a.lexeme_id=? and a.source_id=?',(i,sid)).fetchone();o=json.loads(o)
   if pt is not None or len(o['exact_rows'])!=1 or o['variant_rows'] or o['observed_exact_spelling_IPM'] is None:continue
   require(o['source_sha256']==cfg[sid]['sha256'],'approved lock');tag=(TAGS[sid] if sid in TAGS else SOURCES[sid]['tags'])[pos];agg=o['observed_exact_spelling_IPM'];data={}
   if sid==COR:
    # The earlier exact scope ledger reconciled original POS against the approved spelling sum.
    # Only reuse a row whose archive/sense/lexeme/family still matches a current membership.
    rr=[r for r in corrows.get(i,[]) if r['word']==w and r['grammatical_code']==tag and r['approved_source_id']==sid and 'et11:membership:'+r['archive_id'] in mids and c.execute('select sense_id,family from membership where id=?',('et11:membership:'+r['archive_id'],)).fetchone()==(r['sense_id'],r['family'])]
    if not rr:continue
    vals={r['positive_lemma_POS_ipm'] for r in rr};require(len(vals)==1,'inconsistent prior original rows');amount=D(next(iter(vals)));require(all(sum(D(x[3]) for x in r['exact_POS_loci'])==amount and all(x[1]==tag for x in r['exact_POS_loci']) for r in rr),'CORPES row amount');data=dict(prior_source_ledger_sha256=COR_SHA,original_sha256='16203075050080abd4e5eabe35db5723bc74563707ea62244e48d94ba17d38cb',raw_rows=rr)
   elif sid==LIF:
    r=lifrows.get(w);st=lif_strata(w,r['raw_buckets'],agg) if r else None
    if st is None or tag not in st:continue
    amount=st[tag];data=dict(original_envelope_sha256=LIF_SHA,original_sha256='552d7503593f077397defa2114f1f3898a07ee76e86b2d54d7471014dc5c7ee2',raw_rows=r['raw_buckets'],raw_strata={k:str(v) for k,v in sorted(st.items())},observed_spelling_ipm=agg,conditional_type_tagging=True)
   else:
    conf=SOURCES[sid];rows=raw_tables[sid][w];st=strata(conf,rows,agg)
    if not st or st.get(tag,D(0))<=0:continue
    amount=st[tag];data=dict(raw_rows=rows,raw_strata={k:str(v) for k,v in sorted(st.items())},original_sha256=conf['raw_sha'],observed_spelling_ipm=agg)
   if not 0<amount<=D(str(agg))+Q:stats[sid+':outside_aggregate']+=1;continue
   # Only attach a lexical point if both pinned dictionary editions identify one POS head.
   # LIFCACH remains an estimate under source's type-level tagger, not a contextual count.
   point=i in heads and (sid in TAGS or list(SOURCES[sid]['tags'].values()).count(tag)==1); z=[qround(amount)]*2 if point else [lo,ceiling(amount)]
   try:z=meet([lo,hi],z)
   except ValueError:stats[sid+':prior_conflict']+=1;continue
   if z==[lo,hi]:continue
   p=dict(lexeme=i,word=w,language=l,source=sid,source_sha256=cfg[sid]['sha256'],prior_IPM=[lo,hi],IPM=z,lexical_point=point,scope_proofs=q,unique_POS_dictionary_head=heads.get(i,[]) if point else [],raw_tag=tag,scope='reconciled_CORPES_POS' if sid==COR else 'conditional_LIFCACH_type_POS' if sid==LIF else 'reconciled_original_POS',sense_IPM_certified=False,original_token_level_POS_certified=False,evidence_id=f'stage643-spanish-POS:{i}:{sid}',**data)
   proposals.append(p);stats[sid+(':point' if point else ':cap')]+=1
 out.mkdir(exist_ok=False,parents=True);gzwrite(out/'proofs.jsonl.gz',proposals);r=dict(input_sha256=sha(base),projection=lane,proofs=len(proposals),points=sum(x['lexical_point'] for x in proposals),proof_sha256=sha(out/'proofs.jsonl.gz'),stats=dict(stats),dictionary_locks=locks,archive_sha256=__import__('archive_pos').ARCHIVE_SHA);(out/'receipt.json').write_text(canon(r)+'\n');print(canon(r));c.close()
if __name__=='__main__':
 p=argparse.ArgumentParser();
 for n in ('index','dictionary-artifacts','extra','archive','raw','corpes','lifcach','out'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--lane',choices=PINS,required=True);a=p.parse_args();run(a.index,a.dictionary_artifacts,a.extra,a.archive,a.raw,a.corpes,a.lifcach,a.out,a.lane)
