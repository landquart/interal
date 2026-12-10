import collections,hashlib,importlib.util,json,math,re,sqlite3,sys,unicodedata
from decimal import Decimal as D,ROUND_CEILING
from pathlib import Path
src,clean,db,module,gate=map(Path,sys.argv[1:]);Z=importlib.util.spec_from_file_location('z',module); z=importlib.util.module_from_spec(Z);Z.loader.exec_module(z)
def filehash(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
def ck(x,*d):
 if not x:raise ValueError(d or 'input or proof guard')
WEB='de/sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
AW='1618a9b61e78e191000fa4fdca96416ff9df5dbd8086a28a34ce035eb018f60c'
BW='0c18eca29f31c1999fbfb84995ae32c925bc26b064862c79242b779791780a3d'
APP='3f2ff24991667137c9b7b656d1572c435e236b15e900b9bd3aefbf36265bd289'
DN=1146309487
SPECS={
 'Fundi':('fund:de:latin-pivot:fundamentum',r'^fund(?:i(?:s|es|en)?|y(?:s|es)?|us(?:es)?|orum|os|o|um|e)$', 'Assume no Fundi/Fundus contrast at all: conservatively include homographic Fundi, German Fundis, inflected Latin donor forms Fundus/fundorum/fundo/fundum and names; compounds outside standalone noun remain separately modeled and are not identified with a token of Fundi; exact political clipping scope only.'),
 'Insolvenzgefahr':('solu:de:prefix:negative:in',r'in[sz]olven[czs]+gefa[h]?r','Include common compounds or suffixes, optional separators, capitalization, Insolvenzgefahr(e[n])/Insolvenz-Gefahr. No exact dictionary reading authority inferred from spelling.'),
 'Passionsfrucht':('pat:de:latin-pivot:passio',r'pa[sc]+ion[sz]?fr(?:u|ue)ch','Include compounds, Passionsfrucht/Passionsfrüchte/Passionsfruechte, optional hyphens, substitute spelling Passionsfrucht/Passionfrucht; unrelated lexical synonyms not folded into its literal reading. No membership or morphology promotion.')}
PAT={k:re.compile(q[1]) for k,q in SPECS.items()}
def norm(s):return ''.join(ch for ch in unicodedata.normalize('NFKD',s.casefold()) if ch.isascii() and ch.isalpha())
def keys(s):
 w=norm(s)
 return [k for k,p in PAT.items() if p.search(w)]
ck(filehash(src)==AW and filehash(clean)==APP)
approved=json.loads(clean.read_bytes(),parse_float=D); ck(len(approved)==208732)
# Full compressed & payload identity: no recomputation of completed Substanz envelope.
h=hashlib.sha256();tail=b''; native={k:[] for k in PAT}; n=mass=0
for chunk in z.member_bytes(src):
 h.update(chunk); lines=(tail+chunk).split(b'\n');tail=lines.pop()
 for line in lines:
  a,b=line.removesuffix(b'\r').split(b'\t',1); n+=1;q=int(a);mass+=q;w=b.decode('latin1')
  for k in keys(w):native[k].append([n,w,q,sha(line+b'\n')])
ck(not tail and n==14793403 and mass==1627169557 and h.hexdigest()==BW)
clean_rows={k:[] for k in PAT}
for r,row in approved.items():
 for w,v in row.items():
  for k in keys(w):clean_rows[k].append([r,w,str(v)])
def ipm(n):return (D(n)*1000000/D(DN)).quantize(D('.000001'),rounding=ROUND_CEILING)
def cv(v):return 100.0 if v is None else min(100,100*math.log1p(v)/math.log(301))
def formula(ss):
 dn,dx,s,w=[ss['de/'+k][1] for k in ('deu_lemma_rank_word_ipm_corrected.json','dlexdb.lemma.cleaned_ipm6.json','hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json','sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json')]
 return math.fsum(cv(x)*(.30/math.fsum([.30]*3)) for x in (None if dn is None or dx is None else math.fsum([dn,dx])/2,s,w))
C=sqlite3.connect(db.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
lock,=C.execute('SELECT payload FROM ipm_source WHERE id=?',(WEB,)).fetchone(); ck(json.loads(lock)['lock']['sha256']==APP and json.loads(lock)['lock']['cutoffIpm'] is None)
GP={r['model']:r for r in json.loads(gate.read_bytes())['priority'] if r['language']=='de'}; Q={}
for k,(m0,regex,basis) in SPECS.items():
 m='stage643:model:'+m0; key=k+'\tnoun'; expected,=GP[m]['exact_recorded_blockers'];ck(expected['reference']==key)
 DGU=[]
 for t in ('stage643_model_rank','stage643_working_rank'):
  (pp,),=C.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(t,m))
  (rp,),=C.execute(f'select payload from {t} where model=?',(m,))
  p=json.loads(pp);r=json.loads(rp)
  ck(p['status']=='recorded_competitor_not_strictly_bounded' and not p['coverage_complete'] and not p['global_certified'] and not r['new_or_changed_model_competitor_coverage_requires_recheck'])
  win=p['documented_representative'];cand,=[x for x in r['documented_candidates'] if x['lexeme']==win]
  floor=cand['F'][0];ck(cand['typed_frequency'] and floor==p['representative_F_lower']==GP[m]['documented_floor'] and all(x['F'][1]<floor for x in r['documented_candidates'] if x['lexeme']!=win))
  edge,=p['recorded_competitors'];ck(edge[1]==key and edge[-1]==expected['effective_upper'])
  archives={}
  for table in ('stage643_original_cap_model_disposition','stage643_archive_head_disposition','stage643_archive_POS_disposition'):
   (raw,),=C.execute(f'SELECT payload FROM {table} WHERE rank_table=? AND model=?',(t,m)); jj=json.loads(raw);ck(jj['recorded_competitors']==[edge])
   archives[table]=sha(raw.encode())
   if table=='stage643_original_cap_model_disposition':
    prior,=[x for x in jj['external_blocker_source_intervals'] if x['candidate']==key]
  ck(prior['F_upper']==edge[-1] and prior['nonpoint_sources'][WEB]==[0,None] and math.isclose(formula(prior['nonpoint_sources']),edge[-1],abs_tol=1e-12))
  raw_total=sum(x[2] for x in native[k]);clean_sum=sum((D(x[-1]) for x in clean_rows[k]),D(0)); cap=max(ipm(max(99,raw_total)),clean_sum)
  new={**prior['nonpoint_sources'],WEB:[0,float(cap)]}; FF=formula(new)
  DGU.append(dict(rank_table=t,model=m,winner=win,F=cand['F'],maximum_possible_F=max(FF,max((x['F'][1] for x in r['documented_candidates'] if x['lexeme']!=win),default=0)),rival=edge,rank_hash=sha(rp.encode()),pool_hash=sha(pp.encode()),archive_hashes=archives,prior_source_IPM=prior['nonpoint_sources'],new_source_IPM=new,strict_recorded_dominance_with_D191_policy=FF<floor,strict_web_threshold=expected['hypothetical_source_ipm_strict_bound'][WEB]))
 (keyID,cv0),=C.execute("SELECT id,payload FROM stage643_v181_reconciled_census WHERE json_extract(payload,'$.language')='de' AND json_extract(payload,'$.reference')=?",(key,))
 cj=json.loads(cv0); crows=[dict(source=s['source'],glosses=s['glosses'],status=s['status'],form_of=s['form_of'],alt_of=s['alt_of'],holds=s['holds']) for s in cj['slots']]
 Q[k]=dict(model=m,exact_reference=key,scheme=regex,basis=basis,original_source_rows=native[k],approved_source_rows=clean_rows[k],census_key=keyID,census_sha256=sha(cv0.encode()),v181_whole_typed_model=cj['v181_whole_typed_model'],census_readings=crows,other_source_editions_not_excluded=cj['other_source_editions_not_excluded'],projections=DGU)
print(json.dumps(dict(asset_sha256=AW,body_sha256=BW,approved_sha256=APP,locked_artifact_id=16010219617,native_rows_total=n,native_token_count=mass,denominator_from_D191=DN,targeted_recorded_only=True,full_preprocessing_proven=False,no_lexical_or_sense_frequency_updates=True,rows=Q),ensure_ascii=False,indent=2,sort_keys=True))
