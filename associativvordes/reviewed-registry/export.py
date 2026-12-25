import argparse,collections,json,hashlib
from pathlib import Path
from registry import ro,route,hybrid
def export(db,dest):
 c=ro(db);dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
 def write(p,x): (dest/p).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
 fs=list(c.execute('select id,form,meaning from target order by form'));langs=[a[0] for a in c.execute('select id from language order by id')];m={'schema':1,'families':fs,'languages':langs,'coverage':{'bound':8188,'historical_leads_not_confirmed':697,'weak_reading_paths':4329,'source_national_rows':5831,'source_explicit_scope_dispositions':456},'hybrid':{f:hybrid(c,f) for f,_,_ in fs}}
 for l in langs:
  data={}
  for f,_,_ in fs:
   d=route(c,f,l);rows=d['registry'];p=d['primary_readings']
   leads=list(c.execute('select id,word,source_pos from historical_lead where et_family=(select form from target where id=?) and lang=? and correction in ("retained","restored_new_frequency","added") and working_status="development" and source_pos in ("noun","verb") order by id',(f,l)))
   nat=list(c.execute('select coalesce(disposition,record_status),count(*) from original_national where family=? and lang=? group by 1 order by 1',(f,l)))
   evidence={i:{'checks':list(c.execute('select criterion,passed,evidence from check_fact where reading=? order by criterion',(i,))),'freq':c.execute('select method,lo,hi,evidence from sense_frequency where reading=?',(i,)).fetchone()} for i,*_ in p}
   app=list(c.execute('select pos,applicable,evidence from applicability where family=? and lang=? order by pos',(f,l)))
   if rows or p or leads or nat or app or d['status'] not in ('unresolved','element_unreviewed'):data[f]={'status':d['status'],'r':[[x['id'],x['word'],x['sense'],x['model']] for x in rows],'p':p,'e':evidence,'app':app,'c':leads,'n':nat}
  write(l+'.json',data)
  write(l+'.weak.json',list(c.execute('select family,lemma_id from weak_path where lang=? order by family,lemma_id',(l,))))
 write('manifest.json',m)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('db');p.add_argument('dest');a=p.parse_args();export(a.db,a.dest)
