"""One-pass RU HeRMIT 2018 lexical upper triage over the active D238 priority slice."""
import collections, gzip, hashlib, importlib.metadata, json, math, re, sqlite3, sys, unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
ROOT,DB,RAW=map(Path,sys.argv[1:])
ANALYZER=ROOT/'interal643-recovery-input/ru-late-originals/analyzer'
FREQ='ru/hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json'
AP=ROOT/'interal641/repo/associativvordes/frequency lists'/FREQ
R0=ROOT/'interal643-continuation/associativvordes/retrieval-optimization/models-6.4.3'
CAL=R0/'russian-subtitle-full-pymorphy-source-replay-receipt.json'
DG=ANALYZER/'pymorphy3_dicts_ru/data'
def fh(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins={
 'D238':(DB,'bd89dc4bf231fb7fa9d9add06c4bbd55ab3a60c88bc2d9997018255c92ae5af4'),
 'original':(RAW,'32dfd94138aea2667ec455dcc8512029e39bd4b8ea70b09410d569b69d511a30'),
 'approved':(AP,'2a63796590a682ec3effa86f8e56b811253fa1a907a4e01fa3796337ebd67733'),
 'analyzer_words':(DG/'words.dawg','ae4381a9d6e4e636309ac1a242e480a9470a05723f6673d5fcc3fcf293aa8a9e'),
 'analyzer_paradigms':(DG/'paradigms.array','dfc465558f1a2760bbde6fa89f0447a5c93896da429efe658fe2f0638954758b'),
 'analyzer_meta':(DG/'meta.json','0c16fa06946dbda7db6df209128004f5edb36f9d8bdf48e5efff6045ec21a2fd')}
assert all(fh(p)==h for p,h in pins.values())
cal=json.loads(CAL.read_bytes()); assert cal['exact_approved_lemma_per_form_IPM_matches']==496964 and cal['approved_lexical_profiles']==496976 and len(cal['exact_rounding_residual_rows'])==12
sys.path.insert(0,str(ANALYZER))
import pymorphy3,pymorphy3_dicts_ru
assert (importlib.metadata.version('pymorphy3'),importlib.metadata.version('pymorphy3-dicts-ru'))==('2.0.6','2.4.417150.4580142')
assert Path(pymorphy3_dicts_ru.get_path()).resolve()==DG.resolve()
A=pymorphy3.MorphAnalyzer(lang='ru')
def n(w):return unicodedata.normalize('NFC',w).strip().lower().replace('ё','е')
def folded(w):return re.sub(r'[\s\-‐‑–—\u00ad]','',n(w))
P={'археологически':'археологическ','декламационный':'декламацион','датированный':'датир','флюидный':'флюидн','гетерогенный':'гетероген','ментально':'ментальн','гомологический':'гомологическ','эквивалентно':'эквивалентн','конформно':'конформн','текстовой':'текстов','тангенциальность':'тангенциальност','дислокационный':'дислокацион','текстильщица':'текстильщиц','экстракторный':'экстракторн','текстовать':'тексту?(?:ов|е|ю)','солипсистский':'солипсистск','текстануть':'текстан','лаборантская':'лаборантск','пацифистски':'пацифистск','транскрипционный':'транскрипцион','инкрементный':'инкрементн','травестийный':'травестийн'}
ctx=sqlite3.connect(DB.resolve().as_uri()+'?mode=ro&immutable=1',uri=True); ctx.execute('pragma query_only=ON')
base=ctx.execute("select lexeme_id,word,ipm_lower,state from ipm_lexeme_source where source_id=? and ipm_upper is null order by lexeme_id",(FREQ,)).fetchall()
assert len(base)==199
skip=('stage643_ipm_hermit_ru_civil_d179','stage643_ipm_hermit_ru_stems_d180','stage643_ipm_exact_national_native_merge_d187','stage643_ipm_exact_national_wikiform_merge_d189')
known={i for t in skip for i, in ctx.execute('SELECT lexeme_id FROM '+t+' WHERE source_id=?',(FREQ,))}
assert not known.intersection(i for i,_,_,_ in base)
assert ctx.execute('SELECT sha256 FROM ipm_source WHERE id=?',(FREQ,)).fetchone()==(pins['approved'][1],)
priority=collections.defaultdict(list); triage=[]; all_bound=set()
for lid,w,lo,state in base:
 ip=json.loads(ctx.execute('SELECT payload FROM ipm_lexeme WHERE id=?',(lid,)).fetchone()[0]); assert ip['IPM'][FREQ]==[lo,None]
 cat=ip['categories']; sub=cat['subtitles']
 non_sub=sum(v['weight']*v['F'][1] for k,v in cat.items() if k!='subtitles')
 for model, in ctx.execute('SELECT DISTINCT b.model_id FROM binding b JOIN membership m ON m.id=b.membership_id WHERE m.lexeme_id=? ORDER BY b.model_id',(lid,)):
  all_bound.add(lid)
  r=json.loads(ctx.execute('SELECT payload FROM stage643_model_rank WHERE model=?',(model,)).fetchone()[0])
  other=[v for v in r['documented_candidates'] if v['lexeme']!=lid]
  floor=max((v['F'][0] for v in other),default=0)
  is_competitor=lo<ip['F'][1] and any(x['lexeme']==lid for x in r['documented_candidates'])
  item={'lexeme':lid,'head':w,'model':model,'new_source_could_change_outcome_from_uppers_alone':is_competitor and non_sub<floor<=ip['F'][1], 'status':r['current_recorded_pool_status'],'other_documented_floor':floor,'optimistic_hypothetical_F_upper_with_zero_HERMIT':non_sub,'current_F':ip['F'],'displayed_in_documented_ranking':is_competitor}
  triage.append(item)
  if w in P:priority[w].append((lid,lo,state,ip,item))
assert len(all_bound)==34
assert not any(v['new_source_could_change_outcome_from_uppers_alone'] for v in triage)
pats={w:re.compile(v) for w,v in P.items()}
assert set(pats)==set(priority)
combined=re.compile('|'.join(sorted(x.pattern for x in pats.values())))
counts={w:[] for w in pats}; corpus_rows=all_mass=good_rows=mass=0; losses=0
with RAW.open('rb') as f:
 for i,b in enumerate(f,1):
  corpus_rows+=1
  tok,it=b.decode().rstrip('\n').rsplit(maxsplit=1); ct=int(it); all_mass+=ct
  t=n(tok); z=folded(t)
  native_tok=tok.lower().strip(); good=len(native_tok)<=45 and native_tok.isalpha()
  if good:good_rows+=1;mass+=ct
  if not combined.search(z):continue
  # Count broad contributors in raw even when producer's alpha gate excludes them: harmless upward padding.
  hits=[w for w,p in pats.items() if p.search(z)]
  ps=A.parse(native_tok)
  reads=sorted({(x.normal_form,str(x.tag.POS),bool(x.is_known)) for x in ps})
  for w in hits:counts[w].append(dict(line=i,spelling=tok,tokens=ct,producer_alpha=good,sha256=hashlib.sha256(b).hexdigest(),
                               historical_first_lemma=ps[0].normal_form,exact_readings=reads))
assert (corpus_rows,all_mass,good_rows,mass)==(1423050,154661944,1224469,152944432), (corpus_rows,all_mass,good_rows,mass)
approved={w:(int(i),ipm) for i,obj in json.loads(AP.read_bytes(),parse_float=D).items() for w,ipm in obj.items() if combined.search(folded(w))}
def sf(a):return min(100,100*math.log1p(a)/math.log(301))
out=[];held=[]
for w,p in pats.items():
 repl=lambda s:bool(p.search(folded(s)))
 q=A.parse(w)
 exact=[x for x in q if n(x.normal_form)==n(w) and x.is_known and A.word_is_known(w,strict=True)]
 # Participles/inflectable substantivized readings can be aliases in the historical analyzer.
 # Admit pure all-reading head envelope only if analyzer has a strict self-head; otherwise keep hold.
 forms={w}|{v.word for x in exact for v in x.lexeme}
 missing={s for s in forms if not repl(s)}
 source=counts[w]; pos=sorted({str(x.tag.POS) for x in exact})
 all_approved={x:[i,str(v)] for x,(i,v) in approved.items() if repl(x)}
 positive=sum(x['tokens'] for x in source if x['producer_alpha'] and n(x['spelling']) in {n(s) for s in forms})
 info=dict(head=w,pattern=p.pattern,attested_dictionary_head_POS=pos,forms=sorted(forms),forms_outside_envelope=sorted(missing),
           positive_original_forms=positive,raw_contributors=source,approved_matches=all_approved)
 if not exact or missing or not positive:
  info['held_reasons']=[k for k,a in [('no_strict_dictionary_self_head',not exact),('form_outside_enclosure',bool(missing)),('no_positive_native_wordform',not positive)] if a]
  held.append(info);continue
 # Integer ceiling covers all raw per-token contributions plus one micro rounding cushion per raw wordform.
 # Add frozen approved all matching IPM: possible overlap is double-counted, not asserted as exact partition.
 ct=sum(x['tokens'] for x in source)
 ip=(D(ct)*10**6/D(mass)+D(len(source))*D('.000001')+sum(D(v[1]) for v in all_approved.values())).quantize(D('.000001'),rounding=ROUND_CEILING)
 for lid,lo,st,old,impact in priority[w]:
  wgt=old['categories']['subtitles']['weight']
  new=min(old['F'][1],sum(v['weight']*v['F'][1] for k,v in old['categories'].items() if k!='subtitles')+wgt*sf(float(ip)))
  if new>=old['F'][1]:continue
  out.append({**info,'lexeme':lid,'model':impact['model'],'old_IPM':[lo,None],'proposed_IPM':[lo,str(ip)],'source':FREQ,'old_F':old['F'],'new_F_upper_outward':math.ceil(new*1e9)/1e9,
              'never_treat_as_sense_frequency':True,'source_pair_untouched':True,'changes_current_rank_decision':False})
print(json.dumps({'schema':'stage643-d238-ru-hermit-next-replay/1','pins':{k:v[1] for k,v in pins.items()},'calibration_receipt_sha256':fh(CAL),
 'ru_source_held_pairs':len(base),'active_bound_lexemes':len(all_bound),'active_rank_triage':triage,
 'publisher_row_count':corpus_rows,'native_denominator':mass,'previous_exact_source_replay_matches':[496964,496976],
 'candidate_rows_proposed':out,'held_priority_heads':held,'new_rank_certifications':0,'database_writes':0},sort_keys=True,ensure_ascii=False,indent=2))
