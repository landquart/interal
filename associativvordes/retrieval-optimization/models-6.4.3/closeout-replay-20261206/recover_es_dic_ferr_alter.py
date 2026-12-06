from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}





def compound(x):return 'native-compound:'+x,x+':lexical_compound'
ALT=('latin-pivot:alterare','-are:denominative_verb')
ALTR=('native-suffix:practice_or_doctrine:-isme','-isme')
IUD=('latin-pivot:iudex','ius:lexical_compound')
IUS=('latin-pivot:iurisdictio','ius:lexical_compound')
DEC=('native-suffix:deverbal_agent_or_adjective:-dor','-dor')
A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
add('alter',ALT,1726,[(1749,55227,(0,1),'Exact action or effect of changing, and changed state. Pinned Latin alteratio; RAE explicitly Late Latin alterare newly derived from alter. The already evidenced lexical verb -are precedes action -tio, not a rival direct nominal root route.')])
add('alter',('latin-pivot:alternus','-n(us)'),1751,[(1750,85297,(2,),'Exact choice between options. Pinned French alternatif and Spanish alternar both continue alternus (alter + -n-), not a direct nominal alternation on bare alter.')])
add('alter',('latin-pivot:alteritas','-itas'),1719,[(1753,1009747,(0,),'Exact otherness; pinned Late Latin alteritas directly from alter; distinct nominal first suffix -itas.')])
add('alter',ALTR,1745,[(1756,85019,(0,),'Exact selfless concern for other people. Pinned French altruisme; RAE derives from autrui + -isme reshaped under Latin alter. First lexical suffix -isme is already documented by the exact French same word.'),(1757,30038,(0,),'Exact adherent of altruism. RAE and pinned article borrow French altruiste. French Académie and TLFi derive it from altruisme, where original -isme precedes later -iste substitution.')])
add('dic',('latin-pivot:vere-dictum','vere:lexical_compound'),3757,[(3711,84619,(0,),'Exact jury verdict, archived Latin vere + dictum/veredictus linking earlier vere compound element with dicere family, not a generic administrative opinion.')])
add('dic',('prefix:away:de','de-'),3656,[(3712,8024,(0,),'Exact consecrate or dedicate to a determined end. Pinned Latin dedicare, earliest de- already established under exact English dedicate; separate from generic Spanish decir.')])
add('dic',('prefix:before:prae','prae-'),3709,[(3715,84555,(0,),'Exact action of predicting. Latin praedictio nominalization after earlier prae- + dicere; approved Spanish predecir already proves first prefix.')])
add('dic',('latin-pivot:benedico','bene-:lexical_compound'),3697,[(3718,76295,(0,),'Exact blessing action. Pinned Old Spanish bendicion from Latin benedictio; original benedicere (bene + dicere) earlier than nominalization, as exact French witness.')])
add('dic',IUD,3721,[(3722,None,(),'RAE judicatura 1a exact archives office of judge/magistrate and illustration. Latin iudicatura comes from iudicare ultimately through iudex, already first ius compound established under judicial.'),(3725,881006,(0,),'Exact assignment/adjudication action; pinned Latin adiudicatio includes later ad- on iudicare, earlier iudex compound with ius. Archive gloss matches exact slot.')])
add('dic',IUS,3764,[(3726,80835,(1,),'Exact authority to judge/apply laws. Latin iurisdictio forms with ius, distinct historical formation from iudex despite identical normalized component label.'),(3727,988815,(0,),'Exact relating to jurisdiction, RAE from jurisdicción; historical Latin iurisdictio already proves earlier ius, separate from iudex branch.')])
add('ferr',('native-suffix:material:-oso','-oso'),None,[(4131,85807,(0,),'Exact iron-related/ferrous substance reading. RAE ferro- plus -oso, pin specifies iron content and especially ferrous combinations; first technical qualifying -oso.')])
add('ferr',('french-pivot:ferrique','-ique'),4123,[(4132,998205,(0,),'Exact of or pertaining to iron, not limited to Fe3+. RAE explicitly French ferrique from Latin ferrum + French -ique; pin confirms root. Distinct from directly inherited Latin ferreus.')])
add('ferr',('technical-suffix:mineral:-ita','-ita'),None,[(4133,991171,(0,),'Exact metallic alpha-ferrite phase, not ceramic electromagnetic sense. RAE directly documents ferrum + technical -ita, pinned relates to fierro/ferrum.')])
add('ferr',compound('magnético'),None,[(4135,47039,(0,),'Exact ferromagnetic adjective, RAE refers to ferromagnetismo. Ferro- plus magnético/magnetismo both share earliest lexical magnetic component, not a material suffix.')])
I0={
552302:('dic',(0,1),DEC,'Exact saying/eloquent adjective; pinned explicitly decir + -dor. Same earliest suffix for distinct readings.'),
552303:('dic',(0,),DEC,'Exact speaking poet/troubadour noun; pinned explicitly decir + -dor. Not a bare conjugated form.'),
885526:('dic',(0,),('latin-pivot:veridicus','veri-:lexical_compound'),'Exact truthful adjective from Latin veridicus, valid historical truth partner veri- before dic-; distinct from the legal vere-dictum lexical compound.'),
901898:('alter',(0,),ALT,'Exact adjective one that changes, from alterar + -dor, earlier Late Latin alterare on alter per RAE.'),
903085:('alter',(0,),ALT,'Exact changeable adjective, from alterar + -ble, earlier Late Latin alterare -are precedes later derivation.'),
1009745:('alter',(0,1,2),ALT,'Exact change-causing or therapeutic restorative adjective senses. Native alterar + -nte preserves earliest Latin alterare already established. Not a finite form.'),
64738:('alter',(0,),ALTR,'Exact altruistically adverb; altruista derives through French altruiste from altruisme, earlier -isme as bound French witness.'),
1009850:('alter',(0,),ALT,'Exact healthful changing adjective, pinned alterar + -ativo; earlier RAE Late Latin alterare on alter precedes -ativo.'),
}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0)|{48229},pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (988815,85807,47039))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd)
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'alter':1726,'dic':3706}.items()}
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

side=[]
for id,w in p.items():
 if (w['family'],w['word'],w['language'])!=('et11:family:ferr','fierro','es'):continue
 d=json.loads(B.c.execute('select payload from intake_identity where id=?',(id,)).fetchone()[0]); assert d['production'] is False
 lo,=w['exact_article_loci']; e=ev(48229,(lo[4],))
 assert lo in d['source_loci'] and lo[3] in (e['raw_sha256'],e['trimmed_raw_sha256']) and not w['protected']
 side.append(dict(scope=id,family=d['family'],sense=d['sense_id'],lexeme=d['lexeme_id'],source=e,exact_authorized_scope_locus=lo,
 publisher='https://dle.rae.es/fierro',preserves_membership=True,model_assignment=None,diagnostic_role='inherited_base_no_lexical_first_formative',
 reason='Pinned Latin ferrum → Spanish fierro (variant of hierro). Lexical sense changes add no attested derivational formative. Methodological base-role gate not acted here.'))
assert len(side)==8
gz=gzip.compress(''.join(C(x)+'\n' for x in sorted(side,key=lambda y:y['scope'])).encode(),mtime=0)
Path(sys.argv[3]).write_bytes(gz);print(len(side),H(gz))
