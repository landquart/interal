import sqlite3,unittest
from pathlib import Path
from registry import sampled,route,hybrid,annotate
class Rules(unittest.TestCase):
 def setUp(self):
  self.c=c=sqlite3.connect(':memory:');c.executescript(Path(__file__).with_name('schema.sql').read_text())
  c.execute("insert into target values ('f','unit','concept')");c.execute("insert into evidence values ('e','fixture:only','synthetic test only')");c.execute("insert into element_review values ('f','root','e')")
  c.execute("insert into binding values ('b','f','en','form','s','lx','m','g')")
  for p in ['N','V']:c.execute("insert into pos_target values ('f',?,'concept','e')",(p,))
 def app(self,l,p,b):self.c.execute("insert into applicability values ('f',?,?,?,'e')",(l,p,b))
 def reading(self,l,p,lo,hi):
  c=self.c;i=l+p;c.execute("insert into reading values (?,'f',?,?,?,'sense','concept')",(i,l,p,'form'))
  for k in ['morphology','national_correspondence','equivalent_forward','equivalent_reverse','current_sense']:c.execute("insert into check_fact values (?,?,1,'e')",(i,k))
  if lo is not None:c.execute("insert into sense_frequency values (?,'corpus, period, POS','sense_annotated',?,?,'e')",(i,lo,hi))
  return i
 def test_two_pos(self):
  c=self.c;self.app('en','N',1);self.app('en','V',1);self.reading('en','N',3,3);self.assertEqual(route(c,'f','en')['status'],'unresolved');self.assertEqual(len(route(c,'f','en')['registry']),1)
  self.reading('en','V',.5,.5);self.assertEqual(route(c,'f','en')['status'],'primary_complete');self.assertEqual(route(c,'f','en')['eligible_for_search'],[])
  c.execute("insert into absence values ('f','en','V','e')");self.assertEqual(route(c,'f','en')['status'],'conflict')
 def test_nonapplicable_pos_and_hybrid(self):
  c=self.c
  for l in ['en','es','de','fr']:self.app(l,'N',1);self.app(l,'V',0);self.reading(l,'N',3,3)
  self.assertEqual(hybrid(c,'f'),'unresolved');self.app('it','V',1);c.execute("insert into absence values ('f','it','V','e')");self.assertEqual(route(c,'f','it')['status'],'search_support')
  c.execute("insert into support values ('f','it',1,'e')");self.assertEqual(hybrid(c,'f'),'structural_gate_met_check_derivative_at_calculation')
  c.execute("update element_review set element='preposition'");self.assertEqual(route(c,'f','en')['status'],'not_applicable');self.assertEqual(len(route(c,'f','en')['eligible_for_search']),1)
 def test_frequency(self):
  c=self.c;i=self.reading('en','N',None,None);q=lambda:c.execute('select decision from primary_result').fetchone()[0]
  self.assertEqual(q(),'unresolved');sampled(c,i,'one POS/period/source',20,15,100,'e');self.assertEqual(q(),'unresolved')
  c.execute('delete from sample');c.execute('delete from sense_frequency');sampled(c,i,'same',20,80,100,'e');self.assertEqual(q(),'confirmed')
  c.execute("update sense_frequency set lo=0,hi=2.99,method='pos_upper_bound'");self.assertEqual(q(),'rejected');self.assertNotEqual(route(c,'f','en')['status'],'associative')
 def test_scope(self):
  c=self.c;c.execute("insert into weak_path values ('en','surface:en:red','id','fractured','fracture')")
  self.assertIsNone(annotate(c,'en','surface:en:red','id','fractured','manual_override','manual'));self.assertIsNotNone(annotate(c,'en','surface:en:red','id','fractured','compound_morphology','candidate_index'))
if __name__=='__main__':unittest.main()
