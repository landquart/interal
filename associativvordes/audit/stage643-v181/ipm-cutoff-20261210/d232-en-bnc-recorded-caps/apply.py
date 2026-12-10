"""Narrow exact named external comparison envelopes with the admitted model roster untouched."""
import collections,json,os,shutil,sqlite3,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,need,sha,logical_hash,RANKS
PARENT='4fc1330352d50969f9ada3ca9583ba010f91bf094ae3a12756524c83d514c0c1'
PROOF='88f6efd38375caab447fa41fceaf6e6ad0205099104727c5e1eabd9a76dfe173'
POOL='stage643_current_recorded_pool'
LEDGER='stage643_exact_en_external_bnc_caps_d232'
PARENT_TABLES={POOL,*RANKS,'binding','ipm_lexeme','ipm_lexeme_source','model','stage643_frequency_replay','stage643_membership_ipm','stage643_exact_de_dlex_lexical_lowers_d231'}
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
def get(db,t,wh,*args):
 r,=db.execute(f'SELECT payload FROM {t} WHERE {wh}',args).fetchall();return json.loads(r[0])
def run(base,parent,proof,out,receipt):
 need(not out.exists() and not receipt.exists(),'no output overwrite')
 old=sha(base);p=json.loads(parent.read_text())
 need(p['physical_sha256']==old and p['logical_sha256']==PARENT,'parent receipt lock')
 need(sha(proof)==PROOF,'replayed proof checksum lock')
 e=json.loads(proof.read_text())
 rows=e['models']; models={z['model'] for z in rows}; edits={(z['rank_table'],z['model']):z for z in rows}
 need(not e['global_certified'] and e['strict_winner_delta']==0 and len(rows)==len(edits)==26 and
    set(edits)=={(t,m) for t in RANKS for m in models},'recorded projection roster')
 count=0
 with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('pragma foreign_keys=on')
   db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
   need(logical_hash(db,PARENT_TABLES)==PARENT,'parent logical lock')
   db.execute(f'CREATE TABLE {LEDGER}(rank_table TEXT NOT NULL,model TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(rank_table,model)) WITHOUT ROWID')
   for (t,m),z in sorted(edits.items()):
    r=get(db,t,'model=?',m);q=get(db,POOL,'rank_table=? AND model=?',t,m)
    floor=q['representative_F_lower']; need(floor==z['documented_floor'] and r[STRICT] is None and
        q['strict_recorded_representative'] is None and not q['global_certified'],'scope drift')
    touched={x['ref']:x for x in z['frequencies']}
    needs_names={x[0] for x in r['open_external_competitors']}
    need(set(touched)<=needs_names,'current external rank rows absent')
    for edge in q['recorded_competitors']:
     if edge[0]=='external' and edge[1] in touched:
      x=touched[edge[1]]
      need(edge==x['previous'] and 0<x['new_F_upper']<floor<=edge[-1] and x['bnc_upper']>0,'non-strict or mismatched comparison')
      edge[-1]=x['new_F_upper'];count+=1
    r['open_external_competitors']=[x for x in r['open_external_competitors'] if x[0] not in touched]
    q['unbounded_or_overlapping_recorded_competitors']=[x for x in q['recorded_competitors'] if x[-1]>=floor]
    need(q['unbounded_or_overlapping_recorded_competitors']==z['remaining_recorded_overlaps'] and
         q['status']==r['current_recorded_pool_status']=='recorded_competitor_not_strictly_bounded',
         'must preserve real remaining blocker')
    db.execute(f'update {t} set payload=? where model=?',(J(r),m))
    db.execute(f'update {POOL} set payload=? where rank_table=? and model=?',(J(q),t,m))
    db.execute(f'insert into {LEDGER} values(?,?,?)',(t,m,J(dict(proof=z,current_comparators=q['recorded_competitors'],archived_unchanged=True))))
   db.commit()
   need(count==42 and db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
   diffn={POOL:2*len(models),**{t:len(models) for t in RANKS}}
   for t, in db.execute("select name from orig.sqlite_master where type='table'"):
    for a,b in (('main','orig'),('orig','main')):
     diff=f'SELECT * FROM {a}."{t}" EXCEPT SELECT * FROM {b}."{t}"'
     if t in diffn:need(db.execute(f'SELECT count(*) FROM ({diff})').fetchall()==[(diffn[t],)],'unexpected edits '+t)
     else:need(db.execute(f'SELECT 1 FROM ({diff}) LIMIT 1').fetchone() is None,'unexpected changes '+t)
   totals={t:db.execute(f"SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL",(t,)).fetchone()[0] for t in RANKS}
   need(totals==p['scoped_winner_totals'],'no strict rank count change')
   logical=logical_hash(db,{*diffn,LEDGER})
  os.replace(v,out)
 need(sha(base)==old,'no base mutation')
 res=dict(logical_sha256=logical,physical_sha256=sha(out),proof_sha256=sha(proof),source_external_edge_updates=count,
          changed_models=len(models),new_scoped_winners=0,scoped_winner_totals=totals,scoped_national_winner_totals=p['scoped_national_winner_totals'],
          complete=False,global_certified=False,production_changed=False,member_or_frequency_writes=0)
 receipt.write_text(J(res)+'\n');print(J(res))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
