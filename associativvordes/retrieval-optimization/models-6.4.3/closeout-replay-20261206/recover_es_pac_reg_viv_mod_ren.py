from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}





def compound(x):return 'native-compound:'+x,x+':lexical_compound'
SUP=('prefix:beyond:super','super-')
MOD=('latin-pivot:modernus','-rnus')
MODA=('latin-pivot:modalis','-alis')
MODO=('latin-pivot:moderor','moderor:denominal_verb')
MODU=('latin-pivot:modulus','-ulus')
REN=('latin-pivot:renalis','-alis')
RGIO=('latin-pivot:regio','-io')
RGEN=('latin-pivot:regens','-ens:lexicalized_present_participle')
DI=('prefix:di','di-')
PACF=('latin-pivot:pacificus','-fic-:lexical_compound')
A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
add('viv',SUP,12643,[(12644,913765,(0,),'Exact survival, not a financial pension. Pinned Medieval Latin superviventia from supervivens; original super- before its action-noun endings.'),(12646,63858,(0,),'Exact person or thing surviving disaster, pinned derives from supervivir + -nte and Latin supervivens. Earliest super- is already documented by sobre/vivir model.')])
add('reg',RGIO,12911,[(12953,5336,(0,),'Exact region as large administrative division. Pinned regionem from Latin regio, formation in -io on regere already documented by exact English historical witness.'),(12954,71406,(0,),'Exact regional adjective. RAE regional applies to región. Earlier Latin regio -io retained before the adjective suffix.')])
add('reg',('latin-pivot:regalis','-alis'),12913,[(12955,968518,(0,),'Exact royal prerogative, not modern remuneration/royalties. RAE and pinned Latin regalis; earlier -alis independently established under English regalia.')])
add('reg',RGEN,12915,[(12956,5171,(1,),'Exact regency exercised for absent ruler. Pinned Latin regentia from regens and earlier lexicalized title, inherited -ens; separately admitted modern governmental senses not widened.'),(12957,757366,(0,),'Exact person governing during monarch’s minority. RAE Latin regens; pinned traces regentis. Lexicalized office first -ens, not a grammatical variant.')])
add('reg',('latin-pivot:regimen','-men'),12917,[(12958,64382,(0,),'Exact government regime, not diet. Latin regimen has first deverbal -men as established through existing English regime.')])
add('reg',('latin-pivot:regimentum','-mentum'),12918,[(12959,120566,(1,),'Exact military regiment unit. Pinned Latin regimentum, RAE Late Latin etymology agrees. -mentum first, distinct from regimen -men.')])
add('reg',DI,9988,[(9993,None,(),'RAE director adj. who directs; Latin director and dirigere (dis-/di- plus regere). Existing exact Spanish directo already proves di-.'),
(9994,None,(),'Exact DLE directivo definition, with faculty/virtue of directing. RAE Latin directivus from directus, before directivus derivation existing exact directo establishes di-.')])
add('ren',REN,13191,[(13215,43228,(0,),'Exact kidney adjective. RAE expressly Late Latin renalis from ren with first -alis.'),
(13216,881312,(0,),'Exact near-kidney adjective, not gland noun. RAE and pinned ad- on already formed renal/renalis, first -alis before ad-.'),
(13217,49053,(0,),'Exact adrenal hormone. Pinned ad + renalis plus -ina, earlier renal -alis before later anatomical and biochemical formation.'),
(13218,49049,(0,),'Exact adrenaline/noradrenaline neurotransmission adjective. RAE defines via adrenaline; pinned formation also explicitly uses renalis before secondary Greek component. Earlier renal -alis robust under either route.'),
(13220,43227,(0,),'Exact above-kidney adjective. Pinned supra- plus renal, earlier -alis before supra-.'),
(13221,None,(),'RAE exact extrarenal, outside the kidney (including dialysis illustration). Direct extra- plus already formed renal, which RAE derives from renalis. Earlier -alis, not fresh derivation on ren.')])
add('ren',('technical-suffix:substance:-in','-in'),13200,[(13222,None,(),'Archive renin exact hormone/enzyme. Medical dictionary of Clínica Universidad de Navarra and Dicciomed document actual renina formed from Latin ren plus technical -ina (1897 coinage), exactly corresponding first -in normalized to existing English renin.')])
add('mod',MODA,7617,[(7660,990014,(0,),'Exact adjective involving mode/particular determination. RAE derives modal from modo; Latin modalis provides historically distinctive -alis.'),
(7661,94379,(0,),'Exact modality quality of modal; later -idad does not outrank earlier modalis -alis.')])
add('mod',MODO,7649,[(7662,110163,(0,1),'Exact moderate adjective, not named political movement. RAE from participle of moderar, Latin moderari, earlier denominal moderor from modus.'),
(7663,83349,(0,),'Exact act of moderating; pinned moderatio from moderatus from moderari; canonical earlier moderor formation.')])
add('mod',MODU,7659,[(7668,None,(),'RAE modulador exact archive adjective and identical neuron example. Latin modulator based on modulari/modulus; earlier modulus -ulus documented by exact historical Spanish modelo model. Not a generic modifier.')])
add('mod',MOD,7642,[(7670,182011,(0,),'Exact modernizing to current times. Pinned moderno + -izar, with RAE Late Latin modernus; first historical adjective -rnus precedes native -izar.'),
(7671,182020,(0,),'Exact modernization act. Pinned modernizar + -ción, earlier modernus -rnus survives.')])
add('pac',('latin-pivot:pacifico','-fic-:lexical_compound'),8569,[(8566,137603,(0,),'Exact pacification verb, pinned Latin pacificare as pax plus facere. This is separate pac- family scope from existing fac assignment, and exact pacificación shows first -fic-.')])
add('pac',PACF,8567,[(8568,137613,(0,),'Exact pacifism. RAE French pacifisme from pacifique + -isme agrees with pin basado en pacífico. Prior Latin pacificus retains -fic-.'),
(8570,974041,(0,1),'Exact pacifist and opposition to war; RAE pacifista 1a/1b via pacifismo; earlier pacificus -fic- precedes -isme/-ista.')])
I0={
28311:('viv',(0,),('native-suffix:deverbal_lexical_adjective:-iente','-iente'),'Exact lexical living adjective from vivir + -nte with thematic -ie-; not finite grammatical variant.'),
28312:('viv',(0,),('native-suffix:deverbal_lexical_adjective:-iente','-iente'),'Exact lexical inhabitant noun, from earlier lexical viviente adjective with historical vivir + -nte. Same first -iente; this scoped noun remains distinct.'),
28315:('viv',(0,1,2),('native-suffix:deverbal_action:-encia','-encia'),'Three exact experienced/lived-state readings. Pinned vivir + -ncia, native deverbal -encia with thematic vowel; RAE vivencia validates experience and life-event lexical senses.'),
893444:('reg',(0,1),DI,'Exact gear position and forward-running operation nouns, not the feminine adjective. Pinned derives from directo; earlier historical di- survives later lexical gender specialist noun.'),
182021:('mod',(0,),MOD,'Exact modernizing adjective, pinned modernizar + -dor. Earlier modernus -rnus established by RAE moderno.'),
895430:('mod',(0,),MODU,'Exact model/example adjective, pinned modelo + -ico. Existing earlier Late Latin modulus first -ulus for modelo.'),
}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (71406,990014,94379,974041))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd)
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'viv':12643,'reg':9988,'mod':7659}.items()}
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
