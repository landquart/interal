import sqlite3,json,hashlib,sys,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
src=Path(sys.argv[1]);method=Path(sys.argv[2]) if len(sys.argv)>2 else None;local=Path(__file__).parent
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
def Git(p):
 s=p.read_bytes()
 return hashlib.sha1(f'blob {len(s)}\0'.encode()+s).hexdigest()
DB='immutable_parent_with_locked_sources_and_active_rosters'
MS='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
L='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
assert method is None or sha(method)==MS
blobs=['a296f338275692a1e03fb11dff0a8487637743a4','14267bcdc34543df426594368ddca76dcd403b6c','5aa2be5c9e447feb17a442e56855a26c91aee4a7']
pp=[local/f'prior{i}.txt' for i in range(3)]
assert list(map(Git,pp))==blobs
des=json.loads((local/'methodology-digest.json').read_bytes())
assert des['methodology_SHA']==MS and set(des['methodology'])=={'membership','model','validation'}
if method:
 with zipfile.ZipFile(method) as z:rt=ET.fromstring(z.read('word/document.xml'))
 ns='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
 paragraphs=[''.join(t.text or '' for t in p.iter(ns+'t')) for p in rt.find(ns+'body').findall(ns+'p')]
 rules={}
 for k,phrase in [('membership','для каждой лексемы проверяются соответствие элемента'),('model','учитывается первый значимый словообразовательный элемент'),('validation','после подтверждения в локальном индексе и проверки состава семьи')]:
  i,=[i for i,p in enumerate(paragraphs) if phrase in p.casefold()];rules[k]={'paragraph_0':i,'SHA':H(paragraphs[i])}
 assert rules==des['methodology']
else:
 rules=des['methodology']
old=json.loads(pp[0].read_bytes()); proposal,=[v for v in old['new_documentary_formation_proposals'] if v['family']=='et11:family:st']
assert proposal['first_significant_formative']=='-bulum' and proposal['not_a_registry_write']
assert proposal['route']==['stāre','stabulum','Old French estable','English stable (animal lodging)']
old_notes={v['reference']:v for v in [json.loads(p) for p in pp[1].read_text().splitlines()]+[json.loads(pp[2].read_bytes())]}
assert old_notes['unstable\tverb']['d142_source_gate']=='literal_release_verb_supported_by_converging_originals_not_only_nineteenth_century_privative_adjective'
native=json.loads((local/'native.json').read_bytes());
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
mods={}
for i,l,rr in c.execute("select id,language,payload from model where family='et11:family:st' order by language,id"):
 mods.setdefault(l,[]).append([i,H(rr)])
assert set(mods)=={'en','de','fr','es','ru','it'} and all('stabul' not in y[0] for d in mods.values() for y in d)
stable,sh=p('membership','id=?',('et11:membership:11134',));m=stable['documented_model'];assert m=='stage643:model:st:en:latin-pivot:stabilis' and stable['language']=='en' and stable['gloss']=='стойкий; устойчивый'
count_external=set();out=[]
for d in proposal['exact_scopes']:
 ref=d['reference']; fam,cid,key=d['scope_key'];_,line,sl,body,sid=key
 assert key[0]==L and not d['counts_as_resolved'] and d['canonical_membership_id'] is None and d['canonical_model_id'] is None
 x,xh=p('stage643_v181_reconciled_census','id=?',(cid,));j,=[i for i in x['slots'] if i['source']==key]
 assert x['reference']==ref and x['family']==fam and j['status']=='undecided' and not j['holds'] and not j['proofs'] and not j.get('model')
 w,pos=ref.split('\t'); k=native[str(line)]
 assert k[:3]==[body,w,pos] and k[-1][sl]==[sid,j['glosses']]
 assert not c.execute("select id from membership where language='en' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 gates={}
 for t in ('intake_identity','residual','owner_model_resolution','stage643_owner_scope_reapplication','stage643_owner_postroot_batch_scope_route','stage643_v289_protected_history_supplement'):
  z=c.execute("select count(*) from "+t+" where instr(payload,?)>0 or instr(payload,?)>0 or instr(lower(payload),?)>0",(sid,body,'"'+w.lower()+'"')).fetchone()[0]
  assert not z,(w,t,z)
  gates[t]=z
 if w in ('outstable','unstable'):assert old_notes[ref]['scope_key']==d['scope_key']
 pools={}
 for rank in ('stage643_model_rank','stage643_working_rank'):
  a,ah=p('stage643_current_recorded_pool','rank_table=? AND model=?',(rank,m))
  entry,=[v for v in a['recorded_competitors'] if v[1]==ref];assert entry[0]=='external'
  pools[rank]=[ah,entry]
 count_external.add(ref)
 why=k[3].splitlines()[-1]
 if w=='stablemate' and sl==1:why+=' Later organization-metaphor reading remains distinct from racehorse scope; same source wordformation not identity of meaning.'
 if w=='outstable':why+=' D142 plus historical rail stable uses document inherited equestrian→rail metaphor and away-depot verb; compare station but statio is not its formative. Natural parallel use and permissible membership remain separate.'
 if w=='unstable':why+=' D143 provides original literal release-verb witnesses; do not transfer the adjacent negative adjectival unstable row or its frequency.'
 out.append(dict(reference=ref,census=cid,census_SHA=xh,source_reading=j['source'],gloss=j['glosses'],literal_formation=why,preserved_stabilis_entries=pools,
   gate_table_named_matches=gates,supplemental_slots_not_transferred=x['supplementary_slots'],draft_only_no_count=True,
   recorded_result='Documentary branch only. Exact new owner/intake eligibility and authorized development registry integration remain unproven.'))
assert len(out)==8 and len(count_external)==7
print(json.dumps(dict(schema='interal-d293-en-stabulum-existing-draft-authority-boundary/1',db_SHA=DB,methodology_SHA=MS,methodology=rules,prior_verified_git_blobs=blobs,prior_draft=proposal,
 scope_count=8,frozen_typed_competitor_count=7,current_model_census=mods,protected_stabilis_adjective={'id':stable['scope'],'SHA':sh},
 current_D293_confirmed_registry_model=None,development_proposal='Publish or integrate only an evidentiary overlay reusing existing D157 research-only identity; if branch creation entails admission or enters frequency/representative calculation, hold until explicit exact authority.',
 existing_competitor_scope='Original stabilis rows preserved; these distinct audited readings cannot on formation grounds be silently generalized to an unscanned spelling or entire competitor roster.', cases=out,counts_as_resolved=0,DB_mutations=0,rank_mutations=0,frequency_mutations=0),ensure_ascii=False,sort_keys=True,indent=2))
