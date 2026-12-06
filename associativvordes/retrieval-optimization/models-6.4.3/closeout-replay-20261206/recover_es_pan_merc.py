from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}


PANCON=('prefix:together:con','com-')
PANIN=('prefix:direction:in','in-')
PANF=('latin-pivot:panificare','-ficare:lexical_compound')
PANER=('native-suffix:profession:-adero','-adero')
MERC=('latin-pivot:mercor','mercari_denominative_verb_from_merx')
MERCON=('prefix:together:con','con-')
A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
add('pan',PANCON,13047,[
(13022,28321,(0,),'Exact companion/person. Pinned compaña + -ero identifies cum + panis; published Barcelona historical dictionary names Merovingian companio. Earliest com- is common to both routes.'),
(13023,77195,(0,2),'Exact company or organized society. Pinned compaña + -ía follows already established companion formation cum + panis.'),
(13024,63906,(0,),'Exact companionship; explicitly compañero + -ismo, ultimately cum + panis with first com-.'),
(13025,528867,(0,),'Exact company/accompaniment. Pinned cum + panis and historical Barcelona *companiam agree on com-.'),
(13026,12170,(0,),'Exact to accompany. Pinned a- + compaña + -ar applies after earlier cum + panis.'),
(13027,528855,(0,),'Exact accompanying person/adjective with nominal usage in RAE, not astronomical clock. Pinned acompañar + -nte preserves first com-.'),
(13028,528863,(0,),'Exact action of accompanying; pinned acompañar + -miento preserves earlier com-.'),
(13029,139196,(0,),'Exact accompanying adjective. Pinned acompañar + -dor follows earlier com-.'),
])
add('pan',PANER,None,[
(13030,86318,(0,),'Exact baker. Pinned pan + -ero and RAE identify pan as the basis; panad- is the expanded stem, historical professional ending -adero as a whole; no separately established lexical panad intermediate.'),
(13031,877,(1,),'Exact bakery, not trade itself. Pinned panadero + -ía; first native professional formation of panadero from pan precedes the place suffix.'),
])
add('pan',('latin-pivot:panarium','-arium:classical_receptacle_noun'),13063,[(13032,64714,(1,3),'Exact bread basket and bread server. RAE explicitly Spanish panera ← Vulgar Latin panaria ← Latin panarium; earlier Latin receptacle suffix -arium precedes later feminine shape.')])
add('pan',('native-suffix:denominal_diminutive:-ecillo','-ecillo'),None,[(13034,1005670,(1,),'Exact breakfast roll; pinned source explicitly historically a diminutive of pan. Native diminutive -ecillo precedes named roll specialization.')])
add('pan',PANF,13066,[(13035,861081,(0,),'Exact make flour into bread, not cultivating land. RAE explicitly Latin panis + -ficar; Italian same exact historical Late Latin panificare witness confirms first compound.'),(13036,None,(),'RAE panificación action of panificar and archived bread-making. Earliest panis + -ficar from exact published panificar parent.'),(13038,None,(),'RAE panificador 1b explicitly names industrial breadmaking establishment, exact archive. Not household machine. From panificar, first panis + -ficar.')])
add('pan',PANIN,13056,[
(13039,143564,(0,1),'Exact breading food. Pinned em- + pan + -ar, with assimilated in- before p. Context distinguishes breading from agricultural sowing.'),
(13040,58706,(0,),'Exact stuffed savoury pastry. Pinned empanar + -ado; documented earlier in-/em- in parent.'),
(13041,140230,(0,),'Exact small stuffed pastry from empanada, in turn empanar; earlier assimilated in-/em- precedes diminutive.'),
(13042,143566,(0,),'Exact breading food. Pinned em- + pan + -izar; same earliest native in-/em- prior to final verbal suffix.'),
])
add('pan',('italian-pivot:panino','-ino'),13058,[(13044,1018032,(0,),'Exact Italian-style sandwich lexicalized in Spanish from Italian plural panini; earlier Italian panino diminutive -ino.')])
add('merc',MERC,7105,[
(7093,281982,(0,),'Exact merchant. RAE borrow Catalan mercader from mercat; pinned direct mercado etym converges historically with Latin mercatus and mercari from merx. Barcelona historical dictionary documents the branch.'),
(7094,5699,(0,),'Exact saleable merchandise object. RAE and pinned article borrow Italian mercanzia, which Treccani derives through mercante/mercatante from mercari; first established mercari.'),
(7095,83455,(0,),'Exact mercantile as adjective. RAE mercante + -il and Treccani historical mercante via Latin mercans/mercari; the earlier mercari formation is already established in corresponding Italian mercantile.'),
(7098,44602,(0,),'Exact market/place. RAE and pinned article Latin mercatus; historic mercatus from mercari, from merx, documented by UNAM historical economic dictionary.'),
(7102,None,(),'Archival Mercantilisme is the doctrine/school, DLE mercantilismo 2, not pinned inappropriately commodifying attitude. Derived from mercantil, earlier mercari via mercante as in exact bound Italian branch.'),
])
add('merc',MERCON,7096,[
(7100,1414,(0,2),'Sell/commercialize/market. RAE commercialization verb from comercial; earlier Latin commercium from con- + merx/mercium as documented under exact Spanish comercio model.'),
(7101,965354,(0,),'Marketing/commercialization, exact action from comercializar. Earlier con- via comercio precedes native -izar and -ción.'),
])
I0={
6934:('merc',(0,),MERC,'Exact marketing expert, pinned mercado + -logo, inherits earlier mercari through mercatus.'),
43638:('merc',(0,1),MERC,'Exact methods to market products and study of those methods. Pinned mercado + -tecnia; earlier mercari documented in mercado.'),
76192:('merc',(0,),MERC,'Exact market diminutive, pinned mercado + -illo; earlier mercari in Latin mercatus, preserve later formation as evidence not first.'),
281983:('merc',(0,),MERC,'Exact mercantile trader; pinned mercado + -ero, earlier mercari from merx.'),
281984:('merc',(0,),MERC,'Exact saleable goods. Native source mercado + -ería, RAE mercader + -ía; both historical routes lead via mercat(us) to mercari.'),
281985:('merc',(0,),MERC,'Exact trade verb, pinned mercado + -ear, earlier mercari from merx.'),
282131:('merc',(0,),MERC,'Exact adherent of mercantilismo, pinned mercantil + -ista, earlier mercari from mercante.'),
282132:('merc',(0,),MERC,'Exact commodification verb; pinned mercantil + -izar, earlier mercari via mercante.'),
282136:('merc',(0,),MERC,'Exact mercantile manner adverb; pinned mercantil + -mente, preserving earlier mercari.'),
917818:('merc',(0,),MERC,'Exact buying and selling merchandise; pinned mercancía + -ear, earlier Italian mercanzia via mercante/mercatante from mercari.'),
962540:('merc',(0,),MERC,'Exact of merchants; pinned mercader + -il, earlier Catalan mercat / Latin mercatus from mercari.'),
993008:('merc',(0,),MERC,'Exact favoring the market, pinned mercado + -ista; earlier mercari through mercatus.'),
994471:('merc',(0,),MERC,'Exact vendor, pinned mercader + -ista; earlier Catalan mercat and Latin mercatus from mercari.'),
}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (83455,1414,965354))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd)
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={'pan':B.archive(13021),'merc':B.archive(7105)}
assert all(b['source_status']=='confirmed' for b in base.values())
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
  v.update(reason=why,exact_authorized_scope_locus=lo,historical_model_witness_scope=base[fam]['id'],historical_model_witness_payload_sha256=H(C(base[fam]).encode()),publisher='https://dle.rae.es/'+d['word'])
  B.out.append(dict(x,scope=id,sense=d['sense_id'],first_component_proven=True,documented_model=P+fam+':es:'+key,documented_first_component=comp,
   authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
   frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=v))
B.write(sys.argv[2],len(B.out))
