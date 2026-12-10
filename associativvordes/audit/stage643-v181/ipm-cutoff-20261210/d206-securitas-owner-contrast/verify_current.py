"""Reconcile the strict recorded child, retaining all predecessor rivals."""
from hashlib import sha256
from pathlib import Path
import collections,json,sqlite3,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,need,sha,RANKS
POOL='stage643_current_recorded_pool'
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
GOOD='unique_in_documented_and_current_recorded_pool'
P='stage643:model:cur:en:prefix:apart:se'
M='stage643:model:cur:en:latin-pivot:securitas'
OLD='stage643_original_cap_model_disposition'
FROZEN='aa657b00cb970c12e8f5d8d1577dc813def3b76d740ff0ab5af5742579366724'
OTHER={
 'stage643_archive_head_disposition':('cd50c3f763480b08d8ef0f209dccad22ab7da3329012b0644ca5ef5af8be880d','07575a92575e35478f9c77967d226af866233208af904806f260e4d4afad24a3'),
 'stage643_archive_POS_disposition':('30ab79ddb25431f7b2e1c182e89e77f082b7f401888226accb2dc9fc5dc49a6e','ceaf598828add23c2ff677390ef1650f40137c11cc1e9656502a1a30ad97aad9'),
}
def ro(p):
 return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def get(db,q,args):
 z=db.execute(q,args).fetchall();need(len(z)==1,'missing or duplicate immutable row')
 return json.loads(z[0][0])
def h(s):return sha256(s.encode()).hexdigest()
def compile(db,path):
 need(sha(path)==FROZEN,'complete archived language source proof checksum')
 y=json.loads(path.read_text())
 ex=y['exact_source']
 need([(z['pos'],len(z['senses'])) for z in ex['sure']]==[('adj',6),('adv',2),('intj',3)]
      and all('from Latin sēcūrus' in z['etymology_text'] and 'seür' in z['etymology_text'] for z in ex['sure'])
      and len(ex['sure-handed'])==1 and ex['sure-handed'][0]['etymology_text']=='From sure + handed.'
      and len(ex['sure-handed'][0]['senses'])==3 and ex['surehanded'][0]['senses'][0]['alt_of'][0]['word']=='sure-handed'
      and any('sēcūritās' in z['etymology_text'] for z in ex['security']+ex['surety']),'historical exact formation contrast')
 sq="SELECT revision,payload FROM stage643_owner_postroot_batch_model_split_history WHERE legacy_model=? ORDER BY revision"
 hist=db.execute(sq,(P,)).fetchall()
 need([(r,h(p)) for r,p in hist]==[(128,y['owner_model_split_payload_sha256'])],'later or missing owner event')
 case=json.loads(hist[0][1]); owners=y['active_owner_partitions']
 need(case['exact_scope_routing']==owners and owners=={'et11:membership:3332':P,'et11:membership:3337':M}
      and case['authority']=='user_direct_correction','exact owner partition')
 scopes={}
 for s,m in owners.items():
  b=db.execute('''SELECT b.model_id,m.lexeme_id,m.sense_id,i.word,b.F_lower,b.F_upper,b.typed_frequency
                    FROM binding b JOIN membership m ON b.membership_id=m.id
                    JOIN lexical_identity i ON i.id=m.lexeme_id WHERE m.id=?''',(s,)).fetchall()
  lk=case['original_admitted_binding_locks'][s]
  need(len(b)==1 and b[0][:4]==(m,lk['lexeme'],lk['sense'],lk['word']),'live exact member scope')
  scopes[s]=list(b[0])
 for m in owners.values():
  need({s for s, in db.execute('SELECT membership_id FROM binding WHERE model_id=?',(m,))}=={s for s,x in owners.items() if x==m},
       'unexpected member additions')
 need(not db.execute('SELECT 1 FROM suspended_experimental_binding WHERE model_id=?',(M,)).fetchone(),'owner scope not active')
 for t in ('residual','direct_model_review','direct_preferred_model'):
  need(not db.execute(f'SELECT 1 FROM {t} WHERE instr(payload,?)>0 LIMIT 1',('"'+M+'"',)).fetchone(),'unaccounted held scope')
 census={}
 for id,r in db.execute('SELECT id,payload FROM stage643_v181_reconciled_census WHERE instr(payload,?)>0',('"'+M+'"',)):
  v=json.loads(r)
  need(v['language']=='en' and v['family']=='et11:family:cur','exact prior source row namespace')
  census[v['reference']]=[id,h(r)]
 out=[];F=[88.69081922236529]*2;w='et11:lexeme:3337'
 for j,t in enumerate(RANKS):
  f=y['rank_projections'][t];old=f['archive_comparators'];p=f['parent_comparators'];a=f['child_comparators']
  for table,values,expected,owner in ((OLD,old,f['archive_payload_sha256'],P),
    (POOL,p,f['current_parent_payload_sha256'],P),(POOL,a,f['current_child_payload_sha256'],M),
    *[(tab,old,ids[j],P) for tab,ids in OTHER.items()]):
   v=db.execute(f'SELECT payload FROM {table} WHERE rank_table=? AND model=?',(t,owner)).fetchall()
   need(len(v)==1 and h(v[0][0])==expected and json.loads(v[0][0])['recorded_competitors']==values,'archive or live roster changed')
  need(collections.Counter(map(tuple,old))==collections.Counter(map(tuple,p+a))
       and json.loads(case['original_rank'][t][1])['recorded_competitors']==old
       and all(e[0]=='external' and e[1] for e in old),'all predecessor edges must stay accounted')
  # Even unpublished/scope-held records here are compared at their old upper,
  # on the assumption they all become eligible. Nothing depends on excluding them.
  refs={e[1] for e in old}
  need(set(census)<=refs,'unbounded extra candidate within exact census')
  exceptions=f['parent_retained_over_floor_bare']
  need(exceptions==[e for e in old if e[-1]>=F[0]] and {e[1] for e in exceptions}=={'sure','sure-handed'} and all(e in p for e in exceptions),
       'archive high competitor needs a distinct documented route')
  maximum=max(e[-1] for e in old if e not in exceptions)
  r=get(db,f'SELECT payload FROM {t} WHERE model=?',(M,))
  need(r[FLAG] and r[STRICT] is None and not r['open_internal_competitors'] and not r['open_prior_competitors']
       and sorted(map(tuple,r['open_external_competitors']))==sorted((e[1],e[2]) for e in a)
       and r['documented_candidates']==[dict(F=F,lexeme=w,word='security',typed_frequency=True)]
       and r['documented_representative']==w and r['possible_documented_representatives']==[w]
       and r['frequency_bounds']==F and maximum<F[0],'child rank gates')
  out.append(dict(rank_table=t,model=M,winner=w,F=F,maximum_possible_F=maximum,current_retained=a,
                  parent_exact_roster=p,archive_all=old,census_pins=census,
                  documented_other_historical_route_kept_on_parent=exceptions))
 return dict(models=out,global_certified=False,source_frozen_sha256=FROZEN,owner_scope=scopes)
if __name__=='__main__':
 db,frozen,out=map(Path,sys.argv[1:])
 with ro(db) as c:y=compile(c,frozen)
 out.write_text(J(y)+'\n');print([(z['model'],z['F'][0],z['maximum_possible_F']) for z in y['models']])
