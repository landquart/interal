from restore37 import *
D=Path('interal643-work')
r=D/'replay-35'
p={x['id']:x for x in map(json.loads,gzip.open(r/'remaining.jsonl.gz','rt'))}
c,b=map(DB,[r/'index.sqlite',D/'Interal_6.4_owner_batch_applied/effective-index.sqlite'])
def arc(id):return json.loads(b.execute('select payload from archival_diagnostic where id=?',(id,)).fetchone()[0])
def route(i,fn):return next(x for x in map(json.loads,gzip.open(D/'graph-replay'/f'{fn}.jsonl.gz','rt')) if x['id']==i)
def exact(z,d):
 a=z['article']; s=z['slot']; assert a['word']==d['word'] and a['language']==d['language'] and a['text'] and not a['slots'][s]['form_of']
 if d['id'].startswith('et11:'):assert d['gloss'] in a['slots'][s]['glosses']
 else:assert any(u[4]==s and u[3]==a['raw_sha256'] for u in d['source_loci'])
 return z
def row(i,d,key,component,pr):
 x=p[i]; assert not x['protected']
 assert (x['family'],x['word'],x['lexeme'],x['language'])==(d['family_id'] if i.startswith('et11:') else d['family'],d['word'],d['lexeme_id'],d['language'])
 for q in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
  assert not c.execute(q,(i,)).fetchone()
 assert not b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language=? and e.word=? and d.status='excluded'",(x['family'],x['language'],x['word'])).fetchone()
 f=c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(d['lexeme_id'],)).fetchone()
 assert f[:2]==(x['language'],x['word'])
 return dict(x,scope=i,lexeme=d['lexeme_id'],sense=d['sense_id'],documented_model=P+key,documented_first_component=component,
  authority='reviewed_exact_recipient_reuse_v1',first_component_proven=True,development_only=True,frequency_transferred=False,membership_changed=False,
  frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=pr)
out=[]
e=route(I(930),'unresolved-edges')['edges'][0]
assert e['parent']==I(922)
for n in (922,930):
 d=arc(I(n)); assert d['source_status']=='confirmed' and d['effective_state']=='derivative_working_only'
 pr={'reason':'Académie explicitly identifies French amortir from popular Latin admortire with prefix ad- on mors, mortis. TLFi identifies the cushioning noun from the matching amortir sense; later -ment leaves first ad- unchanged.',
 'publisher':'https://www.dictionnaire-academie.fr/article/A9A1536',
 'derivative_publisher':'https://www.cnrtl.fr/etymologie/amortissement',
 'exact_authorized_scope_locus':d['locator'],'parent_source':exact(e['parent_source'][0],arc(I(922))),'recipient_source':exact(e['source'][0],arc(I(930))) if n==930 else None}
 out.append(row(I(n),d,'mor:fr:prefix:direction:ad','ad-',pr))
for id,key,component,reason in (
 (I(9680),'pur:es:native-suffix:denominal_qualifier:-ista','-ista','Pinned article explicitly links puro + -ista, exact purist noun, corroborated by DLE personal usage.'),
 ('s642:membership:bc0a9ce39b9be0e6e0b6994561e65f27fd5f0f6f59ecfbf12b13e63de3cfdff9','dent:es:native-suffix:profession:-ero','-ero','Exact regional occupational noun dentista and explicit diente + -ero, no transfer from diminutive or other dental nouns.'),
):
 t=route(id,'direct-base-leads'); w=t['base']['base_payload']; assert w==arc(w['id']) and w['source_status']=='confirmed' and w['effective_state']=='base_classification_only'
 d=arc(id) if id.startswith('et11:') else json.loads(c.execute('select payload from intake_identity where id=?',(id,)).fetchone()[0]); assert d.get('production') is not True
 if id.startswith('et11:'):assert d['source_status']=='confirmed' and d['effective_state']=='derivative_working_only'
 e=t['edges'][0]; z=exact(e['source'][0],d); assert e['suffix']==component
 pr={'reason':reason,'exact_authorized_scope_locus':d.get('locator',d.get('source_loci')),'source':z,'base_scope':w['id'],'base_payload_sha256':H(C(w).encode())}
 out.append(row(id,d,key,component,pr))
assert len({x['scope'] for x in out})==len(out)==4
blob=gzip.compress(''.join(C(x)+'\n' for x in sorted(out,key=lambda y:y['scope'])).encode(),mtime=0)
Path(sys.argv[1]).write_bytes(blob)
print(len(out),H(blob))
