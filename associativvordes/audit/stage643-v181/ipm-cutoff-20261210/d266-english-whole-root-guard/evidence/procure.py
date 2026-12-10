"""Exact D265 read-only audit. Primary rows leave the legacy bare proxy guard intact."""
import gzip,hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C,L,Bp,Wp,BA=map(Path,sys.argv[1:]);c=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def H(x):return hashlib.sha256(x).hexdigest()
def J(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())
def get(t,x,a):
 (s,),=c.execute(f'SELECT payload FROM {t} WHERE {x}',a);return json.loads(s),H(s.encode())
def up(n,den):return float((D(n)*1000000/den).quantize(D('.000001'),rounding=ROUND_CEILING))
def norm(w): return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B='en/bnc-clean2.lemmatized_spacy_ipm6.json';W='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
Bh='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f';Wh='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
assert H(BA.read_bytes())==Bh and dict(c.execute('select id,sha256 from ipm_source where id in (?,?)',(B,W)))=={B:Bh,W:Wh}
b,w=J(Bp),J(Wp)
assert b['rows']==13183627 and w['rows']==10938989 and w['mass']==2128165157
opts={
 'procurable\tadj': (['procurable'], [.00561,.004342],187070),
 'procuration': (['procuration','procurations','procuracion','procuracioun'], [.02992,.027501],429817),
 'procuress': (['procuress','procuresses'], [.063581,.066583],89320),
 'procuress\tnoun': (['procuress','procuresses'], [.063581,.066583],89320),
 'proxy': (['proxy','proxies'],[1.742865,2.013399],45264),
 'proxygene': (['proxygene','proxygenes'],[0.,0.],412114)
}
lex=J(L)
assert {x['line'] for x in lex if x['word']=='proxy'}==set(range(45264,45268))
px=sorted([x for x in lex if x['word']=='proxy'],key=lambda x:x['line'])
assert [(x['pos'],len(x['senses'])) for x in px]==[('adj',1),('noun',6),('verb',2),('noun',1)]
assert all('contraction of procuracie' in x['etymology_text'] and 'Medieval Latin procuratia' in x['etymology_text'] for x in px[:3])
assert px[3]['etymology_text']=='proximity + -y.'
nx={x['line']:x for x in lex}
assert nx[187070]['etymology_text'].endswith('From procure + -able.')
assert 'Middle English procuracioun' in nx[429817]['etymology_text'] and 'Old French procuracion' in nx[429817]['etymology_text']
assert {x['form'] for x in nx[429817]['forms']}=={'procurations'}
assert 'Old French procureresse' in nx[89320]['etymology_text'] and {x['form'] for x in nx[89320]['forms']}=={'procuresses'}
assert nx[412114]['etymology_text']=='From proxy + gene.' and {x['form'] for x in nx[412114]['forms']}=={'proxygenes'}
m='stage643:model:cur:en:prefix:forward:pro';floor=26.766225333550203; fam='et11:family:cur'
V={}
for ref in opts:
 ix=opts[ref][2]; word=ref.split('\t')[0]; data=nx[ix]
 refs=c.execute("select payload from stage643_v181_reconciled_census where json_extract(payload,'$.language')='en' and json_extract(payload,'$.family')=? and json_extract(payload,'$.reference')=?", (fam,ref)).fetchall()
 if '\t' not in ref:assert not refs;continue
 (data0,),=refs;ce=json.loads(data0); hh=H(data0.encode())
 assert ce['source_articles']==1 and not ce['supplementary_slots'] and len(ce['slots'])==len(data['senses'])
 held=[]
 for i,(q,s) in enumerate(zip(ce['slots'],data['senses'])):
  assert q['source']==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',ix,i,data['sha_without_newline'],s['id']] and q['glosses']==s['glosses']
  for rr in (q.get('v156_exact_prior_holds',[])+q.get('holds',[])):
   l,lh=get(rr['table'],'model=? AND reference=? AND reading=?',(m,ref,rr['key']));assert lh==rr['sha256'];held.append(lh)
 if word=='procuress':
  assert [s['status'] for s in ce['slots']]==['prior_exact_scope_hold','documented_formation_admission_separate'] and len(held)==1
 else: assert ce['v181_whole_typed_model']==m
 V[ref]={'census_sha256':hh,'holds_preserved_sha256':held,'exact_slots':[q['source'] for q in ce['slots']]}
