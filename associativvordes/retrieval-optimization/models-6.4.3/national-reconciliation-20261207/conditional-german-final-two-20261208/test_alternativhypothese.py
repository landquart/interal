import copy,json,unittest
from pathlib import Path
from apply_alternativhypothese import validate_source
class ExactArticle(unittest.TestCase):
 def setUp(self):self.a=json.loads(Path('source-article.json').read_text())
 def test_two_distinct_supported_readings(self):
  validate_source(self.a)
  self.assertNotEqual(self.a['senses'][0]['glosses'],self.a['senses'][1]['glosses'])
 def test_cannot_inherit_without_explicit_constituents(self):
  with self.assertRaises(ValueError):validate_source({**self.a,'etymology_links':[]})
 def test_cannot_apply_older_edition_by_title(self):
  with self.assertRaises(ValueError):validate_source({**self.a,'raw_sha256':'earlier-edition'})
 def test_cannot_apply_one_sense_to_another(self):
  with self.assertRaises(ValueError):validate_source({**self.a,'senses':list(reversed(self.a['senses']))})
