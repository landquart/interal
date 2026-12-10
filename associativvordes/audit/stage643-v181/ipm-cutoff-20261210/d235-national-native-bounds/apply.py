"""Apply source-pinned, independently replayed EN/DE/RU lexical bounds to D234."""
import argparse,collections,gzip,json,sys,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine_adapter import J,need,sha,apply,RANKS,logical_hash
from reconcile_national import reconcile_rank_scope,LEDGER,POOL
BASE='ae0489e8818fbcd3c99adc7497f3e21b5ef8adb0f1c56f0dca4282506e3e6032'
LOGIC='68c5d9b388aebf9c7465fa012246149b5eee15774d6ea074134b76ee4a9bed91'
PARENT_LEDGER='stage643_ipm_romance_verified_merge_d234'
REV='d235-national-bnc-hermit-sharoff-recorded-bounds'
DE='de/hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'
PINS={'en':'6b455050465961d171da8d39bff57ed420df92acbb19ff9f8575d35ec1393a42','de':'89a766adee8ab7a26b38c55b607de9877fee5635d00e9bf3b61a13fae2500bc3','ru':'26601bab6f29d867a5239cbf075a3c581f3a09cf9558504716b96d10cd667f78'}
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def load(p):return json.loads(p.read_bytes())
def run(a):
 par=load(a.parent)
 need(sha(a.base)==BASE==par['physical_sha256'] and LOGIC==par['logical_sha256'],'D234 artifact lock')
 for name,p in [('en',a.en),('de',a.de),('ru',a.ru)]:need(sha(p)==PINS[name],'source proof lock '+name)
 p_en,p_de,p_ru=map(load,(a.en,a.de,a.ru))
 need(len(p_en['rows'])==21 and len(p_ru)==8 and p_en['pins']['base']==p_de['parent_db_sha256']==BASE,'evidence census / parent')
 need(sha(a.manifest)=='b4991db74c122eace8a6eecf1c565da32a78b61f63a0b5ad5e6ab37cc501b074','historical source manifest lock')
 guard_tables={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,PARENT_LEDGER,'model'}
 with ro(a.base) as c:
  need(logical_hash(c,guard_tables)==LOGIC,'D234 logical state')
  all_sources={s:(h,l) for s,h,l in c.execute('SELECT id,sha256,language FROM ipm_source')}
  m=load(a.manifest)
  active=[]
  def add(x):
   i,s=x['lexeme'],x['source']
   r=c.execute('SELECT ipm_lower,ipm_upper,lexical_point_ipm,state,language,word,evidence FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',(i,s)).fetchone()
   need(r and r[4:6]==(x['language'],x['word']) and not json.loads(r[-1])['conflicts'] and r[2] is None,'prior canonical source row')
   if 'prior' in x:need(list(r[:4])==x['prior'],'prior source interval drift')
   x['prior']=list(r[:4]);l,h,_=x['new']
   need(h>l>=r[0] and (r[1] is None or h<=r[1]) and x['new'][2] is None,'only rigorous nonpoint narrowing')
   need(all_sources[s]==(x['approved_sha256'],x['language']) and m[s]['adapted_sha256']==x['approved_sha256'],'approved source digest')
   x.update(state=REV,revision=REV);active.append(x)
  for z in p_en['rows']:
   need(z['source_before'][z['source']]==[0,None] and not z['sense_IPM_certified'] and z['positive_exact_count']>0,'EN replay scope')
   add(dict(lexeme=z['lexeme_id'],source=z['source'],language='en',word=z['word'],new=[0.,float(z['IPM'][1]),None],
     approved_sha256=p_en['pins']['approved'],original_sha256=p_en['pins']['native'],proof=z))
  for z in p_ru:
   need(z['proof']['source_native_recorded_scope_only'] and not z['proof']['sense_IPM_certified'],'RU replay scope');add(z)
  i=c.execute("SELECT lexeme_id FROM ipm_scope WHERE kind='binding' AND id=?", (p_de['scope'],)).fetchall()
  need(len(i)==1 and p_de['source']==DE and not p_de['rank_allowed'] and not p_de['sense_IPM_certified'],'DE exact binding and continued coverage hold')
  add(dict(lexeme=i[0][0],source=DE,language='de',word='Interaktion',new=[*p_de['IPM'],None],
    approved_sha256=p_de['input_hashes']['clean'],original_sha256=p_de['input_hashes']['raw'],proof=p_de))
  expected={(x['lexeme'],x['source']):x for x in active}
  need(len(active)==len(expected)==30,'duplicate keys')
 a.out.mkdir(exist_ok=False,parents=True)
 patch=a.out/'bounds.jsonl.gz'
 with patch.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as f:
  for k,x in sorted(expected.items()):f.write((J(x)+'\n').encode())
 audit=dict(base_sha256=BASE,source_manifest_sha256=sha(a.manifest),correction_sha256=sha(patch),corrections=30,
   sources={s:dict(changed=n) for s,n in sorted(collections.Counter(x['source'] for x in active).items())},
   evidence={l:sha(p) for l,p in [('en',a.en),('de',a.de),('ru',a.ru)]},complete=False)
 ap=a.out/'source-audit.json';ap.write_text(J(audit)+'\n')
 def auditcheck(x,ma,_):need(x==audit and ma==m,'audit drift')
 def rowcheck(x,r,cfg,ma,au,db):need(x==expected[x['lexeme'],x['source']] and list(r[:4])==x['prior'],'exact prior replay')
 out=a.out/'D235.sqlite'
 first=apply(a.base,patch,ap,a.manifest,out,a.out/'source-staging-receipt.json',policy=dict(base=BASE,ledger=LEDGER,revision=REV,audit=auditcheck,row=rowcheck))
 need(first['unknown_upper']==par['unknown_after']-29 and first['source_points']==par['source_points'] and first['legacy_F_recomputed_without_source_changes']==0,'source stage uncertainty ledger')
 stats,updates,mismatch,digest=reconcile_rank_scope(a.base,out,{x['lexeme'] for x in active})
 with ro(out) as c:
  q=c.execute('SELECT rank_table,json_extract(payload,\'$.status\'),json_extract(payload,\'$.strict_recorded_representative\') FROM '+POOL+' WHERE model=?',(p_de['model'],)).fetchall()
  need(len(q)==2 and all(r[1:] == ('coverage_recheck_required',None) for r in q),'AG Interaktion coverage was not established')
  new=c.execute('SELECT F_lower,F_upper FROM ipm_lexeme WHERE id=?',(i[0][0],)).fetchone()
  need(new is not None and all(abs(x-y)<1e-10 for x,y in zip(new,p_de['F'])),'DE prospective F sanity')
  residual=[dict(source=s,language=l,unknown=n) for s,l,n in c.execute('SELECT source_id,language,count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL GROUP BY source_id,language ORDER BY source_id')]
  need(sum(x['unknown'] for x in residual)==first['unknown_upper'],'residual tally')
  national={t:c.execute("SELECT count(*) FROM "+POOL+" WHERE rank_table=? AND json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL",(t,)).fetchone()[0] for t in RANKS}
 summary=dict(corrected_source_pairs=len(active),by_language={'en':21,'ru':8,'de':1},source_pairs=first['source_pairs'],
   unknown_before=par['unknown_after'],unknown_after=first['unknown_upper'],source_points=first['source_points'],exact_F=first['exact_F'],
   physical_sha256=sha(out),logical_sha256=digest,rank_status=stats,model_payload_updates=updates,model_payload_holds=mismatch,
   scoped_national_winner_totals=national,integrity_check='ok',foreign_key_check='ok',production_changed=False,global_certified=False,complete=False)
 for name,p in [('parent.json',summary),('integration-receipt.json',summary),('remaining.json',residual)]: (a.out/name).write_text(J(p)+'\n')
 print('D235',J(summary),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','parent','en','de','ru','manifest','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
