"""One independently source-adjudicated candidate; the selector decides the profile BEFORE any native family is inserted."""
import json,gzip,hashlib,zipfile,pathlib
from associative_candidate_selector import LANGS
t='05320899-n';fid='candidate:grc:ous:PWN30:'+t
def get(profile_file):
 p=json.loads(gzip.decompress(pathlib.Path(profile_file).read_bytes()));return p
def build(p):
 countries={l:{'required_pos':['n'],'pos_applicability_ref':'Source target 05320899-n, physical organ of hearing AND equilibrium. Hearing (function), overhearing (act), perceiving and growing an ear of grain are not verbs equivalent to this organ. Interal methodology pp.27–28, object example atom.','operands':{}} for l in LANGS}
 refs={'fr':('oreille','otite','Le Robert: https://dictionnaire.lerobert.com/definition/ot-o ; Académie française otite, Greek ous, ôtos + -ite: https://www.dictionnaire-academie.fr/article/A9O0912'),
       'es':('oído (órgano)','otitis','RAE, oído: https://dle.rae.es/oído ; combining oto- https://dle.rae.es/oto- ; otitis (ear inflammation) https://dle.rae.es/otitis'),
       'de':('Ohr','Otitis','Brockhaus, oto… Greek oũs/ōtós, before vowels ot-, is a word-building element, not a headword for the organ: https://brockhaus.de/ecs/enzy/article/oto ; Duden Otitis https://www.duden.de/rechtschreibung/Otitis')}
 for l,(native,der,u) in refs.items():
  rec=countries[l];opt=[]
  for w in ('ot','oto'):
   upper=max(float(y[2]) for r in p['files'] if r['language']==l for y in r['hits'].get(w,[]));opt.append(dict(ref=u,same_root_form=True,no_extra_lexical_affix=True,exact_primary_meaning=None,right_pos=None,frequency=dict(mode='lemma_ceiling',ref='30 approved lists by word/language: file/rank/DAG pin',ipm=upper)))
  rec['operands']['n']={'options':opt,'alternatives_exhausted_ref':u+'; direct noun '+native+' does not maintain the ot-/oto- stem. Common historical ancestry of ear/Ohr/auris alone is not a present national t-stem correspondence.'}
  assert max(float(y[2]) for r in p['files'] if r['language']==l for y in r['hits'].get(der.casefold(),[]))>0
  rec['derivatives']=[dict(id='r75:entry:'+l+':'+der,national_lexeme_ref=u,etymology_ref=u,preserved_base_ref='ot- retained in '+der,relation_of_meanings_ref='inflammation of the ear; a condition affecting the organ is not the organ itself')]
 return dict(id=fid,target=t,boundary={'state':'pass','proof':'Greek nominative ous, genitive ōtós: oblique ot- of the documented independent body noun; the inflammatory suffix -ite/-itis is separate from the proposed base. Source: Treccani oto- https://www.treccani.it/vocabolario/oto/ ; no consonant loss in otite/otitis. The forms ear, Ohr, oreille, oído, orecchio, ухо do not make a whole-word internationalism for the hearing/equilibrium organ. Auricle/pinna refer to the outside only, not the organ. Neither the lecture noun nor the plant ear is the operand.'},countries=countries)
def pack():
 a=json.load(open('r75-fresh-legacy.local.json'));b=json.load(open('r75-fresh-new.local.json'));p=dict(commit=a['commit'],files=sorted(a['files']+b['files'],key=lambda x:(x['language'],x['file'])));assert len(p['files'])==30;z=zipfile.ZipFile('wordnet.zip');q=next(b for b in z.read('wordnet/data.noun').splitlines() if b.startswith(b'05320899 '));p['wordnet_target_sha']=hashlib.sha256(q).hexdigest();pathlib.Path('r75-checked-ranks.json.gz').write_bytes(gzip.compress(json.dumps(p,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode(),mtime=0))
if __name__=='__main__':pack();from associative_candidate_selector import select;print(select(build(get('r75-checked-ranks.json.gz')))['status'])
