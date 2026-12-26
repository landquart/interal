"""Offline high-level entrypoint regression. Paths/flags same as verify_candidate.py (no --request)."""
import sys,subprocess,tempfile,json,time,hashlib
from pathlib import Path
def main():
 with tempfile.TemporaryDirectory() as t:
  args=[sys.executable,str(Path(__file__).with_name('verify_candidate.py')),*sys.argv[1:],'--cache',t+'/cache.db']
  def ask(z,extra=()):
   cp=subprocess.run(args+list(extra)+['--request',json.dumps(z,ensure_ascii=False)],check=True,text=True,capture_output=True);v=json.loads(cp.stdout);assert v['ok'];return v['result'],v['query_ms']
  def z(l,f,target,word=None,**kw):return dict(kind='verify',lang=l,family=f,target=target,**({'word':word} if word is not None else {}),**kw)
  for l,f,tg,w in [('ru','alter','другой','безальтернативный'),('en','memor','помнить','rememorize')]:
   q=z(l,f,tg,w);a,ms=ask(q);b,ms2=ask(q);vv=[x for r in b['rows'] for x in r['readings'] if x['status']=='confirmed'];assert vv and all(x['semantic_cache_hit'] for x in vv) and a['distinct_confirmed_on_page']==b['distinct_confirmed_on_page'];print(w,a['total'],a['distinct_confirmed_on_page'],ms,ms2,flush=True)
  a,_=ask(z('en','king','монарх','disking'));assert any(u['status']=='incompatible' for r in a['rows'] for u in r['witness_guards']) and not any(a['distinct_confirmed_on_page'].values())
  a,_=ask(z('en','port','нести, переносить','port',v5_family='ety:bf9fd8af6f40'));assert any(u.get('guards') for r in a['rows'] for u in r['witness_guards'])
  a,_=ask(z('it','vol','желать','volare',v5_family='ety:f41b9a542434'));assert a['donor_witnesses'][0]['status']=='incompatible'
  q=z('ru','alter','другой',v5_family='family:alter',limit=1);a,_=ask(q);b,_=ask(dict(q,offset=1));assert a['next_offset']==1 and b['next_offset']==2 and a['total']==b['total'] and a['rows'][0]['address']!=b['rows'][0]['address']
  q=z('it','tex','ткать','tessere',v5_family='family:tex');a,_=ask(q);assert any(x.get('claim',{}).get('kind')=='primary' and x['status']=='confirmed' for x in a['registry_readings']['tessere'])
  f=Path(t)/'r.json';f.write_text('{"1":{"tessere":80}}');m=Path(t)/'m.json';m.write_text(json.dumps({'format':'local-scope-frequency/1','supersedes':['IMC'],'sources':[{'type':'rank_ipm','file':f.name,'id':'test','language':'it','category':'mixed','complete':False,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}]}));b,_=ask(q,['--frequency-manifest',str(m)]);assert any(x.get('claim',{}).get('kind')=='primary' and x['semantic_cache_hit'] and x['status']=='insufficient_evidence' and not x['frequency_cache_hit'] for x in b['registry_readings']['tessere'])
  print('PASS independent processes, scoped homonyms/inflection, pagination, frequency-only invalidation.')
if __name__=='__main__':main()
