"""Use min(token counts) + joined-form count as a conservative phrase bound."""
from pathlib import Path
import json,sys
from native import cfg,raw,s
import verify as prior
from apply_bounds import J,need,recalc,RANKS,documented
POOL=prior.POOL;FLAG=prior.FLAG;STRICT=prior.STRICT;GOOD=prior.GOOD;ro=prior.ro
def get(c,q,args):return json.loads(c.execute(q,args).fetchone()[0])
def compile(c,source):
 parts=prior.envelopes(c,source)
 # Every separated occurrence contains one occurrence of EACH component.
 # A joined, hyphenated or separator-stripped occurrence is bounded by the
 # separately counted fused spelling envelope. Summing can overcount, never
 # undercount. An unverified normative source remains `None`.
 config={id:{'category':k} for id,k in c.execute("SELECT id,category FROM ipm_source WHERE language='en' AND available=1")}
 caps={}
 for k,p in raw.items():
  if isinstance(p,str):caps[k]=parts[k];continue
  a,b=k.split()
  y={source_id:parts[k]['upper_IPM'][source_id]+min(parts[a]['upper_IPM'][source_id],parts[b]['upper_IPM'][source_id])
     for source_id in parts[k]['upper_IPM']}
  F,g=recalc(config,{source_id:[0,y.get(source_id)] for source_id in config})
  need(F[0]==0 and g['normative']['mean_IPM']==[0,None],'BNC upper was implicitly assigned')
  caps[k]=dict(F=F,upper_IPM=y,component_caps=[a,b],
              proof_rule='minimum_of_two_component_caps_plus_separate_fused_cap')
 proofs=[];waiting={}
 for child,desc in cfg.items():
  m='stage643:model:'+child
  rows=[];skips={}
  md=get(c,'SELECT payload FROM model WHERE id=?',(m,))
  for t in RANKS:
   r=prior.exact(c,t,(m,));p=prior.exact(c,POOL,(t,m))
   if (r.get(FLAG) or md.get('historical_superseded_model') or r['open_internal_competitors']
       or r['open_prior_competitors'] or r[STRICT] is not None or p['strict_recorded_representative'] is not None):
    skips[t]='protected by coverage or already decided';continue
   live=p['recorded_competitors']
   need(len(live)==len({e[1] for e in live}) and all(e[0]=='external' and type(e[1]) is str for e in live)
        and sorted((e[1],e[2]) for e in live)==sorted(map(tuple,r['open_external_competitors'])),'unexpected rival type')
   d={a['lexeme']:a['F'] for a in r['documented_candidates']}
   F,poss,w=documented(d)
   if not w:skips[t]='documented intervals overlap';continue
   need(F==r['frequency_bounds'] and F[0]==p['representative_F_lower'] and w==r['documented_representative']==p['documented_representative']
       and poss==p['possible_documented_representatives'],'recorded winner state changed')
   eff=[];used={}
   for e in live:
    k=e[1].split(chr(9),1)[0].casefold()
    if F[0]<=e[-1] and k in desc:used[e[1]]=caps[k]['F'][1]
    eff.append(min(e[-1],used.get(e[1],e[-1])))
   if not used or not eff or max(eff)>=F[0]:
    skips[t]={'no_strict_margin':max(eff,default=None),'leader_lower':F[0],'new_caps':used};continue
   rows.append(dict(model=m,rank_table=t,winner=w,F=F,original_competitors=live,effective_max=max(eff),candidate_native_uppers=used))
  if not skips and len(rows)==len(RANKS):proofs.extend(rows)
  else:waiting[m]=skips
 return dict(models=proofs,waiting=waiting,component_caps=parts,word_and_phrase_caps=caps,native=source,
             global_certified=False,member_or_frequency_writes=0)
if __name__=='__main__':
 db,native,out=map(Path,sys.argv[1:])
 with ro(db) as c:y=compile(c,json.loads(native.read_text()))
 out.write_text(J(y)+'\n')
 print([(x['model'],x['F'][0],x['effective_max']) for x in y['models'] if x['rank_table']==RANKS[0]])
 print(y['waiting'])
