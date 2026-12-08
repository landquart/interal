"""Model formation for two separate Alternativhypothese slots, not admission."""
import argparse,gzip,hashlib,json,shutil,sqlite3
from pathlib import Path
import apply_exact_suffix as common
from apply_exact_suffix import H,J,ro,req,sha
T='stage643_conditional_alternativhypothese_exact_formation_20261208'
B='8014c121c040cd820538a0853467030ea97734d9cf3933321456586efcea92f1'
Q='24f6611328222c3d7faec019fb9149b73ce62290da1f6428506e9a7179d05a26'
R='Alternativhypothese\tnoun'
M='stage643:model:alter:de:latin-pivot:alternus'
ID='et11:membership:1728'
PRIMARY='83ebbeb7c58c6bf7a6ed901591b2bc5fb82252cf2c43e493f90bced259b4f46d'
PARENT='adf7462d723851d2aee2e1d57ee87607df87a5a5a2fce64904bd2d69fae6f167'
WHY=('In the formal research sense, the hypothesis posits the alternative to the null hypothesis. The adjective still designates another possibility, as the confirmed German parent does.',
     'The explanation is explicitly presented as an alternative to an existing conjecture. This selects the same alternative-as-another-possibility adjective, not a homonymous first component.')
def validate_source(s):
 req(s['raw_sha256']==PRIMARY and (s['word'],s['pos'])==('Alternativhypothese','noun'),'not the exact typed child article')
 req(s['etymology_texts']==['Determinativkompositum, zusammengesetzt aus alternativ und Hypothese'] and s['etymology_links']==[['Determinativkompositum','Determinativkompositum'],['alternativ','alternativ'],['Hypothese','Hypothese']],'ambiguous compound structure')
 req(len(s['senses'])==2 and all(not (a['id'] or a['alt_of'] or a['form_of']) and len(a['glosses'])==1 for a in s['senses']),'unexpected source scope')
 req('Nullhypothese' in s['senses'][0]['glosses'][0] and 'als Alternative' in s['senses'][1]['glosses'][0],'semantic scope changed')
def build(base,queue):
 req(sha(base)==B and sha(queue)==Q,'wrong exact conditional input')
 a=json.loads((Path(__file__).parent/'source-article.json').read_text());validate_source(a)
 q=[]
 with gzip.open(queue,'rt')as f:
  for x in map(json.loads,f):
   if x['language']=='de':q.append(x)
 req(len(q)==2 and {x['source'][2] for x in q}=={0,1} and {x['reference'] for x in q}=={R},'not two exact pending readings')
 out={}
 with sqlite3.connect(ro(base),uri=True)as c:
  p,m=c.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(ID,)).fetchone()
  z=json.loads(p)
  req(H(z)==PARENT and m==M and z['documented_first_component']=='-n(us)' and z['authority']=='exact_confirmed_archive_scope' and z['word']=='alternativ','active proved parent changed')
  for x in q:
   d=x['source'];i=d[2]
   req(d==[a['source_edition'],a['physical_line'],i,PRIMARY,a['senses'][i]['id']],'source slot mismatch')
   cs=json.loads(c.execute('select payload from stage643_v163_reconciled_census where id=?',(x['census_key'],)).fetchone()[0])
   req((cs['language'],cs['family'],cs['reference'])==('de',z['family'],R) and len(cs['slots'])==2 and not cs['supplementary_slots'],'census boundary changed')
   exact=[s for s in cs['slots'] if s['source']==d]
   req(exact==[x['slot']] and x['slot']['status']=='undecided' and not x['slot']['holds'] and x['slot']['glosses']==a['senses'][i]['glosses'],'new conflicting or protected source slot')
   req((x['slot'].get('conditional_formation') or {}).get('model')==M and x['slot'].get('v156_structural_model') in (None,M),'conflicting existing route')
   roles=x['prior_roles']
   req(len(roles)==1 and roles[0]['model']==M and roles[0]['table']=='stage643_v53_exact_grammar_and_technical_national_cohorts' and roles==cs['all_prior_source_roles'],'cross-edition role conflict')
   r=roles[0]
   old=c.execute('select payload from stage643_v53_exact_grammar_and_technical_national_cohorts where model=? and reference=? and reading=?',(M,R,r['key'])).fetchall()
   req(len(old)==1 and hashlib.sha256(old[0][0].encode()).hexdigest()==r['sha256'],'earlier proof payload changed')
   rank=[]
   for rt in ('stage643_model_rank','stage643_working_rank'):
    pr=json.loads(c.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(rt,M)).fetchone()[0])
    req((pr['language'],pr['family'])==('de',x['family']),'incompatible rank model')
    v=[s for s in pr['recorded_competitors'] if s[:2]==['external',R]]
    req(len(v)==1,'membership or frequency record required');rank.extend(v)
   req(rank[0]==rank[1],'rank mirrors differ')
   k=H(['de',x['family'],R,d])
   out[k]=dict(census_key=x['census_key'],source=d,source_kind=x['source_kind'],family=x['family'],language='de',reference=R,model=M,first_component='-n(us)',
               parent_anchor=ID,parent_payload_sha256=PARENT,source_receipt_sha256=H(a),prior_edition_role=r,interpretation=WHY[i],explicit_formation=a['etymology_texts'][0],
               original_slot_sha256=H(x['slot']),status='documented_formation_admission_separate',kind='formation_evidence_for_exact_current_source_slot',
               membership_admitted=False,frequency_changed=False,rank_changed=False)
 return out
def main():
 p=argparse.ArgumentParser()
 for n in ('base','queue','output','audit'):p.add_argument('--'+n,type=Path,required=n in ('base','queue'))
 a=p.parse_args(); e=build(a.base,a.queue)
 if a.output:
  req(not a.output.exists(),'no overwrite');temp=a.output.with_suffix('.tmp');req(not temp.exists(),'stale temp')
  shutil.copyfile(a.base,temp)
  try:
   with sqlite3.connect(temp) as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v)) for k,v in sorted(e.items())])
   temp.replace(a.output)
  finally:temp.unlink(missing_ok=True)
 n=None
 if a.audit:
  common.T=T;n=common.audit(a.base,a.audit,e)
 print(J(dict(baseline_sha256=B,proofs=e,tables_audited=n,output_sha256=sha(a.output or a.audit) if a.output or a.audit else None)))
if __name__=='__main__':main()
