"""Refine three conservative English buckets by subset, with no corpus rescan."""
from hashlib import sha256
from pathlib import Path
import copy,json,re,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'d196-en-native-bulk'))
import source as s
import verify as v
from apply_bounds import J,need,sha,RANKS
PIN='79591a555a3f91a18f1703998e8a0bd0b3d7f810aaacb6ff32f40be913368378'
N={
 'actory':('actor(?:y|ies)','', 'stage643:model:ag:en:latin-pivot:actor','e1b15a540f75e3eb734e5d6450fd288ac40a0abb09a203072d10559ea022e148'),
 'currence':('currence','s?', 'stage643:model:curr:en:latin-pivot:currentia','be2b654575fd893a184204a061c870776617d3d820a9054ea1a4fce82fcf75d9'),
 'insano':('insan[oai]','s?', 'stage643:model:san:en:prefix:negative:in','6abb00c278147de2917e731da1c2ad8a7b5276499bd59c8a9138210e2c30bfdf'),
}
def proof(db,path):
 need(sha(path)==PIN,'exact complete D196 native proof pin')
 parent=json.loads(path.read_text())
 # Full parent raw witness validation before doing any subset pruning.
 need(v.envelopes(db,parent['native'])==parent['source_envelopes'],'D196 broader observations or bounds differ')
 c={}
 for k,(old,suffix,m,i) in N.items():
  need(s.FLAT[k]==old and len(parent['waiting'][m])==2,'exact open parent competitor')
  a=db.execute('SELECT payload FROM stage643_v181_reconciled_census WHERE id=?',(i,)).fetchall()
  need(len(a)==1,'historical exact source reading')
  d=json.loads(a[0][0]);need(d['reference'].startswith(k+chr(9)) and d['slots'],'unrecognized English source reading')
  # Wrapping the original pattern with anchors and a controlled suffix
  # proves that no new form can match outside the broad archived span.
  c[k]=(re.compile(r'^(?:'+old+r')'+suffix+r'$'),sha256(a[0][0].encode()).hexdigest())
 i='6fe4e4871e05d1b9c7bd78988d7c4d554cadb8cb670d864068b14ec374ab4b52'
 row=db.execute('SELECT payload FROM stage643_v181_reconciled_census WHERE id=?',(i,)).fetchall()
 need(len(row)==1 and json.loads(row[0][0])['reference']=='insano'+chr(9)+'adj','separate adjective scope was lost')
 other_pin=sha256(row[0][0].encode()).hexdigest()
 n=copy.deepcopy(parent['native']); reduced={}
 for p in n:
  k0=p['source'];reduced[k0]={}
  for k,(j,_) in c.items():
   old_a,old_b=p['observations'][k],p['cleaned'][k]
   a=[r for r in old_a if any(j.fullmatch(s.normal(w)) for w in r[1:-1])]
   b=[r for r in old_b if j.fullmatch(s.normal(r[1]))]
   reduced[k0][k]=dict(old_observations=len(old_a),new_observations=a,old_approved=len(old_b),new_approved=b)
   p['observations'][k]=a;p['cleaned'][k]=b
 q=v.compile(db,n)
 models=[z for z in q['models'] if z['model'] in {a[2] for a in N.values()}]
 return dict(models=models,skipped={m:q['waiting'][m] for _,_,m,_ in N.values() if m in q['waiting']},
             parent_native_sha256=PIN,additional_insano_adjective_census_sha256=other_pin,targets={k:{'anchored':p.pattern,'exact_census_sha256':h} for k,(p,h) in c.items()},
             selected_witnesses=reduced,effective_source_caps={k:q['source_envelopes'][k] for k in N},global_certified=False)
if __name__=='__main__':
 db,parent,out=map(Path,sys.argv[1:])
 with v.ro(db) as cx:y=proof(cx,parent)
 out.write_text(J(y)+'\n')
 print([(x['model'],x['F'][0],x['effective_max']) for x in y['models'] if x['rank_table']==RANKS[0]])
 print(y['skipped'])
