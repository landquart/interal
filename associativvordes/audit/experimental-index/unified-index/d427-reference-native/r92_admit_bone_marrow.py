"""Attested Greek myel- for bone marrow, not human spinal cord, and not a guess that similar Latin/Greek words are the same etymon."""
import sqlite3,sys,gzip,json,hashlib,shutil,pathlib
from associative_candidate_selector import LANGS,select
from associative_selector_native import admit,store_result
T='05285623-n';FID='candidate:grc:myelos:PWN30:'+T
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
baseref='Greek μυελός is an independent noun in Liddell–Scott, marrow of bones: https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Amiddle-liddell.perseus-eng2-n21657/ ; Spanish University of Valencia, https://www.uv.es/histetim/ficha/Nervio.pdf p.3, distinguishes inherited Greek myelos from a LATER Greek borrowing from Latin medulla. Possible distant relation to a different marrow/brain series is not proof of modern preservation.'
records={
'en':('marrow','myeloid','National Cancer Institute https://www.cancer.gov/publications/dictionaries/cancer-terms/def/myeloid and PWN 03012954-a → 05285623-n: adjective of/ressembling bone marrow; not the spinal cord. Ordinary marrow/bone marrow do not conserve the consonantal myel- base. Langenscheidt https://en.langenscheidt.com/english-german/myelon registers anatomical myelon for spinal cord. Bare myel ranks below threshold even including all readings.','relating to bone marrow','myel- + -oid'),
'de':('Knochenmark','myeloisch','Duden https://www.duden.de/rechtschreibung/myelo_ explicitly classifies myelo-/myel- as a bound formative, not the name of the tissue; https://www.duden.de/rechtschreibung/myeloisch verifies the whole derivative specifically of bone marrow. Separate Myelon is Rückenmark, not Knochenmark: https://en.langenscheidt.com/english-german/myelon . Native Knochenmark/Mark does not preserve myel-; remote origin alone is insufficient.','das Knochenmark betreffend','myel-o- + -isch'),
'fr':('moelle','myélome','Académie française https://dictionnaire-academie.fr/article/A9M2480 documents moelle (osseuse), from Latin medulla, not a local derivative of Greek myelos. CNRTL https://www.cnrtl.fr/definition/myélo- formally identifies myél(o)- as a combining element; https://dictionnaire-academie.fr/article/A9M3334 explicitly separates myél- and -ome and relates the disease to bone marrow. No mere frequency of moelle counted for myel-.','заболевание костного мозга; не название самого органа','myél- + -ome'),
'es':('médula ósea','mieloide','Universidad de Salamanca https://dicciomed.usal.es/palabra/mieloide explicitly supplies Greek myel(o)- as a formative and the anatomical bone-marrow relation. Spanish miel is honey and mielo can be the unrelated inflected verb melar (RAE https://dle.rae.es/mielo-); médula ósea/tuétano are independent national equivalents, not this Greek word stem.','relativo a la médula ósea','miel-o- + -ide'),
'it':('midollo osseo','mieloide','Treccani distinguishes Greek combining form https://www.treccani.it/vocabolario/mielo/ from ordinary national noun https://www.treccani.it/vocabolario/midollo/ ; https://www.treccani.it/vocabolario/mieloide/ specifies the bone marrow tissue reading. The extremely rare bare string mielo cannot pass the threshold.','con le caratteristiche del midollo osseo','miel-o- + -ide')}
def profile(d):
 def high(l,w):return max((float(v[2]) for r in d['files'] if r['language']==l for v in r['hits'].get(w.lower(),[])),default=None)
 cs={l:{'required_pos':['n'],'pos_applicability_ref':'Tissue filling the bony cavities, not the spinal cord, its diseases, examination or extraction. N only per object/tissue rule.','operands':{}} for l in LANGS};entries={}
 for l,(term,w,doc,meaning,model) in records.items():
  opts=[dict(ref=doc,same_root_form=False,right_pos=True,exact_primary_meaning=True,no_extra_lexical_affix=None)]
  if l in ('en','it'):
   a={'en':'myel','it':'mielo'}[l];mx=high(l,a);assert mx is not None and mx<3
   opts.append(dict(ref='r91-scoped-rank-receipts.json.gz: '+a,same_root_form=True,right_pos=None,exact_primary_meaning=None,no_extra_lexical_affix=True,frequency={'mode':'lemma_ceiling','ref':'30 approved files, all recorded readings summed by publisher','ipm':mx}))
  if l in ('de','en'):opts.append(dict(ref=doc+' myelon means spinal cord',exact_primary_meaning=False,same_root_form=True))
  if l=='es':opts.append(dict(ref=doc+' miel/mielo false bare forms',exact_primary_meaning=False))
  cs[l]['operands']['n']={'options':opts,'alternatives_exhausted_ref':doc+' '+baseref}
  assert high(l,w)>0,(l,w)
  i='r92:member:'+l+':'+w;cs[l]['derivatives']=[dict(id=i,national_lexeme_ref=doc,etymology_ref=baseref+' '+doc,preserved_base_ref=model,relation_of_meanings_ref=meaning)]
  entries[i]=dict(word=w,lexeme='R92:'+l+':'+w,sense='R92:'+l+':'+w+':marrow',gloss=meaning,model=model,chain=['μυελός','myel-',w])
 cs['ru']['pos_applicability_ref']+=' Medical teaching material https://book.bsmi.uz/web/kitoblar/152370867.pdf p.56 explicitly prints “миелон” with this meaning when explaining an etymology. It does NOT establish contemporary frequency or bare national lexical status. Neither zeros nor derivatives inserted until resolved.'
 case=dict(id=FID,target=T,boundary={'state':'pass','proof':baseref+' No extra Interal lexical suffix on the independently documented base; national combining forms are evidence for the base, not affixes inside that Greek noun.'},countries=cs)
 info=dict(form='myel',meaning='костный мозг как ткань в полостях костей; не спинной мозг',root_source=baseref,scope_proof='General tissue, not a specialized procedure or direct borrowing peculiar to a community. Compare actual independent national naming sets: bone marrow/Knochenmark/moelle osseuse/médula ósea/midollo osseo/костный мозг; do not make five national words out of a shared Latin anatomy label, a general organ medulla or a spinal-cord name. No documented close cognate across six in this sense.',discovery_proof='Blind 03012954-a myeloid exact pertainym → 05285623-n bone marrow. Different from 02761053-a medullary and from the spinal-cord target. No owner-excluded homonym.',entries=entries)
 return case,info
if __name__=='__main__':
 src,dst,ref=sys.argv[1:];assert sha(src)=='35c5651def0cb32c2adea2e3143efc5e0050ff1be5b094e47c9bc66ebd0467de' and not pathlib.Path(dst).exists()
 q,info=profile(json.load(gzip.open('r91-scoped-rank-receipts.json.gz')));shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,));assert c.execute("select 1 from candidate_selector_blind_reverse where target=? and en_lemma='myeloid' and child='03012954-a'",(T,)).fetchone()
 v,added=admit(c,q,info);assert added and v['status']=='ordinary' and v['nonfull_with_derivative']==5;store_result(c,q,v);c.execute("update candidate_selector_blind_reverse set action='new_native_ordinary_candidate' where target=? and en_lemma='myeloid'",(T,))
 assert c.execute("select count(*) from entry where id like 'r92:member:%'").fetchone()==(5,)
 assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(174,)
 for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
 assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
 c.commit();c.close();print('ordinary: 5; sha',sha(dst))
