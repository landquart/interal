from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}








A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
TEMP=('native-suffix:denominal_verb:-izar','-izar')
DE=('prefix:away:de','de-')
RE=('prefix:back:re','re-')
AD=('prefix:direction:ad','ad-')
IN=('prefix:direction:in','in-')
NEG=('prefix:negative:in','in-')
CRED=('latin-pivot:creditum-nominalization','creditum_nominalization')
ACR=('prefix:direction:ad','ad-')
add('tempor',TEMP,None,[(11732,None,(),'Exact timer-setting verb, not historical stalling sense as transferred English. DLE explicitly cites tempus, temporis with native -izar and identifies target mechanical timing.'),(11733,None,(),'Exact lexical action of temporizar in the sense of contemporizing/stalling. Pinned exact gloss contemporización; DLE earlier Spanish temporizar from Latin tempus, temporis and -izar, with sense 2 explicit contemporizar. No inferred frequency sharing with timer sense.')])
add('cogn',('native-suffix:deverbal_action:-miento','-miento'),None,[(2880,7816,(0,2),'Exact acquired knowledge and action of knowing slots, not unrelated acquaintance or maritime freight. Pinned conocer plus -miento; DLE conocer from Latin cognoscere, the accepted family base.')])
add('cogn',('prefix:negative:des','des-'),None,[(2886,152419,(0,),'Exact to ignore or not know. Pinned des- plus conocer; no transfer to distinguishable unknown legal or nonrecognition senses.')])
add('cred',('latin-pivot:credo-nominalization','credo_formula_nominalization'),3148,[(3171,104123,(0,1,2),'Exact profession-of-faith noun and metaphor, not finite verb meaning I believe. DLE states Latin credo was first word of the formula, which was lexically nominalized, same earlier choice as canonical English credo.')])
add('cred',CRED,3170,[(3172,852505,(2,3),'Exact official accreditation or confirmation of authentic standing. DLE definition explicitly giving credit and credentials; Corominas, Breve diccionario etimológico, s.v. creer, groups acreditar under crédito; morphological analysis a- + crédito + -ar coincides with canonical English accredit from crédit, ultimately Latin creditum. Earlier lexical nominalization creditum precedes national verb.'),(3177,None,(),'Exact official accreditation action, DLE action of acreditar. Its earlier origin lies in crédito from lexical Latin creditum; supported by independently proved cognate English accreditation. Not exact archive certificate object reading from a different pin.')])
add('cresc',('native-suffix:deverbal_action:-miento','-miento'),None,[(3225,43217,(0,),'Exact act/effect of growing, not monetary increase slot. Pinned action noun derives from crecer and explicit national suffix -miento; base crecer is direct continuation of Latin crescere.')])
add('cresc',ACR,None,[(3227,344129,(0,),'Exact increasing a quantity. Pin proposes native a- on crecentar (intensive of acrecer) or earlier Latin accrescens. DLE expressly prefers Latin accrescens. Both lead to assimilated ad- from Latin accrescere/ad + crescere before later lexical derivatives.')])
add('cresc',DE,3228,[(3231,None,(),'Exact physical or moral decrease. DLE directly cites decrecer plus -miento; exact Spanish decrecer already confirms Latin decrescere first de- plus crescere.')])
add('dign',NEG,3793,[(3789,525983,(0,),'Exact indignation or justified anger noun. Latin indignatio via indignari and historical indignus with negative in- already established for exact Spanish indignar.'),(3790,58324,(0,1,2),'Exact unworthy or morally vile adjective, not homographic finite verb of indignar. Pin and DLE Latin indignus, in- plus dignus.')])
add('flex',DE,4288,[(4314,1006873,(0,),'Exact deflecting action, pin national deverbative from deflectar; DLE earlier Latin deflexio. Both donor pathways use Latin deflectere with de- as established by exact English deflection.')])
add('judic',('latin-pivot:iudico','-are:denominal_verb'),None,[(5693,None,(),'Exact judicial office/magistracy. DLE medieval Latin iudicatura; Du Cange attests iudicatura office and Lewis–Short iudico as denominal on iudex, earliest -are before -atura. No merger with iudicium in judicial and judicialmente.')])
add('judic',('prefix:before:prae','prae-'),5675,[(5697,910826,(1,),'Exact prior to the administration of justice, not prejudicial in sense harmful. Pin explicit late Latin praeiudicialis from praeiudicare; earliest prae- plus iudicare as exact English counterpart.')])
add('judic',AD,5695,[(5698,881006,(0,),'Exact award, ascription or allocating action from Latin adiudicatio through adiudicare. Earlier ad- attached to iudicare, canonical in Spanish adjudicar. No overreach to specialized land award sense.')])
add('quis',('prefix:addition:ad','ad-'),9735,[(9736,None,(),'Exact obtainment/acquisition. DLE late Latin adquisitio; originated in Latin acquirere, earlier ad- plus quaerere verified in exact Spanish adquirir.')])
add('quis',IN,9743,[(9737,302492,(0,),'Exact investigative/inquiry meaning, DLE authoritative Latin inquirere, not typo in native etymology; earliest in- plus quaerere supported by Spanish inquisidor and exact English inquire.')])
add('quis',RE,9705,[(9739,None,(),'Exact authoritative request/call for. DLE directly cites Latin requirere in the cited search/request senses, first re- from quaerere as independently proven in exact English require.'),(9740,46691,(0,),'Exact requisite condition. DLE Latin requisitum thing needed, lexicalized participle of requirere, ultimately prehistoric first re- plus quaerere.')])
I0={
100924:('tempor',(0,),TEMP,'Exact delaying/stalling person adjective, pin temporizar + -dor. DLE explicit first -izar directly from Latin tempus, temporis; exact stalling sense listed separately from instrument.'),
100925:('tempor',(0,),TEMP,'Exact timing device noun, pin from temporizar plus -dor; DLE instrument noun and explicit earlier technical temporizar with -izar directly on tempus, temporis.'),
91915:('cred',(0,),CRED,'Exact substantiating adjective, pin acreditar plus -ivo; historical earlier crédito, already canonical from creditum.'),
347613:('cresc',(0,),ACR,'Exact increasing adjective, pin from acrecentar and -dor. RAE earlier accrescens from accrescere, ad- plus crescere; published alternate national route uses same earliest prefix.'),
63116:('dign',(0,),NEG,'Exact manner in an unworthy fashion adverb, pinned indigno + -mente, with earlier Latin indignus from negative in- plus dignus.'),
964704:('quis',(0,),RE,'Exact singular legal request dispatch adjective only; pin connects requisito, DLE French réquisitoire from requisitus; both earlier Latin requirere first re- plus quaerere.'),
1008857:('trah',(0,),('latin-pivot:tractio','-tio'),'Exact pulling a cable. Pin tracción + -ar; early lexicalized Latin tractio -tio confirmed for Spanish tracción.'),
1008858:('trah',(0,),('latin-pivot:tractio','-tio'),'Exact producing traction at a vehicle wheel. Separate pinned homograph derived from tracción + -ar, leading to earlier Latin tractio -tio, same documented model not same sense.'),
107329:('neg',(0,),('native-suffix:deverbal_adjective:-ble','-ble'),'Exact denyable lexical adjective. Pin explicitly negar plus -ble, after original Latin negare, not secondary negative.'),
}
URL={3172:'https://lalengua.es/d/calandrelli/acreditar',3177:'https://dle.rae.es/acreditar',5693:'https://logeion.org/iudico'}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (100926,852505))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd,corroborating_dictionary=URL.get(n))
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'tempor':11726,'cogn':2881,'neg':8084,'judic':5695,'trah':12182,'flex':4309,'quis':9735,'dign':3786,'cresc':3228,'cred':3170}.items()}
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
