"""Combine independently locked EN/DE head bounds and pinned predecessor rosters."""
from pathlib import Path
import json,sys,sqlite3
from native_en import s
import verify as en
from native_de import c
from archive_compile import compile_db as archived
from apply_bounds import J,need,recalc,RANKS
POOL=en.POOL;FLAG=en.FLAG;STRICT=en.STRICT;GOOD=en.GOOD;ro=en.ro
GERMAN_LIVE=c.SPECS
GERMAN_WITNESS=c.compile
def compile_full(db,raw):
 have=en.envelopes(db,raw['en'])
 c.SPECS={} # use existing source witness verification without D191 model targets
 try:q=GERMAN_WITNESS(db,raw['de'])
 finally:c.SPECS=GERMAN_LIVE
 need(not q['models'] and not q['waiting'],'German evidence unexpectedly changed a model')
 cfg={id:{'category':k} for id,k in db.execute("SELECT id,category FROM ipm_source WHERE language='de' AND available=1")}
 out={}
 for name,z in raw['de']['targets'].items():
  F,g=recalc(cfg,{id:[0,z['upper'].get(id)] for id in cfg})
  need(F[0]==0 and g['normative']['mean_IPM']==[0,None],'German normative candidate bounds unknown')
  out[name]=dict(F=F,upper_IPM=z['upper'])
 # The historical alphabetic filter can omit punctuation or joined forms.
 # These original raw rows are always added, not made into observed IPM.
 def add(source_id,rows,den,R,matcher,norm,cfg,inventory):
  need(set(rows)==set(inventory),'supplementary raw head roster')
  for k,rs in rows.items():
   need(len({r[0] for r in rs})==len(rs)
        and all(1<=n<=R and q>0 and (len(v)>45 or not v.isalpha()) and k in matcher(norm(v)) for n,v,q in rs),
        'unexpected prefilter witness')
   v=inventory[k]
   v['upper_IPM'][source_id]+=s.quant(s.count_ipm(sum(z[-1] for z in rs),den),s.ROUND_CEILING)
   v['F'],_=recalc(cfg,{i:[0,v['upper_IPM'].get(i)] for i in cfg})
 cfge={id:{'category':k} for id,k in db.execute("SELECT id,category FROM ipm_source WHERE language='en' AND available=1")}
 for row in raw['en']:
  if row['source']!=s.WEB:add(row['source'],row['unfiltered_additional'],row['denominator'],row['rows'],s.keys,s.normal,cfge,have)
 add(c.SUB,raw['de']['unfiltered_additional'],c.SUB_DEN,1157685,c.keys,c.normal,cfg,out)
 caps={k:v['F'][1] for k,v in {**have,**out}.items() if k not in ('self-contradiction','self-contradictory')}
 z=archived(db,caps)
 return dict(models=z['models'],skipped=z['skipped'],reused_source_pins=z['reused_source_pins'],source_caps={**have,**out},
             native=raw,global_certified=False,member_or_frequency_writes=0,
             source_ineligibility_not_a_zero=['self-contradiction','self-contradictory'])
if __name__=='__main__':
 db,a,b,out=map(Path,sys.argv[1:])
 with ro(db) as c0:y=compile_full(c0,{'en':json.loads(a.read_text()),'de':json.loads(b.read_text())})
 out.write_text(J(y)+'\n')
 print([(x['model'],x['F'][0],x['maximum_possible_F']) for x in y['models'] if x['rank_table']==RANKS[0]])
 print(y['skipped'])
