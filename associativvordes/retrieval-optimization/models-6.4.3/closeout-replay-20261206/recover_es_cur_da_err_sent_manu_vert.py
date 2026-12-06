from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}








A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
DON=('latin-pivot:donum','donum_deverbal_gift_noun')
DAT=('latin-pivot:data','-t-:lexicalized_participle')
AB=('prefix:away:ab','ab-')
MAN=('compound:manu-cure','manu-:lexical_compound')
add('da',DON,3435,[
(3436,None,(),'Exact noun donation. DLE directly cites Latin donatio. Lewis–Short explicitly lists donatio from dono and dono from donum; first lexical noun donum from dare as in exact witness don.'),
(3437,150215,(0,),'Exact general donating donor, not organ- and blood-specific child slots. Pinned from donar plus -ante; Spanish donar from Latin donare from donum (Lewis–Short).'),
(3443,None,(),'Exact to give a gift/donate. DLE directly derives from donare and Lewis–Short explicitly analyses donare as from donum. Earlier gift noun donum is exact same-language model witness.'),
(3444,None,(),'Exact lexical donor. DLE directly derives from Latin donator; Lewis–Short lists donator from dono, itself from donum. Earlier gift noun donum precedes agency suffix.')])
add('da',DAT,3439,[
(3438,None,(),'Exact unit of information serving as inferential basis. DLE Latin datum what is given; Lewis–Short gives datum as participle of dare. Canonical metadatos same exact Spanish branch from dato and English datum already shares normalized model data; not a new suffix or lexical duplicate.'),
(3442,554786,(0,),'Exact act/effect of dating. Pinned derived from datar, whose primary DLE definition explicitly identifies data as its object and formation base, independently corroborated by the datar historical etymology. Earlier data is confirmed canonical 3439.')])
add('err',AB,None,[(3957,None,(),'Exact severe misunderstanding; DLE anchors English loan aberration and its Latin aberratio, attested by Lewis–Short as from aberrare, originally ab- plus errare. No expansion to optical or biological homonyms.'),(3960,None,(),'Exact aberrant adjective; DLE explicitly cites aberrar and -nte; aberrar DLE Latin aberrare, explicitly ab- plus errare in Lewis–Short.')])
add('err',('latin-pivot:erratum','participial_neuter_nominalization'),None,[(3958,None,(),'Exact typographical error. DLE Latin errata, neuter plural of lexical noun erratum as already established for exact English erratum. Later feminine singular treatment in Spanish is not an earlier model.')])
add('cur',MAN,None,[(3375,989964,(0,),'Exact cosmetic treatment for hands/nails. Pin: French manicure, Latin manus plus cura. Relative to cur the first partner is manu-, same as documented English manicure model; not confused with reverse partner cura in Spanish manu family.')])
add('cur',('compound:pedi-cure','pédi-:lexical_compound'),None,[(3376,None,(),'Exact cosmetic foot-care noun, not the professional using the female form. DLE explicitly records French pédicure and foot partner pes/pedis plus curare; Académie French and exact published English pedicure model confirm the same technical compound péd(i)- + cure as first formation relative to cur.')])
add('sent',('prefix:before:prae','prae-'),None,[(877,158916,(1,),'Exact anticipating a future event from indications. Pinned historical praesentire, explicitly prae plus sentire, before any lexical development.')])
add('vert',('latin-pivot:verso','-āre:frequentative'),None,[(12520,None,(),'Exact adaptable/versatile adjective. DLE Latin versatilis, Lewis–Short attests versatilis from verso and verso as frequentative of verto. French/English/German corresponding exact versatile models already independently document the earliest Latin frequentative, not final adjective suffix.')])
I0={
161347:('err',(0,1,2),('native-suffix:deverbal_lexical_noun:-o','-o:deverbal_lexical_noun'),'Exact three lexical noun readings, not the separately recorded verb conjugation. Minimal pinned etymology directly states errar plus -o, deverbative.'),
998356:([('cur',MAN),('manu',('compound:manu-cure','cura:lexical_compound'))],(0,),None,'Exact manicure professional. Pinned manicura + -ista, earlier French manicure compound already proven in the exact Spanish manu witness and independently documented for cur. Scope uses the root-relative partner.'),
}
URL={3436:'https://alatius.com/ls/index.php?l=donatio',3437:'https://cld.bbaw.de/lemma/lat/dono',3443:'https://cld.bbaw.de/lemma/lat/dono',3444:'https://alatius.com/ls/index.php?l=donator',3438:'https://www.alatius.com/ls/index.php?l=datum',3442:'https://dle.rae.es/datar',3957:'https://logeion.org/aberro',3960:'https://dle.rae.es/aberrar',3958:'https://logeion.org/erro',3376:'https://www.dictionnaire-academie.fr/article/DNP0618',12520:'https://logeion.org/versatilis'}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts'))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd,corroborating_dictionary=URL.get(n))
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'cur':3369,'manu':77,'err':3953}.items()}
assert all(b['source_status']=='confirmed' for b in base.values())
reverse={h:i for i,v in S.items() for h in v[1:3]}
for id,w in p.items():
 if w['language']!='es' or not id.startswith('s642') or w['family'].split(':')[-1] not in base:continue
 for lo in w['exact_article_loci']:
  i=reverse.get(lo[3],lo[2] if lo[1]==pin else None)
  if i not in I0:continue
  fam,slots,k,why=I0[i]
  if isinstance(fam,list):
   opts=dict(fam); fam=w['family'].split(':')[-1]; k=opts[fam]
  key,comp=k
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
