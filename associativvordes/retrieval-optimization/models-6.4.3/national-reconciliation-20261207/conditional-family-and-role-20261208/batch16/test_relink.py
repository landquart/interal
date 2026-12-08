import unittest
from relink import slot_info
from queue_after import J,key,apply
class RelinkGuards(unittest.TestCase):
 def test_distinct_legacy_shapes(self):
  exact=['ed',3,1,'article','s']
  a=dict(zip(('source_archive_sha256','source_line','source_slot','source_line_sha256','source_sense'),exact))|dict(exact_gloss=['x'])
  b={'physical_source_reading':{'source_edition':'ed','physical_line':3,'raw_sha256':'article','slot':{'slot':1,'id':'s','glosses':['x']}}}
  self.assertEqual(slot_info(a,'ejectment\tnoun'),(exact,['x']))
  self.assertEqual(slot_info(b,'outcollaborate\tverb'),(exact,['x']))
 def test_never_remove_a_sibling_slot(self):
  orig=dict(language='en',reference='ejectment\tnoun',source=['ed',3,1,'article','s'],source_kind='primary',census_key='c',family='f',
         slot={'status':'undecided','holds':[]},prior_roles=[{'key':'proof'}])
  alternate=orig|dict(source=['ed',3,0,'article','other'])
  p=orig|dict(status='documented_formation_admission_separate',kind='exact_already_reviewed_role_relinked_not_new_research',legacy_proof={'key':'proof'},sibling_readings_unchanged=True,membership_admitted=False,frequency_changed=False)
  self.assertEqual(apply([J(alternate),J(orig)],{key(orig):p})[0],[J(alternate)])
  with self.assertRaises(ValueError):apply([J(alternate),J(orig)],{key(orig):p|dict(legacy_proof={'key':'not the same scope'})})
