from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}

CON=('prefix:together:con','con-')
AB=('prefix:away:ab','ab-')
RE=('prefix:back:re','re-')
AN=('latin-pivot:animare','-are:denominative_verb')
DS=('prefix:privative:des','des-')
IS=('french-pivot:animisme','-isme:lexical_suffix')
GR=('latin-pivot:graduare','-uare')
PRO=('prefix:forward:pro','pro-')
A={
11799:('ten',94404,(1,),11798,CON,'Archived things contained inside a container. RAE exact contenido noun from contener; earlier con- in contineo is independently established.'),
11805:('ten',57659,(),11806,AB,'Archived pronominal abstenerse/forbear is confirmed by RAE, from Latin abstinere. Pinned native etymology is relevant but the nonpronominal gloss is not transferred. Earlier ab(s)- from abs + tenere.'),
11808:('ten',71397,(1,),11798,CON,'Exact shipping cargo container, not waste bins or software. Pinned noun from contener + -dor; earlier con- already model-bound.'),
11809:('ten',None,(),11801,RE,'RAE retentivo 1a identifies retentive proper; expressly Medieval Latin retentivus through retentus, Latin retinere. Earliest re- in retinere.'),
11810:('ten',91913,(0,),11806,AB,'Exact abstinent adjective. RAE Latin abstinens from abstinere; prior ab(s)- persists. Pinned native gloss confirms abstaining rather than any nominal disease.'),
11811:('ten',67695,(0,1),11806,AB,'Exact abstinence/forbearance scope; pinned Latin abstinentia on abstinens/abstinere, retaining earliest ab(s)-.'),
1816:('anim',None,(),1814,AN,'RAE animado 1 labels the lexical adjective endowed with a soul/alive and from participle of animar. Earlier denominal Latin animare already established. Not a bare conjugated sense.'),
1822:('anim',43439,(0,),None,IS,'The exact spiritual belief scope, not the separate Stahl doctrine. RAE identifies French animisme as formed by Latin anima plus French -isme; native source independently identifies ánima.'),
1823:('anim',None,(),None,IS,'DLE 1a and 1b exact archive gloss and illustrative religion/peoples headings; both refer to animismo/its followers. Their earlier French animisme Latin anima + -isme is confirmed independently via DLE animismo.'),
4979:('grad',145219,(0,),4978,GR,'Exact measuring scale. Native graduar + -ción, earlier graduare derived from gradus already proved by DLE and exact archival graduar.'),
4981:('grad',850882,(0,),None,('prefix:away:de','de-'),'Exact lowering rank; Latin degradare uses de- in the newly lexical verb on gradus. DLE confirms the Medieval Latin derivation.'),
4986:('grad',107696,(0,),None,('prefix:direction:ad','ad-'),'Exact act of attacking and harming. Latin aggressio, from aggredi (ad- + gradi), retains historical first ad- despite assimilation.'),
4987:('grad',97592,(0,),4982,('prefix:back:retro','retro-'),'TEMPORARY_NOT_USED'),
}
A[4987]=('grad',97592,(0,),None,('prefix:back:re','re-'),'Exact returning/backward motion. DLE Latin regressio as noun from regredi (re- + gradi); first re-, not separate retrógrado retro-.')
I0={
13639:('ten',(2,),CON,'Exact demeanor noun. DLE 3 puts it in the same etymological article as containing, from contener and Latin contineo; pinned exact noun locus independently verifies the same.'),
13640:('ten',(1,),CON,'Exact self-restraining/abstinent adjective, DLE 4 under same continente etymology from contener. Earlier con- in Latin contineo persists.'),
19365:('ten',(0,1),('native-suffix:deverbal_lexical_noun:-dor','-dor'),'Utensil fork and lexicalized symbol, explicitly from tener + -dor; separate from personal holder noun but same first lexical formative.'),
19366:('ten',(0,),('native-suffix:deverbal_lexical_noun:-dor','-dor'),'Exact bearer/holder of negotiable papers; pinned tener + -dor. Same historical formative as utensil but separate precise lexical scope.'),
57741:('ten',(1,2,3,4),('native-suffix:deverbal_lexical_noun:-iente','-iente'),'Pinned lexical specialization adjectives from tener + -iente, DLE stems from tener + -nte and lists raw fruit, undercooked legume, hard of hearing and meagre senses. Use prior first formative already documented for teniente nouns, not a pure grammatical variant.'),
95803:('anim',(0,1),DS,'Exact demoralization and low enthusiasm/crowd. Pinned derives from desanimar + -ción. The confirmed earlier des- of desanimar is preserved.'),
108393:('anim',(0,),AN,'Exact animatedly adverb from animado + -mente, with earlier Latin animare -are documented for animar and DLE animado from animar.'),
502075:('anim',(0,1),DS,'Exact demoralized person and unanimated event adjectives. Pinned desanimar + -ado; earlier des- already proved. Distinct from bare participle.'),
1011627:('anim',(0,),('native-suffix:denominal_adjective:-ico','-ico'),'Exact mental/emotional adjective from ánimo + -ico. Pinned direct derivation from approved root noun ánimo; no transfer from independent suffix of animismo.'),
145214:('grad',(0,1,2),GR,'Exact scaled adjective and substantive academic graduates. Pinned one lexical article from graduar; distinguish separate verb participle line 145215. Earlier Latin graduare precedes -ado.'),
960504:('grad',(0,),GR,'Exact adjustable adjective from graduar + -ble. Earlier Latin graduare derived from gradus predates the native suffix.'),
1000524:('grad',(0,),PRO,'Spanish political progressive noun variant, explicit progreso + -ía; canonical earlier Latin pro- preserved through progreso.'),
1000525:('grad',(0,),PRO,'Exact political progressivism noun, explicitly progreso + -ismo. Existing Spanish progreso establishes early pro-.'),
}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (94404,91913,97592))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if n in (4979,4981,4986,4987):assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd)
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={'ten':B.archive(11795),'anim':B.archive(1820),'grad':B.archive(4976)}
assert all(b['effective_state']=='base_classification_only' and b['source_status']=='confirmed' for b in base.values())
reverse={v[2]:i for i,v in S.items()}
for id,w in p.items():
 if w['language']!='es' or not id.startswith('s642') or w['family'].split(':')[-1] not in base:continue
 for lo in w['exact_article_loci']:
  i=reverse.get(lo[3],lo[2] if lo[1]==pin else None)
  if i not in I0:continue
  fam,slots,(key,comp),why=I0[i]
  n=lo[4]
  if n not in slots:continue
  v=ev(i,(n,)); assert lo[3] in (v['raw_sha256'],v['trimmed_raw_sha256'])
  d=json.loads(B.c.execute('select payload from intake_identity where id=?',(id,)).fetchone()[0]); assert d['production'] is False
  x=B.p[id]; assert not x['protected'] and (x['family'],x['word'],x['lexeme'],x['language'])==('et11:family:'+fam,d['word'],d['lexeme_id'],'es')
  assert lo in d['source_loci'] and v['lemma']==d['word'] and v['source_pos']==d['pos']
  for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
   assert not B.c.execute(sql,(id,)).fetchone()
  assert not B.b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language=? and e.word=? and d.status='excluded'",(x['family'],'es',x['word'])).fetchone()
  f=B.c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(x['lexeme'],)).fetchone()
  assert f[:2]==('es',d['word'])
  v.update(reason=why,exact_authorized_scope_locus=lo,base_scope=base[fam]['id'],base_payload_sha256=H(C(base[fam]).encode()),publisher='https://dle.rae.es/'+d['word'])
  B.out.append(dict(x,scope=id,sense=d['sense_id'],first_component_proven=True,documented_model=P+fam+':es:'+key,documented_first_component=comp,
   authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
   frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=v))
B.write(sys.argv[2],len(B.out))
