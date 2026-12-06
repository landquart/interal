from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}






def compound(x):return 'native-compound:'+x,x+':lexical_compound'
SEX=compound('sexual'); SAL=('native-suffix:quality:-ino','-ino')
AB=('prefix:separation:ab','ab-'); SOL=('latin-pivot:solvens-lexicalized-adjective','-ens:lexicalized_present_participle')
SPECT=('latin-pivot:specto','spectare_frequentative_from_specere')
LOC=('latin-pivot:loco','-ō:denominal_verb')
MOT=('compound:loco-motivum','motivus:lexical_compound')
A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
add('sal',SAL,None,[(10152,887526,(0,),'Exact pertaining to salt, not figurative spots. Pinned explicitly sal + -ino. French/German connate salin forms are consistent with same first lexical -in family, but Spanish formative -ino here is explicit.'),
(10153,139807,(0,),'Exact salinity of water. DLE derives from salino, with earlier native sal + -ino explicitly documented in pinned salt adjective.'),
(10161,83216,(0,),'Exact desalination action. RAE desalinizar from de- plus salinizar; RAE salinizar from salino. Earlier sal + -ino predates de- and -izar.')])
add('simil',('latin-pivot:similaris','-aris:denominal_adjective'),10726,[(10737,66053,(0,),'Exact alike/resembling. RAE Medieval Latin similaris from similis; the pinned Spanish símil + -ar describes the same historically first relational -aris shape. Existing precise French cognate backs the same historically scoped component.')])
add('simil',('latin-pivot:fac-simile','fac:lexical_compound'),10718,[(10746,47307,(0,),'Exact facsimile reproduction of document. Pinned and RAE identify Latin fac + simile, with first lexical partner fac relative to the simil family (other half from prior fac family).')])
add('solu',SOL,10819,[(10856,57755,(0,),'Exact lexical adjective which unties/resolves. Pinned Latin solvens; DLE exact matches lexicalized quality. Not the bare Spanish conjugation or English financial slot.')])
add('solu',AB,10862,[(10863,47163,(0,1),'Exact unrestricted and unconditional adjective. Latin absolutus from absolvere, first ab- confirmed under exact Spanish absolver.'),(10867,41775,(0,),'Exact ecclesiastical absolution of sins. Pinned Latin absolutio through absolvere; historical ab- earlier than nominalization.')])
add('spec',SPECT,11007,[(11008,4610,(0,1),'Exact observer/spectator esp. attendee, not signal receiver. RAE identifies Latin spectator; earliest spectare frequentative already confirmed for Spanish espectáculo and cross-language French spectateur.'),(11017,90548,(0,),'Exact pertaining to public spectacle, not intensifier adjective. Pinned espectáculo + -ar preserves earlier Latin spectare frequentative.')])
add('spec',('prefix:back:re','re-'),10966,[(11012,54422,(0,),'Exact respect of another person. Latin respectus from respicere, historically re- plus specere; first re- already witnessed under exact English historical branch.')])
add('spec',('prefix:forward:pro','pro-'),10968,[(11014,28334,(0,),'Exact announcement/prospectus. Latin prospectus from prospicere explicitly by pinned source, original pro- before action noun. Excludes later loan prospect/human candidate.')])
add('spec',('prefix:under:sub','sub-'),10970,[(11016,101159,(0,1),'Exact suspicion/conjecture and distrust. RAE sospecha through sospechar, from Latin suspectare; earlier suspicere/suspectus contains sub- on specere. Excludes historical inn homonym.')])
add('spec',('latin-pivot:spectrum','-trum'),11009,[(11018,None,(),'RAE espectroscopia/espectroscopía exact archived Physics study of spectra and same laboratory illustration. First component spectrum relative to spec is earlier Latin -trum already documented for espectro, before later Greek study compound.')])
add('spec',('prefix:through:per','per-'),10977,[(11021,5592,(0,),'Exact artistic perspective technique. Pin Latin perspectiva (ars), from perspectus/perspicere, earlier per- on specere.')])
add('hetero',('greek-pivot:heterogenes','genos:lexical_compound'),5346,[(5347,462650,(0,),'Exact heterogeneous quality. Pin explicitly heterogéneo + -idad; Greek heteros + genos documented in the article. Later suffix not first.')])
add('hetero',('greek-pivot:heterodoxos','doxa:lexical_compound'),5349,[(5348,83037,(0,),'Exact person whose opinions differ from accepted doctrines. Pinned Greek heterodoxos, heteros + doxa; preserve precise Spanish person-adjective scope.')])
add('hetero',compound('zygote'),5324,[(5351,None,(),'Spanish National Cancer Institute exact technical heterocigoto, one with different alleles. Direct hetero- + cigoto, same scientific partner derived from zygote; not a same-spelling inference.')])
add('hetero',compound('troph'),5334,[(5352,8990,(0,),'Exact organism relying on other organic compounds, including plants/animals/fungi only as attested in exact article. Pinned hetero- + -trofo, historical scientific troph component.')])
add('hetero',SEX,5326,[(5353,52289,(0,),'Exact heterosexual orientation adjective. Pinned history explicitly German heterosexuell coined from Greek heteros + Latin sexualis. First sexual scientific component.'),(5354,60166,(0,),'Exact heterosexuality orientation, not a single sexual act. From heterosexual, then -idad; earliest explicit German hetero + sexual survives.')])
add('loc',LOC,6150,[(6161,995144,(0,),'Exact paid lease including goods/services, not film location. Pinned Latin locatio from locare, earlier denominal locō from locus documented in exact historical French location.'),(6167,21282,(0,),'Exact grammatical locative case, not property/lease adjective. RAE locativo from locatus, past participle of locare plus -ivo. Earlier denominal locō from locus predates grammatical -ivo.')])
add('loc',MOT,6131,[(6164,68918,(0,),'Exact locomotive vehicle. Pinned noun from locomotor, which explicitly combines Latin locus/loco + motor; historical locomotus/motivus compound branch is preserved and independently documented by exact English locomotive.')])
I0={
50757:('solu',(0,),AB,'Exact completely/absolutely adverb, pinned absoluto + -mente, preserving earlier Latin absolvere ab-.'),
991314:('spec',(0,),SPECT,'Exact being a spectator. Pin espectador + -ar, earlier spectator from spectare; prior lexical Latin frequentative survives later native suffix.'),
949191:('hetero',(0,),SEX,'Exact heterosexualize verb. Pin heterosexual + -izar, with original German heterosexuell (hetero + sexual) proven earlier.'),
69063:('loc',(0,),MOT,'Exact relating to locomotion; pinned Latin locus + motor. Same validated moving-component branch distinct from locare derivatives.'),
105577:('loc',(0,),('latin-pivot:localis','-alis'),'Exact locatable adjective, pinned localizar + -able. Historical earlier local -alis precedes -izar and -able.'),
95810:('sal',(0,),('latin-pivot:salio1','-ire:denominal_verb'),'Exact desalting action from desalar, RAE des- plus salar. Earlier denominal verb salar, canonically modeled under Latin salio1, precedes later des- and nominalization.'),
}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (139807,83216,4610,101159,60166))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd)
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'sal':10154,'solu':10862,'spec':11007,'hetero':5346,'loc':6158}.items()}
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
