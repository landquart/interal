"""Recompute exact historical roster certificates on a read-only D257 index."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
d=Path(__file__).parent/'evidence'; dbfile=Path(sys.argv[1]); db=sqlite3.connect(dbfile.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool'; O='stage643_owner_postroot_batch_model_split'
C='stage643_v181_reconciled_census'
def replay(file,*paths):
 return json.loads(subprocess.check_output([sys.executable,str(d/file),str(dbfile),*[str(d/x) for x in paths]]))
def lock(t,w,ks,pin):
 v,=db.execute('select payload from '+t+' where '+w,ks).fetchone()
 assert hashlib.sha256(v.encode()).hexdigest()==pin,(t,w,ks,pin)
 return [t,w,list(ks),pin]
def row(t,m,w,F,upper,rh,qh,ee,ll,detail):
 assert upper<F[0]
 return dict(rank_table=t,model=m,winner=w,F=F,live_rank_sha256=rh,live_q_sha256=qh,
             live_edges=ee,archive_locks=ll,recorded_only=True,coverage_complete=False,
             global_certified=False,maximum_possible_F=upper,proof=detail)
rec=replay('recession.py','recession-bnc.json.gz','recession-uk.json.gz','cedural-d245.json','recession-native.json')
rows=[]
for p in rec['rows']:
 t=p['rank_table'];old='stage643:model:ced:en:prefix:back:re';m=p['model']; li=[]
 for tb,pin in sorted(p['archived'].items()):li.append(lock(tb,'rank_table=? AND model=?',(t,old),pin))
 li.extend([lock(O,'legacy_model=?',(old,),p['owner_event_sha256']), lock(Q,'rank_table=? AND model=?',(t,old),p['predecessor_q_sha256'])])
 for y in p['source_proofs']:
  ref=y['archived_edge'][1]; pin=y.get('census_sha256',y.get('source_census_sha256'))
  if pin:
   li.append(lock(C,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:ced' AND json_extract(payload,'$.reference')=?",(ref,),pin))
 src=rec['internal_scope_reconciled_to_same_D245_proof']
 if any(z[0]=='internal' for z in p['archived_full_comparator_roster']):
  for tb,k,srcfield,pin in [('intake_identity','id','scope','intake_sha256'),('residual','id','scope','residual_sha256'),('ipm_lexeme','id','lexeme','ipm_scope_sha256'),('stage643_frequency_replay','lexeme_id','lexeme','replay_sha256')]:
   li.append(lock(tb,k+'=?',(src[srcfield],),src[pin]))
 rows.append(row(t,m,p['winner'],p['F'],p['maximum_possible_F'],p['live_rank_sha256'],p['live_q_sha256'],p['old_live_edges'],li,p))
# Acclamation appended below from separate exact reproducible review.
a=replay('acclamation.py','acclamation-native.json.gz')
m='stage643:model:clam:en:latin-pivot:acclamatio'
old='stage643:model:clam:en:prefix:direction:ad'
p=a['models'][m]; assert p['status']=='exact_recorded_scope_alternate_routes_only'
h0=p['exact_dictionary_contrasts']['acclaimer\tnoun']['slots'][1]['holds'][0]
for t,s in sorted(p['projections'].items()):
 li=[]
 for tb,sha in sorted(s['old_archives'].items()):li.append(lock(tb,'rank_table=? AND model=?',(t,old),sha))
 li.extend([lock(O+'_history','legacy_model=? AND revision=?',(old,p['owner_revision']),p['owner_event_SHA']),
            lock(Q,'rank_table=? AND model=?',(t,old),s['predecessor_current_SHA']),
            lock(h0['table'],'model=? AND reference=? AND reading=?',(h0['model'],'acclaimer\tnoun',h0['key']),h0['sha256'])])
 for ref,v in sorted(p['exact_dictionary_contrasts'].items()):li.append(lock(C,'id=?',(v['census_key'],),v['census_sha256']))
 for v in p['current_bindings'].values():li.append(lock('membership','id=?',(v['scope'],),v['record_sha256']))
 assert len(s['all_old_edges'])==3 and {e[1] for e in s['all_old_edges']}==set(p['routes'])
 floor=5.161740599137098
 document=dict(s,exact_alternate_routes=p['routes'],protected_prior_scope_preserved=p['preserved_hold'],publisher_snapshots=a['publisher_snapshots'])
 rows.append(row(t,m,'et11:lexeme:2724',[floor,floor],0.,s['live_rank_SHA'],s['live_pool_SHA'],[],li,document))
tr=replay('transcription.py','transcription-bnc.json.gz','transcription-uk.json.gz','transcription-lexical.json.gz')
for p in tr['rows']:
 t=p['rank_table'];old='stage643:model:scrib:en:prefix:across:trans';m=p['model']; li=[]
 for tb,pin in sorted(p['archived'].items()):li.append(lock(tb,'rank_table=? AND model=?',(t,old),pin))
 li.extend([lock(O+'_history','legacy_model=? AND revision=164',(old,),p['owner_event_sha256']), lock(Q,'rank_table=? AND model=?',(t,old),p['predecessor_q_sha256'])])
 for y in p['source_proofs']:
  li.append(lock(C,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:scrib' AND json_extract(payload,'$.reference')=?",(y['edge'][1],),y['census_sha256']))
 rows.append(row(t,m,p['winner'],p['F'],p['maximum_possible_F'],p['live_rank_sha256'],p['live_q_sha256'],p['old_live_edges'],li,p))
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
