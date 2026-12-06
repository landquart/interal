"""Model assignments for separately admitted exact French 6.4.2 units, preserving identity and frequencies."""
from recover import *
q=Path(sys.argv[1]); pn=Path(sys.argv[2])
PIN='224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7'
T='https://www.cnrtl.fr/etymologie/'
spec={
'excroissance':(None,'cresc:fr:prefix:out:ex',('ex-','excrescence, outgrowth'),('https://www.dictionnaire-academie.fr/article/A9E3284',),'Exact pathological or ordinary outgrowth. Académie documents Late Latin excrescentia from excrescere, adapted to French croissance. The pinned exo- + croissance is a reanalysis; the earlier documentary Latin branch has ex- on crescere before nominalization.'),
}
db=DB(q/'index.sqlite')
owner=DB(R/'Interal_6.4_owner_batch_applied/effective-index.sqlite')
pending={x['id']:x for x in map(json.loads,gzip.open(q/'remaining.jsonl.gz','rt')) if x['language']=='fr' and x['id'].startswith('s642:')}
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
 assert not owner.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language='fr' and e.word=? and d.status='excluded'",(x['family'],w)).fetchone()
 assert len(x['source_loci'])==1
 lang,ed,l,h,slot=x['source_loci'][0]
 a,ph,pt=read[l]; s=a['senses'][slot]
 assert h in (ph,pt) and lang=='fr'==a['lang_code'] and ed==PIN and a['word']==w and a['pos']==x['pos'] and s['glosses']==[gloss] and not (s.get('form_of') or s.get('alt_of'))
 f=db.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(x['lexeme_id'],)).fetchone()
 assert f[:2]==('fr',w)
 evidence=[d if d.startswith('https') else T+d for d in docs]
 proof={'publisher':evidence[0],'source_documents':evidence,'reason':reason,'pinned_intake_loci':x['source_loci'],'sense_slots':{slot:s['glosses']},
  'source_pos':a['pos'],'source_edition_sha256':ed,'raw_sha256':ph,'trimmed_raw_sha256':pt,'stated_etymology':a.get('etymology_text'),'source_sense_id':s.get('id')}
 assert a.get('etymology_text')
 if parent:
  parent=parent if ':' in parent else I(parent)
  y=db.execute('select m.payload,m.family,m.language,b.model_id from membership m join binding b on b.membership_id=m.id where m.id=?',(parent,)).fetchone()
  z=json.loads(y[0]); assert y[1:3]==(x['family'],'fr') and z['documented_first_component']==component,(parent,z['documented_first_component'])
  mid=y[3]; proof.update(witness_scope=parent, witness_payload_sha256=H(C(z).encode()))
 else:
  mid=P+model
  assert ':'.join(model.split(':')[:1])==x['family'].split(':')[-1]
 y=db.execute('select family,language from model where id=?',(mid,)).fetchone()
 assert y in (None,(x['family'],'fr'))
 out.append(dict(p,scope=k,lexeme=x['lexeme_id'],sense=x['sense_id'],documented_model=mid,documented_first_component=component,
  first_component_proven=True,authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
  frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(x).encode()),proof=proof))
assert len({r['scope'] for r in out})==len(spec)
blob=gzip.compress(''.join(C(x)+'\n' for x in sorted(out,key=lambda a:a['scope'])).encode(),mtime=0)
Path(sys.argv[3]).write_bytes(blob)
print(len(out),H(blob))
