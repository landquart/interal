"""Rejoin two exact existing documentary roles without reopening their words or sibling senses."""
import argparse,collections,gzip,hashlib,json,re,shutil,sqlite3
from pathlib import Path
import apply_exact_suffix as common
from apply_exact_suffix import H,J,ro,req,sha
T='stage643_conditional_exact_late_english_roles_20261208'
P=Path(__file__).parent
CLASS={
 'ejectment\tnoun':('stage643_v98_exact_port_jac_and_formalis','documented_exact_original_donor_first_event','et11:family:jac'),
 'outcollaborate\tverb':('stage643_v121_exact_clam_data_labor_trah','documented_inherited_exact_con_laborare_source_reading','et11:family:labor')}
def slot_info(d,ref):
 if ref=='ejectment\tnoun':
  return [d[k] for k in ('source_archive_sha256','source_line','source_slot','source_line_sha256','source_sense')],d['exact_gloss']
 k=d['physical_source_reading'];s=k['slot']
 return [k['source_edition'],k['physical_line'],s['slot'],k['raw_sha256'],s['id']],s['glosses']
def build(base,queue):
 gate=json.loads((P/'gate.json').read_text())
 req((sha(base),sha(queue))==(gate['baseline'],gate['queue']),'projections drifted')
 with gzip.open(queue,'rt')as f:
  rows=[r for r in map(json.loads,f) if r['reference'] in CLASS and r['family']==CLASS[r['reference']][2]]
 req(len(rows)==len(CLASS),'exact historical roles no longer unique')
 out={}
 with sqlite3.connect(ro(base),uri=True)as c:
  rank=collections.defaultdict(list)
  for rt in ('stage643_model_rank','stage643_working_rank'):
   for model,raw in c.execute('select model,payload from stage643_current_recorded_pool where rank_table=?',(rt,)):
    z=json.loads(raw)
    for rec in z['recorded_competitors']:
     if rec[0]=='external' and rec[1] in CLASS:rank[rt,z['language'],z['family'],rec[1]].append((model,rec))
  for x in rows:
   ref=x['reference'];src=x['source']; fam=x['family']; table,classification,family=CLASS[ref]
   req(x['language']=='en' and x['source_kind']=='primary' and x['slot']['status']=='undecided' and not x['slot'].get('holds') and not x['slot'].get('form_of') and not x['slot'].get('alt_of'),'not an open primary exact reading')
   data=json.loads(c.execute('select payload from stage643_v163_reconciled_census where id=?',(x['census_key'],)).fetchone()[0])
   req((data['language'],data['family'],data['reference'])==('en',fam,ref) and [s for s in data['slots'] if s['source']==src]==[x['slot']],'typed reading changed')
   found=[]
   for link in x['prior_roles']:
    if link['table']!=table:continue
    for oldref,raw in c.execute(f'select reference,payload from {table} where model=? and reading=?',(link['model'],link['key'])):
     if oldref!=ref or hashlib.sha256(raw.encode()).hexdigest()!=link['sha256']:continue
     d=json.loads(raw)
     if d['classification']!=classification:continue
     req(d['lane']=='cond' and d['language']=='en' and d['pos']==ref.split('\t')[-1] and not d['membership_admitted'] and not d['frequency_changed'] and not d['rank_changed'],'historical role scope drift')
     source,gloss=slot_info(d['underlying_source'],ref)
     if source==src and gloss==x['slot']['glosses']:found.append(link)
   req(len(found)==1,'historical slot not identical or proof not unique')
   p=found[0]; m=p['model']
   req(c.execute('select count(*) from model where id=?',(m,)).fetchone()[0]==1,'retired historical model')
   scores=[rank[rt,'en',fam,ref] for rt in ('stage643_model_rank','stage643_working_rank')]
   req(scores[0]==scores[1] and len(scores[0])==1 and scores[0][0][0]==m,'current ranking no longer matches exact proof')
   out[H(['en',fam,ref,src])]=dict(census_key=x['census_key'],language='en',family=fam,reference=ref,source=src,source_kind=x['source_kind'],model=m,legacy_proof=p,
     classification=classification,original_slot_sha256=H(x['slot']),sibling_readings_unchanged=True,kind='exact_already_reviewed_role_relinked_not_new_research',
     status='documented_formation_admission_separate',membership_admitted=False,frequency_changed=False,rank_changed=False)
 return out
def main():
 p=argparse.ArgumentParser()
 for n in ('base','queue','output','audit'):p.add_argument('--'+n,type=Path,required=n in ('base','queue'))
 a=p.parse_args(); e=build(a.base,a.queue)
 if a.output:
  req(e and not a.output.exists(),'no supported proof or output exists');temp=a.output.with_suffix('.tmp');req(not temp.exists(),'stale temp')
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
 print(J(dict(baseline_sha256=sha(a.base),proofs=e,tables_audited=n,output_sha256=sha(a.output or a.audit) if a.output or a.audit else None)))
if __name__=='__main__':main()
