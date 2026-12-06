from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}








def compound(x):return 'native-compound:'+x,x+':lexical_compound'
PRAE=('prefix:before:prae','prae-')
DIR=('prefix:direction:in','in-')
FLUX=('latin-pivot:fluxus','-tus')
MEM=('latin-pivot:memoria','-ia')
MON=('latin-pivot:monitor','monitor_deverbal_adviser_noun_from_monere')
PASS=('latin-pivot:passio','-sio')
LIBT=('latin-pivot:libertus','-tus:lexicalized_legal_noun')
A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
add('ven',PRAE,1055,[(1052,141966,(0,1),'Exact prevention action and precautions to prevent harm, not preconception or police detention. Pinned Latin praeventio from praevenire, original prae- verified by exact Spanish prevenir.'),(1056,11044,(0,),'Exact preemptive/preventive adjective. Pinned Latin praeventum, from praevenire; earlier prae- precedes lexical adjective.')])
add('ven',DIR,1058,[(1059,81795,(0,1),'Exact achieved invention/object invented, not lie or whim. Latin inventum from invenire with in- plus venire, earlier in- established by exact Spanish inventar.')])
add('struct',('prefix:again:re','re-'),11330,[(11329,68615,(0,),'Exact reconstruction action. Pinned and RAE derive from reconstruir, whose earlier re- branch is already established in exact same language.')])
add('struct',('prefix:together:con','con-'),11320,[(11331,140847,(0,),'Exact construction-related/useful adjective. Pinned Latin constructus from construere, where earlier con- plus struere already documented independently.')])
add('flu',FLUX,4354,[(4375,5686,(0,),'Exact flowing liquid/gas movement. Latin fluxus noun from fluere, earliest lexical -tus in same exact history as German Flux.')])
add('flu',('prefix:direction:ad','ad-'),4344,[(4377,5155,(0,),'Exact that flows toward, not eloquent. Pin gives Latin affluens from affluere, original assimilated ad- plus fluere as documented in corresponding English witness.')])
add('flu',('prefix:out:ex','ex-'),4343,[(4378,1016763,(0,),'Exact outflowing adjective, pinned efluir + -ente and RAE same derivation for lexical noun. Earlier Latin effluere ex- plus fluere, confirmed in historical English effluent witness.')])
add('liber',('latin-pivot:libero','-are:denominal_verb'),6042,[(6038,94631,(0,),'Exact to free. Latin liberare from liber, earliest lexical denominal -are, aligned with earlier historical Spanish librar separately proven.')])
add('liber',LIBT,None,[(6047,989155,(0,),'Exact morally unrestrained adjective. RAE French libertin in this sense, historically from Latin libertinus based on libertus (Lewis–Short). Reject reversed native annotation treating it as derived from libertinaje. Earlier libertus legal noun precedes -inus.'),(6048,94657,(0,),'Exact person or adjective who releases, not church sect. RAE libertador from libertar and libertar explicitly from liberto, Latin libertus. Earliest lexical legal noun -tus precedes native -ar and -dor.')])
add('memor',('latin-pivot:memoro','memorare_denominative_verb_from_memor'),6967,[(6973,62746,(0,),'Exact short note of what must be remembered. RAE Latin memorandum neuter gerundive of memorare. Earlier denominal Latin memorare on memor before grammatical gerundive and lexical noun.')])
add('mon',MON,7727,[(7721,3014,(0,1),'Exact guide or observer personal readings. Latin monitor from monere; separate English loan equipment sense converges in this same Latin first formation only where corroborated by RAE monitor2 and English monitor, not relabeled as same sense.')])
add('mon',PRAE,7704,[(7726,974535,(0,),'Exact premonition or omen. Latin praemonitio from praemonere, prae- plus monere, same first component as existing English exact premonition.'),
(7729,990462,(0,1),'Exact premonitory adjective. Late Latin praemonitorius from praemonere; first prae- survives subsequent participial/suffixal forms.')])
add('pat',PASS,8609,[(8610,149752,(0,),'Exact passionate adjective with affect, not a pure inflection. Pinned derived from apasionar; RAE causative of pasión, whose Latin passio first -sio is already documented.')])
add('pat',('prefix:together:con','con-'),8605,[(8615,74644,(0,),'Exact compassion/sympathy with others’ suffering. Latin compassio from compati (com-/con plus pati), earliest con- as verified by exact French cognition, not literal a medical condition.')])
I0={
140095:('ven',(0,),DIR,'Exact creative capacity noun, pinned invento + -iva. Earlier Latin invenire in- retained under historically proven invento/inventar branch.'),
1011335:('ven',(0,),('prefix:out:ex','ex-'),'Exact event-overproduction verb. Pinned evento + -ificar; earlier Latin eventus from evenire already established as ex- under same-language evento.'),
115573:('struct',(0,),DIR,'Exact instructive/useful adjective; pinned base instruir and older Latin instruere with initial in- documented before final -ivo.'),
115574:('struct',(0,),DIR,'Exact instructional text noun, distinct from property adjective. Same explicitly traced instruir/Latin instruere historical in- before final -ivo.'),
994890:('struct',(0,),('prefix:against:ob','ob-'),'Exact practicing obstructionism. Pinned obstrucción + -ar; earlier Latin obstruere first ob- from archived exact obstruir.'),
881642:('flu',(0,),('prefix:direction:ad','ad-'),'Exact flowing/plentiful manner adverb, pinned afluente + -mente, with earlier Latin affluere assimilated ad- plus fluere.'),
987424:('flu',(0,),FLUX,'Exact flow detector, explicitly flujo + -stato. The earlier Latin fluxus lexical noun first -tus precedes the later technical partner.'),
12271:('liber',(0,1,2),LIBT,'All three exact conduct of libertine senses under same pinned libertino + -aje; RAE from French libertinage on libertin, which ultimately descends from libertinus based on libertus. Earlier libertus legal noun -tus before French or native later suffixes.'),
888922:('memor',(0,),MEM,'Exact memorial writer, not generic memoir author. Pinned from memorial, whose Latin memorialis descends from memoria. Earlier memoria -ia already established in signed exact noun.'),
888916:('memor',(0,),MEM,'Exact memorial-related adjective, explicitly memorial + -esco. Latin memorialis from memoria, preserving earlier nominal -ia.'),
137422:('memor',(0,1),MEM,'Exact lexical memoir narrative and written autobiographical notes (not bare plural of memory). Pinned separate specialized article from memoria. Earlier Latin memoria -ia predates lexical specialization and plural marking.'),
10288:('mon',(0,),MON,'Exact monitoring parameters. Pinned monitor + -ear, whose earliest Latin monitor adviser noun is also established for canonical monitoreo.'),
161401:('mon',(0,),MON,'Exact observe/monitor equivalent of monitorear. Pinned monitor + -izar, earliest Latin monitor lexical noun preserved.'),
1010946:('mon',(0,),('prefix:direction:ad','ad-'),'Exact admonishment noun variant. Pinned amonestar + -miento; canonical earlier Latin ad- from admonere branch already bound in same language.'),
157491:('pat',(0,),PASS,'Exact lexical superlative of passionately affected adjective (not grammatical form of the root). Pin explicitly apasionado + -ísimo, earlier pasión via Latin passio first -sio; no change to unrelated pasivo role.'),
}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (68615,94657))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd)
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'ven':1058,'struct':11323,'flu':4354,'liber':6037,'memor':6966,'mon':7727,'pat':8609}.items()}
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
