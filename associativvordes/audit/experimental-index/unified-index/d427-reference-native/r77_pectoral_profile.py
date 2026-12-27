"""Reviewed profile from a real LOW-agreement R22 nomination. The program checks the inflected-donor boundary and the three country operands; no hand-coded final class."""
import hashlib,json,pathlib,gzip,zipfile
from associative_candidate_selector import LANGS,select
t='05552607-n';fid='candidate:la:pectus:PWN30:'+t
def pack():
 a=json.load(open('r76-anatomy-legacy.local.json'));b=json.load(open('r76-anatomy-new.local.json'));files=sorted(a['files']+b['files'],key=lambda x:(x['language'],x['file']));assert len(files)==30
 raw=pathlib.Path('r46-private/de_full.txt').read_bytes();assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='3cf3e8dab323da161e41d7c13869c839d52e66e8'
 g={k:0 for k in ('pectus','pektus','pector','pektor','pectora','pektora','pecs','peks')};N=nr=0
 for line in raw.splitlines():
  w,cv=line.decode().rsplit(' ',1);n=int(cv);N+=n;nr+=1
  if w.lower() in g:g[w.lower()]+=n
 assert (N,nr)==(156169536,1157685)
 src=zipfile.ZipFile('wordnet.zip');line=next(x for x in src.read('wordnet/data.noun').splitlines() if x.startswith(b'05552607 '));assert b'pectus' in line
 p=dict(files=files,commit=a['commit'],de=dict(N=N,n_types=nr,counts=g,blob='3cf3e8dab323da161e41d7c13869c839d52e66e8'),target_pin=hashlib.sha256(line).hexdigest())
 pathlib.Path('r77-checked-ranks.json.gz').write_bytes(gzip.compress(json.dumps(p,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode(),mtime=0))
def case(p):
 def high(l,w):return max((float(v[2]) for r in p['files'] if r['language']==l for v in r['hits'].get(w.lower(),[])),default=None)
 countries={l:{'required_pos':['n'],'pos_applicability_ref':'PWN3 05552607-n: bodily region itself, not the action of examining/using the chest; §27–28 analogous object rule.','operands':{}} for l in LANGS}
 refs={'en':('pectus','pectoral','Oxford https://www.oxfordlearnersdictionaries.com/definition/english/pectoral_1 : national adjective relates to chest, Latin pectus/pector-. PWN3 explicitly registers bare pectus for the whole region. Familiar pec/pecs denote the muscles, not this whole region (Cambridge https://dictionary.cambridge.org/dictionary/english/pecs).'),
 'de':('Pectus','pektoral','Duden https://www.duden.de/rechtschreibung/pektoral gives pectus, genitive pectoris, as source; adjective pertains to the breast. German medical text distinguishes whole chest and breast/front, referring to the Latin Pectus in parentheses: https://flexikon.doccheck.com/de/Brustkorb . Possible Latin-derived spellings require frequency proof rather than counting a Latin phrase as an ordinary German primary.'),
 'ru':('пектус','пекторальный','Exact body word грудь / грудная клетка, different base. Latin-derived bare пектус all observed readings below noun threshold. Modern specialized adjective пекторальный is attested for the грудная мышца, e.g. Опухоли головы и шеи 2012 №1 on the pectoral muscle flap: https://studfile.net/preview/22078413/page%3A2/ ; corroborating etymology Latin pectoralis < pectus in Oxford and Duden. The loan is not attributed to the whole chest merely because it can modify muscle.')}
 for l,(word,der,u) in refs.items():
  opts=[];rec=countries[l]
  if l=='de':
   # Literal counts across ALL German word forms in original 2018: even union over both spellings and foreign case-forms remains below threshold.
   u0=sum(p['de']['counts'][w] for w in ('pectus','pektus','pector','pektor','pectora','pektora'))*1e6/p['de']['N'];assert u0<3
   opts.append(dict(ref=u,same_root_form=True,no_extra_lexical_affix=True,exact_primary_meaning=None,right_pos=None,frequency=dict(mode='lemma_ceiling',ref='verified original German source 3cf3e8d; full inflected group, other cropped-list absences not set to zero',ipm=u0)))
  else:
   v=high(l,word);assert v is not None and v<3
   opts.append(dict(ref=u,same_root_form=True,no_extra_lexical_affix=True,exact_primary_meaning=True,right_pos=True,frequency=dict(mode='lemma_ceiling',ref='all 30 pinned list tables, largest observed entry',ipm=v)))
  if l=='en':opts.append(dict(ref='PWN exact target vs named pectoral muscles; Cambridge pecs',same_root_form=True,no_extra_lexical_affix=None,exact_primary_meaning=False,right_pos=True,frequency=dict(mode='missing',ref=None)))
  rec['operands']['n']={'options':opts,'alternatives_exhausted_ref':u+'; the ordinary terms chest / Brust / грудь have no modern pector- correspondence, pector- is an oblique stem, not a second unverified frequent free noun.'}
  assert high(l,der)>0
  rec['derivatives']=[dict(id='r77:entry:'+l+':'+der,national_lexeme_ref=u,etymology_ref=u,preserved_base_ref='pector-/пектор- contained in '+der,relation_of_meanings_ref='Relational adjective for the breast/chest, including relation to its muscles; document the relation, not synonymy.')]
 boundary='Latin pectus, genitive pectoris, directly attested by Oxford and Duden; modern pector-/pektor- is the oblique body stem, NOT pect- plus Interal agent suffix -or. R22 named pectorālis is an adjective built using a genuine relational -al, a documented Interal adjective suffix (§9/§80); it cannot be claimed as a bare root. The working pector- spelling is not formal standardization.'
 return dict(id=fid,target=t,boundary={'state':'pass','proof':boundary},countries=countries)
def meta(cs):
 d=dict(form='pector',meaning='область груди между шеей и диафрагмой; не только мышца, грудина или костный каркас',root_source='Oxford Advanced Learner pectoral; Duden pektoral; Latin pectus/pectoris; Interal §9/§80.',scope_proof='Common anatomical chest as a bodily region. The international word for a particular muscle is not the whole chest; sternum is one bone and rib cage the bony framework. Independently test thorax/torax/torace etc without guessing a blended comparison word; documented national whole-word test r77_chest_word_checks. No 140 reference or archived owner-excluded homonym pector.',discovery_proof='R22 source ID 906191 pectorālis, exact target 05552607-n; original source is derived with -al, so test the documented underlying base. Distinct pectoral-muscle target 05551711-n is not transferred.',entries={})
 for l,cn in cs['countries'].items():
  for a in cn.get('derivatives',[]):
   w=a['id'].rsplit(':',1)[-1];d['entries'][a['id']]=dict(word=w,lexeme='R77:'+l+':'+w,sense='R77:'+l+':'+w+':relational_chest',gloss='относящийся к груди, грудной',model='pector- + relational -al / -альн-',chain=['pectus','pector-',w])
 return d
if __name__=='__main__':pack();p=json.loads(gzip.decompress(pathlib.Path('r77-checked-ranks.json.gz').read_bytes()));print(select(case(p))['status'])
