"""Diagnostic-only proof for the authorized inherited weaving verb."""
from recover import *
pin='224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7'
q,pinfile,dest=map(Path,sys.argv[1:]); b=Batch(q)
j,h,t=source(pinfile,{88960},pin)[88960]
assert (j['word'],j['lang_code'],j['pos'])==('tisser','fr','verb')
out=[]
for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt')):
 if (x['family'],x['word'],x['language'])!=('et11:family:tex','tisser','fr'):continue
 i=x['scope']; assert x['membership_admitted_to_experiment'] and not x['protected'] and i in b.p
 d=json.loads(b.c.execute('select payload from intake_identity where id=?',(i,)).fetchone()[0]); assert d['production'] is False
 assert not b.b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language='fr' and e.word=? and d.status='excluded'",(x['family'],x['word'])).fetchone()
 z,=x['exact_article_loci']; assert z in d['source_loci'] and z[1]==pin and z[2]==88960 and z[3] in (h,t)
 s=j['senses'][z[4]]; assert s['glosses']==['to weave, plait, wreathe'] and not s.get('form_of') and not s.get('alt_of')
 out.append(dict(scope=i,lexeme=d['lexeme_id'],sense=d['sense_id'],exact_locus=z,family=d['family'],raw_sha256=h,trimmed_sha256=t,
  publisher='https://www.cnrtl.fr/etymologie/tisser',native_gloss=s['glosses'],stated_etymology=j['etymology_text'],
  historical_analysis='TLFi: tistre from Latin texere, analogical tissir then tisser. This is a conjugation-class reshaping, not an independently evidenced lexical formative in the exact weaving sense.',
  diagnostic_role='inherited_base_no_lexical_first_formative',preserves_membership=True,model_assignment=None,model_competitor_effect='none if methodological base-role gate confirmed; not acted here'))
assert len(out)==1
raw=gzip.compress((C(out[0])+'\n').encode(),mtime=0);dest.write_bytes(raw);print(len(out),H(raw))
