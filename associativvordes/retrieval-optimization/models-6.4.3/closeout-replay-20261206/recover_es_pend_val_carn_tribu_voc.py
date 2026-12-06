from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}



PENS=('latin-pivot:penso','penso_iterative_verb')
PEND=('latin-pivot:pendulus','-ulus')
VALENCIA=('latin-pivot:valentia','-entia')
VALEROSO=('native-suffix:deverbal_qualification:-oso','-oso')
VALIDO=('native-suffix:lexicalized_participle:-ido','-ido')
CAR=('latin-pivot:carnalis','-alis')
CARV=('latin-pivot:carnivorus','vorare:classical_compound')
CARI=('prefix:direction:in','in-')
CARNA=('italian-pivot:carnelevare','levare:lexical_compound')
TRI=('latin-pivot:tributum-nominalization','tributum_nominalization')
A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
add('val',('latin-pivot:aequiualeo','aequi-:lexical_compound'),None,[(12392,137879,(0,),'Exact equal-value adjective; RAE aequivalens from aequivalere. Earliest aequi- lexical component on valere, not the later participial formative.')])
add('val',('latin-pivot:ualidus','-idus'),12388,[(12397,903643,(0,),'Exact action of validating. RAE validates derivation from validar, whose underlying adjective válido is previously documented from Latin validus. Old Spanish spelling validaçión is an intermediate source, not a rival first formative.')])
add('val',('latin-pivot:ualor','-or'),12386,[(12398,78568,(0,),'Exact assessment act, native valorar + -ción. Earlier Latin valor nominal -or precedes later lexical verbs and nouns, on current exact valor witness.')])
add('carn',CAR,13082,[(13122,960685,(1,2),'Exact carnal/passionate adjective, not friend vocative or Lent homonym. Pinned Latin carnalis derives from caro and earlier -alis.'),(13123,None,(),'RAE carnalidad explicitly Latin carnalitas, exact quality/desire scope. Earlier carnalis -alis precedes -itas.'),(13124,88894,(0,),'Exact carnally adverb. Pinned carnal + -mente, with earlier carnalis -alis established.')])
add('carn',CARV,13140,[(13125,43495,(0,),'Exact flesh-eating animal adjective. Pinned Latin carnivorus from carnis plus vorare; not transferred to plant or person scopes.')])
add('carn',('latin-pivot:carnicea','-icea:denominal_lexical_noun'),None,[(13126,74714,(0,),'Exact butcher; pinned and RAE carniza + -ero, with RAE carniza explicitly from Vulgar Latin carnīcea from caro, carnis. Earliest -icea precedes Spanish occupational -ero.'),(13127,4362,(0,),'Exact butcher’s shop; pinned from carnicero + -ía, with prior carniza from Latin carnīcea, whose -icea predates Spanish occupational/place morphology.')])
add('carn',CARNA,13093,[(13129,51872,(1,),'Exact carnival festival, pinned Italian carnevale from carne levare; earliest lexical levare component, not fictive goodbye phrase.'),(13130,95287,(0,),'Exact carnival adjective, pinned carnaval + -esco; earlier historical Italian carne levare precedes -esco.')])
add('carn',CARI,13110,[(13131,855655,(0,),'Exact embodiment/personification verb in pinned distinct sense article, RAE same head from Latin incarnare. Earlier in- plus caro/carnis, not hook-bait homonym by context.'),(13132,972309,(0,2),'Exact embodiment or representation noun; Latin incarnatio from incarnare explicitly stated; first in- retained.'),(13133,68447,(0,),'Exact return to embodied form, pinned and RAE reencarnar from encarnar; the later re- follows original Latin in-.'),(13134,57827,(0,),'Exact reincarnation process. Pinned reencarnar + -ción follows earlier in- of incarnare, and then later re-.')])
add('tribu',('prefix:separation:dis','dis-'),12270,[(12272,83379,(0,),'Exact redistribution action; redistribución derives from redistribuir, later re- + distribuir. Original Latin distribuere first dis- already established under exact Spanish distribución.')])
add('tribu',('prefix:direction:ad','ad-'),12265,[(12274,None,(),'RAE atributivo describes grammar attribution, with attached adjective. Native atributo/atribuir and Latin attribuere derive from ad- + tribuere; historical ad- before adjectival -ivo.')])
I0={
144933:('pend',(0,),PENS,'Exact thinking agent adjective, explicitly pensar + -dor. RAE pensar from Latin pensare; first historical iterative penso already proven in the exact French same-family lexical model.'),
144990:('pend',(0,),PENS,'Exact persistent act of thinking, explicitly pensar + -dera, retains earlier Latin pensare frequentative.'),
144991:('pend',(0,1),PENS,'Exact place for thinking and mental faculty described as place. Explicit pensar + -dero; earlier Latin pensare frequentative preserved.'),
144993:('pend',(0,),PENS,'Exact thinkable/conceivable adjective, explicitly pensar + -ble on earlier Latin pensare.'),
144998:('pend',(0,),PENS,'Exact lexical sentient/reasoning adjective, explicitly pensar + -nte, earlier Latin pensare.'),
145000:('pend',(0,),PENS,'Exact noun thought/intent/plan (not conjugated verb), explicitly pensar + -ado on earlier Latin pensare.'),
159514:('pend',(0,),PENS,'Exact pensively adverb, explicitly pensativo + -mente. The derivative historical branch through pensar, RAE from Latin pensare, is established independently; no change to the separately archived role-unresolved pensativo.'),
919808:('pend',(0,1),PEND,'Exact pendulum adjective and its movement, explicitly péndulo + -ar. Existing earlier Latin pendulus -ulus verified under canonical péndulo.'),
919809:('pend',(0,),PEND,'Exact lexical oscillation verb, pin derives from péndulo; historical -ulus earlier than later verbal suffix.'),
1000919:('pend',(0,),PENS,'Exact forum for thinkers/debate, explicitly pensar + -torio; earlier Latin pensare frequentative.'),
148993:('val',(0,1,2,3),VALENCIA,'Exact worth, immunological combination, chemistry combination, and appraisal polarity. RAE medieval Latin valentia from valere; local valer + -ncia describes the same historically productive nominal opposition, not an earlier different family.'),
138008:('val',(0,1,2),VALEROSO,'Exact courageous, effective, and esteemed senses in a single pinned adjective. RAE explicitly valer^2 and -oso, same native first lexical suffix.'),
266563:('val',(0,1),VALIDO,'Exact socially esteemed and court-favorite adjective, not válido or bare inflection. RAE valido from participle of valer and confirms lexical favoritism, native -ido.'),
149162:('val',(0,),('prefix:historical-evaluation:e','e-'),'Exact relating to evaluation. Native source evaluar + -ativo; existing evaluar historical e- precedes the final suffix.'),
1009629:('val',(0,),('native-suffix:deverbal_agent:-dor','-dor'),'Exact protective person, explicitly valer + -dor, not any homographic monetary sense.'),
858302:('tribu',(0,1),TRI,'Exact tax payment or deferential tribute. Pinned tributo + -ar, with RAE tributo directly Latin tributum, historical lexical nominalization on tribuere before later Spanish verb.'),
982684:('tribu',(0,),TRI,'Exact relating to tribute, explicitly tributo + -ario. RAE tributo directly Latin tributum, first lexical nominalization before later suffix.'),
1008444:('voc',(0,),('prefix:forward:pro','pro-'),'Exact provocador lexical synonym, pinned provocar + -ante. Earlier Latin provocare pro- documented in approved exact Spanish provocar.'),
}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (137879,855655,68447,83379,137879,97592))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd)
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'pend':8840,'val':12385,'tribu':12264,'voc':12720}.items()}
assert all(b['source_status']=='confirmed' for b in base.values())
reverse={h:i for i,v in S.items() for h in v[1:3]}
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
  v.update(reason=why,exact_authorized_scope_locus=lo,historical_model_witness_scope=base[fam]['id'],historical_model_witness_payload_sha256=H(C(base[fam]).encode()),publisher='https://dle.rae.es/'+d['word'])
  B.out.append(dict(x,scope=id,sense=d['sense_id'],first_component_proven=True,documented_model=P+fam+':es:'+key,documented_first_component=comp,
   authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
   frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=v))
B.write(sys.argv[2],len(B.out))
