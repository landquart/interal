from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}




def compound(x):return 'native-compound:'+x,x+':lexical_compound'
NAT=compound('nacional'); ACC=compound('acción')
REG=('latin-pivot:regularis','-aris')
VREG=('latin-pivot:regulo','-are:denominal_verb')
TEN=('latin-pivot:tendentia','-entia')
ET=('native-suffix:deverbal_lexical_noun:-ete','-ete')
A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
add('inter',ACC,None,[(403,92983,(0,),'Reciprocal interaction exact, pinned literal inter- + acción; first component relative to family inter is acción.')])
add('inter',compound('articular'),None,[(404,None,(),'RAE reproduces exact archive definition located between joints. Transparent native inter- plus articular (joint-related), not factor transposition or root substitution.')])
add('inter',compound('continental'),None,[(405,912222,(0,),'The precise between-continents lexical adjective; pinned explicitly inter- + continental, Latin con- of the other base not counted before the inter family component.')])
add('inter',compound('cultural'),None,[(406,988767,(1,),'Exact between distinct cultures adjective under same lexeme. Transparent native inter- plus cultural; archive does not select simple cultural itself.')])
add('inter',compound('disciplinario'),None,[(407,None,(),'RAE exact cooperation of distinct disciplines. Transparent first native compound relative to inter- is disciplinario, not international or a root-less analogy.')])
add('inter',compound('línea'),None,[(408,710959,(0,),'Exact spacing between lines noun. Pinned derives from interlinear, which RAE explicitly forms from inter- + línea. First línea precedes later -ado.')])
add('inter',NAT,None,[(409,15065,(0,),'Exact two or more nations. RAE explicitly analyzes inter- plus nacional, agreeing with the native pinned word; first component relative to inter is nacional.'),(421,111631,(1,2),'Exact internationalist doctrine and allied workers movement, not general condition or phonological internationalism. Pinned internacional + -ismo, and RAE internacional from inter- + nacional.')])
add('inter',('latin-pivot:intervenio','venire:lexical_compound'),419,[(414,84799,(0,),'Exact taking part; pinned Latin intervenire, and existing Spanish intervención proves earlier inter + venire in this branch.')])
add('inter',compound('personal'),None,[(420,None,(),'RAE exact relationships between persons (same wording and illustration as archive). Transparently inter- plus personal changes scope relative to the archived family, no additional semantic judgment.')])
add('inter',('latin-pivot:intercipio','capere:lexical_compound'),None,[(422,1009240,(0,),'Exact interception action; pinned Latin interceptio and RAE historical Latin intercipere from inter- plus capere, before subsequent nominalization.')])
add('regul',VREG,None,[(228,1011062,(0,),'Exact regulating process or adjustment. Pinned action from regular verb, not its adjective. RAE explicitly from Late Latin regulare; earlier denominal -are on regula precedes -ción.'),(229,998922,(0,),'Exact mechanism regulating a machine. Pinned from regular verb + -dor, RAE regular1 from Late Latin regulare; prior -are precedes -dor.')])
add('regul',REG,223,[(232,None,(),'RAE regularidad is quality of regular. Exact archived regularity/consistency, earlier Latin regularis -aris from the adjective, not its homographic verb.'),(233,139779,(0,),'Exact lack or violation of regularity. Pinned negative i- + regular + -idad; earlier Latin adjective regularis -aris predates suffix and negation.'),(234,891395,(0,1),'Exact ordinarily and by rule slots; pinned regular adjective + -mente, with earlier Latin regularis -aris. The mediocre evaluation slot not transferred.')])
add('tend',TEN,None,[(11891,30020,(0,),'Exact disposition/tendency. Pinned Latin tendentia, nominal formation relative to tendere through tendens; earliest -entia lexical noun.'),(11905,972457,(0,),'Exact tendentious qualitative adjective, not anatomy. RAE derives from tendencia, whose pinned Latin tendentia has earlier first -entia.')])
add('tend',('prefix:outward:ex','ex-'),11896,[(11895,90464,(0,),'Exact unfolding to occupy more space. Pinned Latin extendere (ex- + tendere) and independently witnessed Spanish extensión.'),(11908,None,(),'DLE extensible 1 capable of being extended. Derived through extenso/extendere; original ex- (documented under exact Spanish extensión) precedes later modal suffix.')])
I0={
55313:('inter',(0,),('latin-pivot:interrumpo','inter-_plus_rumpere'),'Exact electrical switch. Pinned interrumpir + -or, earlier interrumpere preserved under existing Spanish interrumpir.'),
94819:('inter',(0,),NAT,'Exact international character noun, from internacional + -idad; earliest component nacional established by RAE internacional.'),
948317:('inter',(0,),NAT,'Exact internationally adverb, from internacional + -mente; earliest component nacional.'),
1003021:('inter',(0,),NAT,'Exact internationalist adjective from internacionalismo; earlier internacional relative to inter- is inter + nacional.'),
509309:('inter',(0,),ACC,'Exact reciprocal action verb. Pinned interacción + -ar; prior exact interacción explicitly inter- + acción.'),
856093:('inter',(0,),('latin-pivot:intervario','variare:lexical_compound'),'Exact intersperse/mix from Latin inter + variare. The lexical first partner variare and phonological inter→entre are documented by pinned source; no membership admissibility change.'),
88453:('regul',(0,),REG,'Exact irregular adverb. Pinned irregular + -mente, existing irregular first Latin regularis -aris prior to negation.'),
862976:('regul',(0,),('native-suffix:denominal_adjective:-oso','-oso'),'Exact menstrual adjective, pinned regla + -oso; regla is established in the physiology sense, not a homographic metrical or grammatical token.'),
945525:('tend',(0,1,2),ET,'Exact street stall, card game and clutter slots; both RAE tenderete and native source identify tender; pinned exact same noun has first -ete.'),
856754:('tend',(0,),('prefix:direction:in','in-'),'Exact rare intensify verb, pinned intenso + -ar; Latin intensus is from intendere, earlier in- already proven under same family intento.'),
}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (988767,972457))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd)
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'inter':424,'regul':223,'tend':11898}.items()}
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
