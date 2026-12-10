"""Recompute exact ranked pools with source-replayed conservative spelling bounds."""
from hashlib import sha256
from pathlib import Path
import json,sys
# Guarantee that native.py reuses the established D191 compiler, not this module.
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'d191-de-recorded-native'))
from native import c
from archive_compile import compile_db as archive
from apply_bounds import J,need,recalc
FUND='stage643:model:fund:de:latin-pivot:fundamentum'
CENSUS='09c198cbf39081c32dfb1211b8e0a7b00babe3952fff13bc43d3eacd6efbce0c'
CENSUS_PIN='81e20258a067dc5848cbcb08256fa660f52ef0f717935c8a3c7d8a3d1a925615'
def compile_full(db,raw):
 direct=c.compile(db,raw)  # checks pins, raw witnesses and all native source envelopes
 cfg={s:{'category':cat} for s,cat,dig in db.execute("SELECT id,category,sha256 FROM ipm_source WHERE language='de' AND available=1")}
 caps={}
 for k,u in raw['targets'].items():
  F,g=recalc(cfg,{s:[0,u['upper'].get(s)] for s in cfg})
  need(F[0]==0 and g['normative']['mean_IPM']==[0,None],'unexpected assumed normative bound')
  caps[k]=F[1]
 a=archive(db,{k:caps[k] for k in ('desinvestition','attraktivieren','dekomponieren')})
 f=[]
 for r in direct['models']:
  v=db.execute('SELECT payload FROM stage643_v181_reconciled_census WHERE id=?',(CENSUS,)).fetchall()
  need(len(v)==1 and sha256(v[0][0].encode()).hexdigest()==CENSUS_PIN,'FUND exact source roster')
  d=json.loads(v[0][0]);s=d['slots']
  need(d['reference']=='Fundi'+chr(9)+'noun' and d['v181_whole_typed_model']==r['model']==FUND
       and not d['supplementary_slots'] and len(s)==1 and s[0]['source'][1:3]==[938113,0]
       and s[0]['model']==FUND and not s[0]['holds'],'Fundi archival role drift')
  need(r['candidate_native_uppers']=={'Fundi'+chr(9)+'noun':caps['fundi']},'unexpected FUND scoped competitor')
  f.append({**r,'current_retained':r['original_competitors'],
            'maximum_possible_F':r['effective_max'],'census_pins':{CENSUS:CENSUS_PIN},'covered_direct_recorded_pool':True})
 return dict(models=f+a['models'],native_source=raw,native_F_upper_caps=caps,skipped_direct=direct['waiting'],skipped_archived=a['skipped'],
             global_certified=False,shadow_ranking_only=True,sources_or_members_mutated=0)
if __name__=='__main__':
 p,raw,out=map(Path,sys.argv[1:])
 with c.ro(p) as db:y=compile_full(db,json.loads(raw.read_text()))
 out.write_text(J(y)+'\n')
 print([(x['model'],x['F'][0],x['maximum_possible_F']) for x in y['models'] if x['rank_table']==c.RANKS[0]])
 print(y['skipped_direct'],y['skipped_archived'])
