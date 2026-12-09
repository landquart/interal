"""Reproduce the external form gates and ORDIN exact-registry audit; read only."""
import gzip,hashlib,json,re,sqlite3,sys
from pathlib import Path
w,p,m,d,db,db2,out=map(Path,sys.argv[1:])
def sha(q):return hashlib.sha256(q.read_bytes()).hexdigest()
pins={s:sha(q) for s,q in {
    'worklist':w,'original_queue':p,'methodology':m,
    'brachet':d/'brachet.txt','and':d/'naif.html','tlf':d/'vide.html','db':db,'db2':db2}.items()}
assert pins['worklist']=='37d66ace0dd6db65786de63ae1b1e19b7155222afddc5751b5a67cda117e5426'
assert pins['methodology']=='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
assert pins['brachet']=='eb772d4d0390f9398eaa2963426c500218f3befabca566555ca6d627eaa36a96'
assert 'Nativus  becomes  naif  by  dropping  t' in (d/'brachet.txt').read_text()
assert 'Ivus  becomes  if' in (d/'brachet.txt').read_text()
assert 'de nayve quant le seignur la espouse' in (d/'naif.html').read_text()
assert 'vocivus' in (d/'vide.html').read_text()
W=json.loads(w.read_bytes())['records']
raw=[json.loads(line) for line in gzip.open(p)]
def scope(j,i=0):
    s,=[x for x in W if x['scope_key'][2][1:3]==[j,i]]
    f,c,source=s['scope_key'];v,=[x for x in raw if x['family']==f and x['census_key']==c and x['slot']['source']==source]
    assert v['slot']['status']=='undecided' and not v['slot']['holds']
    return s['scope_key'],v['slot']['glosses']
def anchors(q):
    c=sqlite3.connect(q.resolve().as_uri()+'?mode=ro',uri=True)
    mid=['et11:membership:'+n for n in ('7899','12298','8492','8530','8540')]
    s="""select m.id,m.family,m.language,l.word,b.model_id,m.payload from membership m join lexical_identity l on l.id=m.lexeme_id join binding b on b.membership_id=m.id where m.id in (?,?,?,?,?) order by m.id"""
    a={row[0]:[row[1],row[2],row[3],row[4],json.loads(row[5]).get('documented_first_component')] for row in c.execute(s,mid)}
    ids=[x[0] for x in c.execute("select id from model where family='et11:family:ordin' and language='de' order by id")]
    assert len(ids)==8 and not any('extra' in i for i in ids)
    assert c.execute("select count(*) from membership m join lexical_identity l on l.id=m.lexeme_id where m.family='et11:family:ordin' and m.language='de' and l.word='extraordinär'").fetchone()[0]==0
    frontier=json.loads(c.execute("select payload from model where id=?",('stage643:model:ordin:de:latin-pivot:ordinarius',)).fetchone()[0])['prior_frontier']['outside_open']
    assert [x['word'] for x in frontier]==['extraordinär']
    return a,ids
a,b=anchors(db);assert (a,b)==anchors(db2)
assert a['et11:membership:7899'][-2:] == ['stage643:model:nasc:en:latin-pivot:natiuus','-ivus']
assert a['et11:membership:12298'][-2]=='stage643:model:vac:en:latin-pivot:vacuus'
assert a['et11:membership:8492'][-1]=='-arius'
assert a['et11:membership:8530'][-1]==a['et11:membership:8540'][-1]=='extra-'
gates=[
 { 'record':scope(551377),'type':'root_form_rejection_proposal',
   'method':'nat- is the attested operative allomorph. /t/ drops in naif; /f/ reflects suffix /v/ of -ivus, not stem /t/. Nothing authorizes a NASC allomorph ending in f. Confirmed ancestry does not by itself establish an admissible form.',
   'sources':['https://anglo-norman.net/entry/naif','https://archive.org/details/etymologicaldict00bracrich','https://upload.wikimedia.org/wikipedia/commons/9/9c/Commentaries_on_the_laws_of_England_%28IA_commentariesonla021768blac%29.pdf#page=106']},
 { 'record':scope(11264),'type':'root_form_rejection_proposal',
   'method':'The exact dessert noun follows the voidee/voider branch from D127, not a homographic noun. In the condition under review, no documented dorsal reflex of VAC appears on the final form; d is not evidence that the final stem dorsal survived. Preserve the established historical connection and the deformation distinction.',
   'sources':['https://iiif.archive.org/iiif/oedxbarch$304/full/1300,/0/default.jpg','https://iiif.archive.org/iiif/oedxbarch$307/full/1300,/0/default.jpg','https://www.cnrtl.fr/definition/Vide']},
 { 'record':scope(6536627),'type':'registry_gap_verified',
   'method':'Only an exact exterior frontier under bare ordinarius, not an accepted member or model. The same extra-first shape has distinct exact Italian and Russian bindings, but those IDs cannot be reused for German. Hold for the German scope and its separate model authority.',
   'foreign_precedents':['et11:membership:8530','et11:membership:8540']}
]
out.write_text(json.dumps({'pins':pins,'anchors':a,'de_ordin_models':b,'gates':gates,'catalog_members_mutated':0,'catalog_frequency_writes':0,'approved_exclusions_applied':0,'v181_confirmed':505,'v181_residual':46},ensure_ascii=False,indent=2,sort_keys=True)+'\n')
