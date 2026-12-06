"""Model assignments for separately admitted exact Italian 6.4.2 units, preserving identity and frequencies."""
from recover import *
q=Path(sys.argv[1]); pn=Path(sys.argv[2])
PIN='edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63'
T='https://www.treccani.it/vocabolario/'
spec={
'occhiataccia': ('171',None,('-ata','dirty look'),('occhiata1',),'Treccani matches dirty look by explicit pejorative occhiataccia under occhiata¹. The existing Italian occhiata itself came from occhio with earlier -ata; -accia comes later.'),
'nazionalmente': ('7988',None,('-tio','nationally'),('nazionale','nazione'),'Treccani names the exact adverb under nazionale, itself from nazione. Natio relative to nasci supplies earlier -tio.'),
'contrattamente': ('12206',None,('con-','with contraction'),('contratto1','contrarre'),'The source pin and -mente specifically attach to the reduced/tensed participial adjective contratto¹, not the noun for a contract. Underlying contrarre already continues Latin con- + trahere. The witness is used for common lexical branch only, not as the same POS or sense.'),
'progressista': ('4997',None,('pro-','progressive'),('progressista','progressismo','progresso','progredire'),'Confirmed for this distinct fixed adjective under the exact 6.4.2 head. Treccani’s vocabolario uses progresso directly; its synonymous/antonymous dictionary suggests progressismo, but its own progressismo has the same parent progresso. Both imply earlier Latin progredi with pro-. No archive identity or row transfer.'),
'incommensurabilmente': ('stage64:confirmed-membership:732189e98c490e4f0743f76aaca0ea4ec6dd0a5db77f9ecb1f91120ff2e9b881',None,('-ura:deverbal_action_noun','incalculably, incommensurably'),('incommensurabile','commensurare'),'Recipient lists the exact adverb on the approved adjective. Latin mensura already has -ura before the later compounding and negative prefix.'),
'pregiudizievolmente': ('5705',None,('-ium:denominal_act_or_office_noun','prejudicially, detrimentally, injuriously'),('pregiudizievole','pregiudizio'),'The pinned adverb and modern native corroboration derive from pregiudizievole, already checked from pregiudizio. The exact -ium noun model precedes prefix and later adjective/adverb suffixes.'),
'ferrocarenziale': (None,'ferr:it:native-compound:carenziale',('carenziale:lexical_compound','iron deficiency, ferriprive'),('https://online.universita.zanichelli.it/pession-2ed/files/2019/02/Anteprima_Pession_Manuale.pdf#page=17','ferro','carenza'),'Exact scoped adjective in a medical textbook confirms technical usage. Frozen Italian-language record in the English source edition explicitly gives ferro + carenziale; the latter is the first distinct lexical component added to ferro.'),
'luogonatività': (None,'loc:it:native-compound:nativita',('natività:lexical_compound','the ratio of native-born people to the total population of a place'),('luogonativita','luogo','nativita'),'Exact statistical ratio. Pinned formal components luogo and natività agree with Treccani’s documented formation from the phrase nativo del luogo. Record natività as the lexical compound contribution relative to luogo, not the root of the other component.'),
'nave-faro': (None,'nav:it:native-compound:faro',('faro:lexical_compound','lightship, lightvessel'),('faro','nave'),'Treccani attests the exact marine lightship object and pinned article directly specifies nave + faro. This root is nave, from navis, not navig-.'),
'illibertà': ('6050',None,('-tas','lack of liberty or freedom'),('illiberta','liberta'),'Exact lack of freedom, with negative in-/il- on libertà. Earlier Latin libertas supplies -tas before Italian negation.'),
'Stato-nazione': ('7987',None,('-tio','nation-state'),('https://www.treccani.it/enciclopedia/nazione_%28Lessico-del-XXI-Secolo%29/','https://www.treccani.it/enciclopedia/miti-e-simboli-della-rivoluzione-nazionale_%28L%27Unificazione%29/','nazione'),'Exact nation-state political compound, historically quoted from Valussi (1875), not any bare state or nation. Relative to nasc, earlier natio already gives -tio on nasci. Italian compound with Stato follows.'),}
db=DB(q/'index.sqlite')
owner=DB(R/'Interal_6.4_owner_batch_applied/effective-index.sqlite')
pending={x['id']:x for x in map(json.loads,gzip.open(q/'remaining.jsonl.gz','rt')) if x['language']=='it' and x['id'].startswith('s642:')}
intake={k:json.loads(db.execute('select payload from intake_identity where id=?',(k,)).fetchone()[0]) for k in pending}
rows={w: (k,x) for k,x in intake.items() if (w:=x['word']) in spec}
assert set(rows)==set(spec)
read=source(pn,{x['source_loci'][0][2] for k,x in rows.values()},PIN)
out=[]
for w,(parent,model,(component,gloss),docs,reason) in spec.items():
 k,x=rows[w]; p=pending[k]
 assert x['id']==k and not x['production'] and not x.get('archive_scope_lineage') and not p['protected'] and p['authority']=='fixed_642_intake'
 assert (x['lexeme_id'],x['word'],x['family'],x['language'])==tuple(p[a] for a in ('lexeme','word','family','language'))
 for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
  assert not db.execute(sql,(k,)).fetchone(),k
 assert not owner.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language='it' and e.word=? and d.status='excluded'",(x['family'],w)).fetchone()
 assert len(x['source_loci'])==1
 lang,ed,l,h,slot=x['source_loci'][0]
 a,ph,pt=read[l]; s=a['senses'][slot]
 assert h in (ph,pt) and lang=='it'==a['lang_code'] and ed==PIN and a['word']==w and a['pos']==x['pos'] and s['glosses']==[gloss] and not (s.get('form_of') or s.get('alt_of'))
 f=db.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(x['lexeme_id'],)).fetchone()
 assert f[:2]==('it',w)
 evidence=[d if d.startswith('https') else T+d+'/' for d in docs]
 proof={'publisher':evidence[0],'source_documents':evidence,'reason':reason,'pinned_intake_loci':x['source_loci'],'sense_slots':{slot:s['glosses']},
  'source_pos':a['pos'],'source_edition_sha256':ed,'raw_sha256':ph,'trimmed_raw_sha256':pt,'stated_etymology':a.get('etymology_text'),'source_sense_id':s.get('id')}
 assert a.get('etymology_text')
 if parent:
  parent=parent if ':' in parent else I(parent)
  y=db.execute('select m.payload,m.family,m.language,b.model_id from membership m join binding b on b.membership_id=m.id where m.id=?',(parent,)).fetchone()
  z=json.loads(y[0]); assert y[1:3]==(x['family'],'it') and z['documented_first_component']==component,(parent,z['documented_first_component'])
  mid=y[3]; proof.update(witness_scope=parent, witness_payload_sha256=H(C(z).encode()))
 else:
  mid=P+model
  assert ':'.join(model.split(':')[:1])==x['family'].split(':')[-1]
 y=db.execute('select family,language from model where id=?',(mid,)).fetchone()
 assert y in (None,(x['family'],'it'))
 out.append(dict(p,scope=k,lexeme=x['lexeme_id'],sense=x['sense_id'],documented_model=mid,documented_first_component=component,
  first_component_proven=True,authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
  frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(x).encode()),proof=proof))
assert len({r['scope'] for r in out})==len(spec)
blob=gzip.compress(''.join(C(x)+'\n' for x in sorted(out,key=lambda a:a['scope'])).encode(),mtime=0)
Path(sys.argv[3]).write_bytes(blob)
print(len(out),H(blob))
