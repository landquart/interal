import json,os,hashlib,shutil,pathlib,subprocess,datetime
P=pathlib.Path;R=P(os.environ.get('GITHUB_WORKSPACE') or os.environ['INTERAL_REPO']);base=R/'associativvordes';s=P('staged');langs='en de fr es it ru'.split()
def load(p):return json.loads(p.read_bytes())
def write(p,d):p.parent.mkdir(exist_ok=True,parents=True);p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
m=load(base/'search-index/manifest.json');proof={};mem={}
assert sum(x['entries'] for x in m['languages'].values())==4924980
for l in langs:
 p=s/'search-index'/l/'staging-manifest.json';d=load(p)
 for canonical in ['regul','alter','ocul','inter','pede']:
  pack=subprocess.run(['node',str(R/'scripts/production-frequency-refresh/pack-query.mjs'),str(s/'search-index'),str(p),l,canonical])
  if pack.returncode==3:continue
  pack.check_returncode();d.setdefault('query_packs',{})[canonical]=l+'/query-packs/'+canonical+'.json'
 p.unlink()
 a=load(P(l+'.receipt.json'));b=load(P(l+'.members-receipt.json'));assert a['missing']==b['unmatched']==0 and a['old']==m['languages'][l]['entries'] and a['total']==d['entries']==load(P(l+'.qa.json'))['checked']
 for f,_,h in a['proof']:assert sha(base/'frequency lists'/l/f)==h
 proof[l]=a;mem[l]=b;d['language_config_hash']=hashlib.sha256(json.dumps(a['proof'],separators=(',',':')).encode()).hexdigest();m['languages'][l]=d
assert sum(len(a['proof']) for a in proof.values())==30 and sum(x['lookup'] for x in mem.values())==10078319
m['global_config_hash']=hashlib.sha256(json.dumps([x['language_config_hash'] for x in m['languages'].values()]).encode()).hexdigest();m['generated_at']=os.environ.get('INDEX_BUILD_DATE',datetime.datetime.now(datetime.timezone.utc).isoformat());m['frequency_profile_version']='30-r1';write(s/'search-index/manifest.json',m)
write(s/'search-index/frequency-refresh.json',{'source_commit':os.environ.get('GITHUB_SHA'),'observations':proof,'memberships':mem})
f=load(base/'family-index-v5/manifest.json');f['frequency_profile']={'revision':'30-r1','dictionary':{l:m['languages'][l]['source_files'] for l in langs},'refresh':'../search-index/frequency-refresh.json','structure_rebuilt':False};write(s/'family-index-v5/manifest.json',f)
print('finished',sum(a['total'] for a in proof.values()))