ba=[(key,x) for row in J(BA).values() for key,x in row.items()]
holds=[];conditional=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 p,ph=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,m));r,rh=get(t,'model=?',(m,))
 z,=r['documented_candidates'];assert z['typed_frequency'] and z['word']=='procure' and z['F']==[floor,floor] and p['documented_representative']=='et11:lexeme:3331'
 assert p['representative_F_lower']==floor and not r['open_internal_competitors'] and not r['open_prior_competitors'] and not p['coverage_complete'] and not p['global_certified']
 old=p['recorded_competitors'];assert len(old)==6 and [e[1] for e in old]==list(opts) and all(e[0]=='external' for e in old)
 assert not c.execute('SELECT * FROM stage643_prior_frontier_bound WHERE rank_table=? AND model=?',(t,m)).fetchall()
 arch={}
 for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  tab='stage643_'+k+'_disposition'
  a,h=get(tab,'rank_table=? AND model=?',(t,m));assert a['recorded_competitors']==old;arch[tab]=h
  if k=='original_cap_model':se={x['candidate']:x['nonpoint_sources'] for x in a['external_blocker_source_intervals']}
 summary={}
 for edge in old:
  ref=edge[1];forms,sub,ix=opts[ref];prev=se[ref];assert sub==[x[1] for k,x in prev.items() if 'hermit_' in k]
  assert prev[B]==prev[W]==[0,None] if ref!='proxy' else prev[B]==[0,4.196412] and prev[W]==[0,9.409695]
  bins={};bnc={};ukr={};uka={};Bn=Wn=0
  for form in forms:
   i=b['targets'][form];j=w['targets'][form]
   assert [z[:2] for z in i['joins']]==[z[:2] for z in j['joins']]==[[form[:q],form[q:]] for q in range(1,len(form))]
   for _,_,u,zz in i['joins']:assert u==sum(min(x,y) for _,x,y in zz)
   for key,mass in i['joined'].items(): assert key not in bnc or bnc[key]==mass;bnc[key]=mass
   for zz in j['joined_raw']: assert zz[0] not in ukr or ukr[zz[0]]==zz;ukr[zz[0]]=zz
   for zz in j['joined_approved']: assert zz[0] not in uka or uka[zz[0]]==zz;uka[zz[0]]=zz
   lo=sum(x[2] for x in i['joins']); hi=sum(min(a+b,c+d) for _,_,a,c,b,d in j['joins']);Bn+=lo;Wn+=hi;bins[form]=[lo,hi]
  Bn+=sum(bnc.values());Wn+=sum(x[2] for x in ukr.values())+sum(x[2] for x in uka.values())
  av=[(k,v) for k,v in ba if any(f in norm(k) for f in forms)]; Bi=up(Bn,95796123)+sum(x[1] for x in av); Wi=up(Wn,1774340186)
  empirical=(math.log1p(Bi)+math.log1p(Wi)+math.log1p(sum(sub)/2))*100/(3*math.log(301))
  assert Bi>0 and Wi>0
  cap=min(edge[-1],empirical)
  assert cap<floor if ref!='proxy' else cap==29.482798411722143 and cap>=floor
  summary[ref]=dict(edge=edge,source_legacy=prev,form_cohort=forms,split_counts=bins,physical_bound_counts={B:Bn,W:Wn},new_numeric_F_upper=empirical,
   positive_envelopes={B:[0,Bi],W:[0,Wi]},effective_F_without_structural_guard=cap,native_head_line=ix,hold_or_bare_scope_preserved=True,
   **V.get(ref,{}))
 A=math.exp(floor*3*math.log(301)/100)/(1+(sum(opts['proxy'][1])/2))
 oldB,oldW=se['proxy'][B][1],se['proxy'][W][1]
 base=dict(model=m,rank_table=t,winner=z['lexeme'],F=z['F'],F_lower=floor,archived=arch,live_q_sha256=ph,live_rank_sha256=rh,full_recorded_roster=old,
   sources=summary,coverage_complete=False,global_certified=False,recorded_only=True,no_admission_change=True)
 holds.append(dict(**base,maximum_possible_F=summary['proxy']['effective_F_without_structural_guard'],
  retained_blocker='proxy',proxy_numeric_gate={'BNC_if_old_web':A/(1+oldW)-1,'UK_if_old_BNC':A/(1+oldB)-1}))
 mx=max(v['effective_F_without_structural_guard'] for k,v in summary.items() if k!='proxy');assert mx<floor
 conditional.append(dict(**base,maximum_possible_F=mx,requires_explicit_structural_guard_review=True,
   guard={'exact_ref':'proxy','receipt_keeps_edge':True,'affected_route':'ineligible F comparison only, not a normative database exclusion or predicate about semantic senses',
          'all_checked_pos_and_senses':[dict(line=u['line'],pos=u['pos'],sha=u['sha_without_newline'],senses=u['senses']) for u in px],
          'evidence':[{'url':'https://www.merriam-webster.com/dictionary/proxy','proof':'Includes administrative and modern computing derivatives and confirms the direct contraction.'},
          {'url':'https://ptacts.uspto.gov/ptacts/public-informations/petitions/1523675/download-documents?artifactId=9flPyLWoFAuwPosd5L3-mlf0ZX2aMmLXuC--6BwQWNiW97qo6TV_tus#page=6','proof':'Original OED head and history attest proc’cy contracted from procuracy; surviving proxi/proxy end forms lack root cur including its r.'}],
          'other_origin':'proximity + -y unrelated even when structural uncertainty is allowed',
          'blocked_precedent':'V36 typed guards explicitly preserve untyped edge if its identity is not proved; use documentary whole-spelling shape independently of POS only if accepted. V34 exact checked whole-spelling guard retained raw archive.'}))
print(json.dumps(dict(rows=[],holds=holds,conditional_structure_only=conditional,source_hashes={p.name:H(p.read_bytes()) for p in (L,Bp,Wp,BA)},no_database_writes=True),sort_keys=True,ensure_ascii=False,indent=2))
