"""Proof compilation exists separately from the native source scans."""
import collections,json,math,sqlite3,sys
from pathlib import Path
from source import (SPECS,FLAT,WEB,WEB_D,WEB_H,WEB_B,LOOK,SUB,sub_id,keys,normal,sha,need,J,recalc,RANKS,documented,
                    quant,count_ipm,ROUND_CEILING)
POOL='stage643_current_recorded_pool'
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
GOOD='unique_in_documented_and_current_recorded_pool'
def ro(p):
 return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def exact(c,t,a):
 r=c.execute(f'SELECT payload FROM {t} WHERE '+('model=?' if len(a)==1 else 'rank_table=? AND model=?'),a).fetchall()
 need(len(r)==1,'missing or duplicated rank')
 return json.loads(r[0][0])
def envelopes(c,evidence):
 by_id={s['source']:s for s in evidence}
 need(len(by_id)==len(evidence)==3 and set(by_id)=={WEB,*map(sub_id,SUB)},'native source roster')
 cfg={s:{'category':cat,'sha256':h} for s,cat,h in c.execute("SELECT id,category,sha256 FROM ipm_source WHERE language='en' AND available=1")}
 need(len(cfg)==4 and cfg[WEB]['category']=='web' and set(z['category'] for z in cfg.values())=={'web','subtitles','normative'}
      and all(cfg[sub_id(y)]['category']=='subtitles' for y in SUB),'approved source lanes')
 heads={k:{} for k in FLAT}
 for s,p in by_id.items():
  need(p['approved_sha256']==cfg[s]['sha256'],'approved corpus pin')
  if s==WEB:
   need((p['sha256'],p['body_sha256'],p['denominator'],p['rows'],p['count_mass'])==(WEB_H,WEB_B,WEB_D,10938989,2128165157),'verified native web source')
  else:
   y=next(y for y in SUB if sub_id(y)==s)
   h,H,D,N,U,o=SUB[y]
   need((p['approved_sha256'],p['sha256'],p['denominator'],p['rows'],p['unique_heads'],p['historical_output_sha256'],p['lookup_sha256'])==
        (h,H,D,N,U,o,LOOK),'verified native subtitle source')
  need(set(p['observations'])==set(p['cleaned'])==set(FLAT),'native observation roster')
  den=p['denominator']
  for k in FLAT:
   a,b=p['observations'][k],p['cleaned'][k]
   need(k in keys(normal(k)) and len({r[0] for r in a})==len(a) and len({r[0] for r in b})==len(b),'invalid lemma pattern or duplicate line')
   need(all(1<=r[0]<=p['rows'] and isinstance(r[-1],int) and r[-1]>0 and any(k in keys(normal(w)) for w in r[1:-1]) for r in a)
        and all(r[0]>0 and k in keys(normal(r[1])) and r[-1]>0 for r in b),'invalid native witness')
   mass=sum(r[-1] for r in a)
   upper=quant(count_ipm(max((99 if s==WEB else 1),mass),den),ROUND_CEILING)
   if s!=WEB:
    n=collections.Counter()
    for _,_,v,q in a:n[v]+=q
    upper=max(upper,round(sum(quant(count_ipm(q,den),ROUND_CEILING) for q in n.values()),6))
   heads[k][s]=max(upper,round(math.fsum(r[-1] for r in b),6))
 caps={}
 for k,u in heads.items():
  F,g=recalc(cfg,{s:[0,u.get(s)] for s in cfg})
  need(F[0]==0 and g['normative']['mean_IPM']==[0,None],'BNC upper was implicitly assigned')
  caps[k]=dict(F=F,upper_IPM=u)
 return caps
def compile(c,evidence):
 caps=envelopes(c,evidence)
 result=[]; skipped={}
 for m0,targets in SPECS.items():
  m='stage643:model:'+m0; rows=[]; why={}
  md=json.loads(c.execute('SELECT payload FROM model WHERE id=?',(m,)).fetchone()[0])
  for t in RANKS:
   r=exact(c,t,(m,));p=exact(c,POOL,(t,m))
   if r.get(FLAG) or md.get('historical_superseded_model') or r['open_internal_competitors'] or r['open_prior_competitors']:
    why[t]='historical, internal or prior coverage';continue
   if r[STRICT] is not None or p['strict_recorded_representative'] is not None:
    why[t]='already supported';continue
   live=p['recorded_competitors']
   need(len(live)==len({e[1] for e in live}) and all(e[0]=='external' and type(e[1]) is str for e in live)
        and sorted((e[1],e[2]) for e in live)==sorted(map(tuple,r['open_external_competitors'])),'unexpected rival type')
   d={a['lexeme']:a['F'] for a in r['documented_candidates']}
   F,poss,w=documented(d)
   if not w:why[t]='documented intervals overlap';continue
   need(F==r['frequency_bounds'] and F[0]==p['representative_F_lower'] and w==r['documented_representative']==p['documented_representative']
       and poss==p['possible_documented_representatives'],'recorded winner state changed')
   eff=[];used={}
   for e in live:
    k=e[1].split(chr(9),1)[0].casefold()
    if F[0]<=e[-1] and k in targets:used[e[1]]=caps[k]['F'][1]
    eff.append(min(e[-1],used.get(e[1],e[-1])))
   if not used or not eff or max(eff)>=F[0]:
    why[t]={'no_strict_margin':max(eff,default=None),'leader_lower':F[0],'new_caps':used};continue
   rows.append(dict(model=m,rank_table=t,winner=w,F=F,original_competitors=live,effective_max=max(eff),candidate_native_uppers=used))
  if not why and len(rows)==len(RANKS):result.extend(rows)
  else:skipped[m]=why
 return dict(models=result,waiting=skipped,source_envelopes=caps,native=evidence,global_certified=False,member_or_frequency_writes=0)
if __name__=='__main__':
 db,native,out=map(Path,sys.argv[1:])
 with ro(db) as c:y=compile(c,json.loads(native.read_text()))
 out.write_text(J(y)+'\n')
 print([(x['model'],x['F'][0],x['effective_max']) for x in y['models'] if x['rank_table']==RANKS[0]])
 print(y['waiting'])
