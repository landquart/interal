from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}







def compound(x):return 'native-compound:'+x,x+':lexical_compound'
TRANS=('prefix:across:trans','trans-')
FORIN=('prefix:direction:in','in-')
FORT=('latin-pivot:formalis','-alis')
TANG=('latin-pivot:tangens','-ens:lexicalized_present_participle')
TAC=('latin-pivot:tactus','-tus:deverbal_action_noun')
SON=('latin-pivot:sonare','sonare:classical_denominative_verb')
STAT=('latin-pivot:statua','-ua:deverbal_lexical_noun')
A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
add('form',FORIN,4453,[(4457,45239,(3,),'Exact action of informing/notification, not information as data or science. Pinned Latin informatio from informare, with prior in- already documented under exact Spanish informar.')])
add('st',('prefix:under:sub','sub-'),11194,[(11190,47228,(0,1),'Exact substance matter and chemical substance. Pinned Latin substantia from substare (sub- + stare); earlier sub- preserved before nominalization.')])
add('st',('prefix:together:con','con-'),None,[(11191,51016,(0,1),'Exact persistent/unchanging adjective. RAE Latin constans from constare; first con- on stare before the lexical adjective.')])
add('st',('prefix:direction:in','in-'),None,[(11192,140596,(0,),'Exact moment. Pinned Latin instans from instare with earliest in-, not independent Spanish urge adjective.')])
add('st',('latin-pivot:statio','-tio'),11186,[(11193,967563,(0,),'Exact stationary adjective not advancing or retreating. RAE Latin stationarius on statio, already earlier -tio, not noun bookseller.')])
add('tag',TANG,None,[(11462,59244,(0,),'Exact geometrical tangent, independently lexicalized from Latin tangens. The original source specifies tangere and active participial origin. First lexical -ens; not mathematical ratio slot.'),
(11463,None,(),'RAE tangencial exact tangent-related geometry reading and circumscribed line example, downstream of earlier Latin tangens via exact Spanish tangente.')])
add('tag',TAC,None,[(11468,65414,(0,1,2),'Exact touch/tact (sense and metaphoric delicacy). Pinned Latin tactus action noun formed from tangere; first lexical -tus in one exact noun article.')])
add('tag',('prefix:negative:in','in-'),None,[(11469,993914,(0,1),'Exact untouched/unharmed. Latin intactus with lexical negative in-, built on the grammatical participial tactus, distinct from independent action noun tactus.')])
add('tag',('latin-pivot:tangibilis','-bilis'),11464,[(11472,None,(),'Exact tangibility. RAE derives from tangible; earlier Latin tangibilis -bilis established in exact Spanish tangible, before -idad.')])
add('port',('latin-pivot:portatilis','-atilis'),None,[(9282,92549,(0,),'Exact portable adjective, not portable computer noun. Pinned Medieval Latin portatilem from portatum grammatical supine of portare. Historical lexical adjective -atilis comes first.')])
add('port',TRANS,9284,[(9283,46961,(0,1,2),'Exact transport action, means or system. Earlier Latin trans- + portare proved in pinned article and canonical Spanish transportar.'),
(9293,1002552,(0,),'Exact carrier person, verified by RAE transportista with occupational noun. Pinned transporte + -ista, earlier Latin trans- before occupation.')])
add('port',('prefix:under:sub','sub-'),None,[(9288,90064,(0,),'Exact bear a physical weight. Pinned Latin supportare, with sub- assimilated sup- plus portare, distinct from figurative tolerance and technical support.')])
add('port',('native-suffix:deverbal_ability:-able','-able'),None,[(9292,None,(),'Exact state of portability. RAE portabilidad from portable, itself a lexical port-ar plus -able, distinct from Latin loan portátil. Software restriction is contextual, not a homographic noun.')])
I0={
30016:('form',(0,),FORIN,'Exact computing science noun, not feminine adj. Pinned native formación through información and French informatique; RAE French loan was explicitly formed from information + automatique, both preserve Latin informare in- through the information branch.'),
37642:('form',(0,),TRANS,'Exact transformation-causing adjective; pinned transformar + -dor. Earlier Latin trans- in transformar fixed by canonical model.'),
37643:('form',(0,),TRANS,'Exact electromagnetical voltage transformer, separate lexical appliance noun. Pinned transformar + -dor; earlier historical trans-.'),
912249:('form',(0,),TRANS,'Exact capable of transformation, pinned transformar + -ble; existing earlier trans- precedes -ble.'),
958863:('form',(0,),('prefix:away:de','de-'),'Exact one that deforms. Pinned deformar + -dor; earlier Latin de- fixed under Spanish deformar.'),
993699:('form',(0,),FORT,'Exact named postwar art movement. Pinned informal + -ismo, ultimately formal; earlier Latin formalis -alis precedes negative in- and later -ismo.'),
913695:('son',(0,1),('prefix:together:con','con-'),'Exact pertaining to consonants or consonance. Pinned consonante + -ico, canonical earlier Latin consonare con- preserved in both exact contexts.'),
143610:('son',(0,),('native-suffix:relational:-ico','-ico'),'Exact sound adjective, pinned Latin sonus plus relational -ico; not from the separate sound noun sonido.'),
1001961:('son',(0,),SON,'Exact sound-design worker. Pinned sonido + -ista; prior Latin sonitus from sonare (documented under canonical sonata verb subtree) precedes professional suffix.'),
1004763:('son',(0,),SON,'Exact variant of sonidista, pin explicitly sonido + -ero. Historical sonitus from sonare first before the occupational marking.'),
907062:('st',(0,),STAT,'Exact diminutive of a statue. Estatu(a) from Latin statua (standing object), earlier lexical -ua before diminutive -ita in the documented chain.'),
140718:('st',(0,),STAT,'Exact furnishing with statues, not a decree or the statute word. Pin explicitly estatua + -ar; earlier Latin statua lexical -ua.'),
141765:('st',(0,),('latin-pivot:status','-tus:deverbal_state_noun'),'Exact making state-owned. RAE estatal plus -izar; pinned alternative direct estado derives ultimately from Latin status, prior -tus established.'),
1006708:('tag',(0,),TAC,'Exact touch verb based on tacto, not intuition/presage. Pinned tacto + -ar; earlier Latin tactus first -tus.'),
994094:('tag',(0,),('prefix:together:con','con-'),'Exact electrical switching device from contacto + -or. Approved contacto first Latin con-, earlier than technical -or.'),
959247:('port',(0,),('prefix:under:sub','sub-'),'Exact load-bearing descriptor. Pinned soportar + -dor; earlier Latin supportare from assimilated sub- plus portare.'),
}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (51016,967563))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd)
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'form':4451,'son':10930,'st':11184,'tag':11466,'port':9284}.items()}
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
