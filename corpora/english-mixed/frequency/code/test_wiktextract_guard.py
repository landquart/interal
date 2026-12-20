"""Private isolated guard test. No production artifacts are modified."""
import importlib.util
import sqlite3
import tempfile
import sys
from pathlib import Path
old_path,new_path=map(Path,sys.argv[1:3])
sys.path.insert(0,str(new_path.parent))
def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path)
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=module(old_path,'frozen')
new=module(new_path,'current')
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'before.sqlite';q=Path(d)/'after.sqlite'
 with sqlite3.connect(p) as db:
  db.execute('create table headwords(lemma,upos,source,layer,evidence_class)')
  db.execute('create table inflections(surface,lemma,upos,source,layer,evidence_class)')
  db.execute("insert into headwords values('florin','NOUN','oewn2025','lexical','dictionary_headword')")
  db.executemany("insert into inflections values(?,?,?,?,?,?)",[('florins','florin','NOUN','unimorph','lexical','paradigm_confirmed_headword'),('quaffs','quaff','NOUN','unimorph','lexical','attested_and_paradigm')])
 q.write_bytes(p.read_bytes())
 with sqlite3.connect(q) as db:
  db.executemany("insert into headwords values(?,?,?,?,?)",[(l,'NOUN','wiktextract-en-fixture','lexical','dictionary_headword') for l in ['florins','quaff']])
 extra1=Path(d)/'a.tsv';extra2=Path(d)/'b.tsv';extra3=Path(d)/'new.tsv'
 lines=['quaff\tNOUN\thttps://en.wiktionary.org/wiki/quaff#English\t41\n','test\tNOUN\thttps://en.wiktionary.org/wiki/test#English\t42\n']
 extra1.write_text(''.join(lines));extra2.write_text(''.join(reversed(lines)));extra3.write_text(''.join(lines)+'florins\tNOUN\thttps://en.wiktionary.org/wiki/florins#English\t43\n')
 token=('florins','florins','NOUN','NNS','Number=Plur',True,0,7)
 rules={'plural_dictionary_witness'}
 b=old.Evidence(p,extra1)
 aug=new.Evidence(q,extra1)
 for e in [old.Evidence(p),old.Evidence(p,extra2),old.Evidence(p,extra3),new.Evidence(q),new.Evidence(q,extra2),new.Evidence(q,extra3),aug]:
  assert b.forms==e.forms and b.attested==e.attested
  assert ('quaffs','NOUN') not in e.forms
 print('PASS: identical forms and attested maps, dormant quaffs form stays disabled with no/old/reordered/new supplemental TSV')
 for e in [old.Evidence(p,extra2),old.Evidence(p,extra3),new.Evidence(q,extra2),new.Evidence(q,extra3)]:
  print('TSV variant old witness/new witness',old.noun_nns_witness(token,e),new.noun_nns_witness(token,e))
 before,p0=old.patches([token],'fixture',1,b,rules)
 after,p1=new.patches([token],'fixture',1,aug,rules)
 print('lemma, UPOS, patch count',before[0][1:3],after[0][1:3],len(p0),len(p1))
 assert before==after and p0==p1,'Supplemental exact head silences previously valid morphology patch'
 print('PASS: same optional primary witness and denominator')
