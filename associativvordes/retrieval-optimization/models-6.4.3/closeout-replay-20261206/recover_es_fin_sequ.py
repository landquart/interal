from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}
A={
4248:('fin',108834,(0,),4253,('prefix:limit:de','de-'),'Exact define-reading. Latin definire is prior de- + finire/finis, same branch as original Spanish definitivo.'),
4249:('fin',61230,(0,1),4253,('prefix:limit:de','de-'),'DLE positively identifies Latin definitio; pinned exact action of defining and the formal definition readings. Latin definitio is from definire with prior de-, not a fresh word from the Spanish noun fin.'),
4254:('fin',1892,(0,),4247,('prefix:negative:in','in-'),'Exact lexical grammatical noun, not an actual infinitive inflection. Pinned Latin infinitivus, formed on infinitus, retains earlier negative in-.'),
10563:('sequ',1006879,(0,),10531,('prefix:under:sub','sub-'),'Exact later/following adjective, archived variant of subsiguiente. Latin subsequentis is the participial form of subsequi, sub- plus sequi.'),
10567:('sequ',83945,(0,),10561,('prefix:continuous_following:con','con-'),'Exact immediately following adjective. Source directly names Latin consecutus as participle of consequi; first con- as in canonical same-family consecuencia.'),
}
I0={
23825:('fin',tuple(range(10)),('native-suffix:denominal_adjective:-o','-o'),'Exact head is the adjective, not the separate vehicle-action noun. The pinned source explicitly identifies fin plus adjectival -o, and RAE independently identifies fin "término" as its origin. The spelling ending is the form of the historically lexical denominal adjective here, not a masculine form of a pre-existing adjective. Distinct specialization scopes are preserved.'),
856424:('fin',(0,),('native-suffix:denominal-verb:-ar','-ar:denominal_verb'),'Exact death verb, defined as morir by RAE. RAE and pinned article independently identify fin as the base (not inherited Latin finire); pinned text specifies -ar.'),
999892:('fin',(0,),('native-suffix:denominal_qualification:-able','-able'),'Exact finishable/limited adjective. The pinned source specifies directly fin + -able, not finar or definire.'),
101951:('sequ',(0,1,2),('native-suffix:lexicalized_participle:-ido','-ido'),'Lexicalized continuous, straight and level adjectives; pinned derivation seguir + -ido and DLE historical participle de seguir. This is not a finite or bare grammatical verb slot.'),
101952:('sequ',(0,),('native-suffix:lexicalized_participle:-ido','-ido'),'Exact independent knitting-action noun, not a bare grammatical participle. DLE 1c places the stitch sense under the same article from the seguir participle; source names seguir + -ido.'),
101957:('sequ',(0,1),('native-suffix:deverbal_agent_or_adjective:-dor','-dor'),'Exact active following adjectives. Spanish source states seguir + -dor; DLE confirms the lexical adjective and personal usage.'),
101958:('sequ',(1,),('native-suffix:deverbal_agent_or_adjective:-dor','-dor'),'Exact spotlight that tracks performer. Pinned native derivation seguir + -dor and the specialized local lexical noun. The obsolete variant of seguidero in the other slot is excluded.'),
}
S=source(T/'es.gz',{z[1] for z in A.values()}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i==61230)
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots); wd=B.archive(n)['word']; assert wd==pr['lemma']
 if n in (4254,10563,10567):assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd)
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={'fin':B.archive(4243),'sequ':B.archive(10564)}
assert all(b['effective_state']=='base_classification_only' and b['source_status']=='confirmed' for b in base.values())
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
  v.update(reason=why,exact_authorized_scope_locus=lo,base_scope=base[fam]['id'],base_payload_sha256=H(C(base[fam]).encode()),publisher='https://dle.rae.es/'+d['word'])
  B.out.append(dict(x,scope=id,sense=d['sense_id'],first_component_proven=True,documented_model=P+fam+':es:'+key,documented_first_component=comp,
   authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
   frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=v))
B.write(sys.argv[2],24)
