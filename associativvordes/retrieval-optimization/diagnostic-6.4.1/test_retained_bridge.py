import unittest
from collections import defaultdict
from retained_bridge import traverse, reading_matches, edges

class TerminalWitnessTests(unittest.TestCase):
 def test_multiple_readings_and_cycles(self):
  start=('la','root'); target=('it','word'); nextword=('it','derived')
  def edge(s,t,pos,gloss,line):
   return dict(source=s,target=t,pos=pos,sense_slots=[dict(slot=0,glosses=[gloss])],line=line)
  graph={'en':{start:[edge(start,target,'verb','other',1),edge(start,target,'adj','exact',2)],
               target:[edge(target,nextword,'noun','next',3)],
               nextword:[edge(nextword,target,'adj','another',4)]}}
  result=traverse({'q':{start:1}},graph,'historical_same_language')
  witnesses=result[('q',*target)]
  self.assertEqual(len(witnesses),3)
  self.assertEqual(reading_matches(witnesses[0],dict(pos='adj',gloss='exact')),[])
  self.assertEqual(reading_matches(witnesses[1],dict(pos='adj',gloss='exact')),[0])
  self.assertEqual(len(result[('q',*nextword)]),1)
  self.assertEqual(reading_matches(witnesses[1],dict(pos='noun',gloss='exact')),[])
 def test_cross_language_is_optional(self):
  start=('fr','word');target=('it','word')
  edge=dict(source=start,target=target)
  graph={'en':{start:[edge]}}
  self.assertFalse(traverse({'q':{start:1}},graph,'historical_same_language'))
  self.assertIn(('q',*target),traverse({'q':{start:1}},graph,'one_edge_cross_language'))
 def test_source_scope_is_not_membership(self):
  record={'status':'captured','language':'it','word':'word','edition':'en','raw_url':'fixture',
          'articles':[{'line':1,'raw_sha256':'fixture','article':{'lang_code':'it','word':'word','pos':'noun',
          'senses':[{'glosses':['first']},{'glosses':['second']}],
          'etymology_templates':[{'name':'bor','args':{'1':'it','2':'la','3':'root'}},
                                 {'name':'cog','args':{'1':'it','2':'la','3':'other'}}]}}]}
  edge,=list(edges([record]))
  self.assertEqual(reading_matches({'edges':[edge]},dict(pos='noun',gloss='second')),[1])
  self.assertNotIn('membership',edge)
if __name__=='__main__':
 unittest.main()
