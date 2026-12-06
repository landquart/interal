"""Reviewed exact recipient derivations for jac, mod, simil and form."""
from recover import Batch, Path, source, I
import json,sys
PIN='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
T='https://www.treccani.it/vocabolario/'
def k(f,p,c,w=None):return f+':it:'+p,c,w
E=k('jac','prefix:out:e','e-')
O=k('jac','prefix:toward:ob','ob-',5646)
M=k('mod','native-suffix:relational:-ale','-ale:denominal_relational_adjective')
N=k('mod','latin-pivot:modernus','-ernus:temporal_adjective')
S=k('simil','latin-pivot:simulo','-ō:deadjectival_verb',10749)
A=k('simil','prefix:direction:ad','ad-')
spec={
5640:(None,(),(),E,('eiettare','eietto'),'Exact eject verb, not iettare to cast a spell. Eiettare from Latin intensive eiectare on the eicere participle; original e- + iacere before intensive suffix.'),
5641:(132006,(0,1),(),E,('eiezione','eietto'),'Exact ejection, including technical and medical examples. Latin eiectio is from eicere, which already adds e- to iacere.'),
5651:(283811,(0,),(),k('jac','prefix:under:sub','sub-',5648),('soggettivo','soggetto2'),'Exact adjective reflecting personal views, not the conjugated verb soggettivare. Treccani Latin subiectivus from subiectum, ultimately sub- + iacere.'),
5652:(289026,(0,),(),O,('oggettivo','oggetto'),'Exact objective adjective, externally grounded; not verb oggettivare and not legal-only reading. Latin obiectivus from obiectum, prior ob-.'),
5653:(466214,(0,),(289026,),O,('oggettivita','oggettivo','oggetto'),'Exact objectivity abstract noun. The first formative follows Latin ob- + iacere, then -ivus and later -ità.'),
7674:(419519,(4,),(),M,('modale2',),'Exact ancient Greek/Gregorian musical-mode reading; Treccani modale2 from modo, not modale1 from moda. Italian adjective first -ale.'),
7675:(52649,(0,),(419519,),M,('modalita','modale2'),'Exact mode in which a phenomenon occurs; it follows the adjectival lexeme modale2 before later -ità. The musical and manner senses are of the same modo-derived adjective.'),
7676:(135535,(0,1),(),k('mod','latin-pivot:moderor','moderor:denominal_verb',7677),('moderato','moderare'),'Exact lexicalized non-extreme adjective, not its noun or solely grammatical reading. Prior Latin moderari from modus, then lexicalized participle.'),
7682:(72366,(0,),(),k('mod','latin-pivot:modulus','-ulus',7683),('modulatore','modulare2','modulo'),'Exact technical device or component doing the modulation; recipient noun record matches the electronic device, not the person noun. The exact archived gloss also appears in the source adjective record but likewise describes an instrument; Treccani expressly distinguishes technical noun and adjective. The chain goes through already derived Latin modulus, -ulus first.'),
7684:(None,(),(),N,('modernizzare','moderno','https://www.cnrtl.fr/etymologie/moderniser'),'Exact verb making modern or updating. French moderniser from moderne; Late Latin modernus from adverb modo (the Latin modulus ancestor is not involved), first lexical -ernus after the root-bearing adverb.'),
7685:(413750,(0,),(),N,('modernizzazione','modernizzare','moderno'),'Exact imparting modern traits to a system; modernizzazione follows modernizzare and already formed Latin modernus, prior -ernus.'),
10750:(54903,(0,),(),S,('simulazione','simulare'),'Exact act/result of simulation; Latin simulatio from the independently formed deadjectival simulare, historically simulo, prior -ō.'),
10751:(46966,(0,),(),A,('assimilare',),'Exact render similar. Latin assimilare/assimulare independently attaches assimilated ad- to similis; the route is not deduced just from spelling or conflated with independently formed simulare.'),
10752:(120785,(0,),(46966,),A,('assimilazione','assimilare'),'Exact action noun assimilation/applying similarity. Latin assimilatio follows assimilare/assimulare, earlier assimilated ad- on similis.'),
10755:(None,(),(),S,('simulatore','simulare'),'French archive gloss simulateur covers agent and technical nominal senses. Treccani attests both as the same lexeme from Latin simulator; it expressly identifies older simulare, so either noun reading has the same first deadjectival formative.'),
4464:(None,(),(),k('form','prefix:away:de','de-'),('deformare',),'Exact verb deform. Treccani supplies the exact sense and explicitly treats Latin deformare as forma with de-, not indirect formation based on the modern surface verb.'),
4465:(53831,(0,1),(),k('form','prefix:back:re','re-'),('riforma','riformare'),'Exact improvement of an institution, practice, or non-physical thing. Recipient noun riforma follows riformare, and Latin reformare has the active re- formation. This follows the established form family separation of prefix-led Latin branches from denominal base-model entries.'),
}
raw=source(Path(sys.argv[2]),{ln for ln,*_ in spec.values() if ln}|{p for _,_,parents,_,_,_ in spec.values() for p in parents},PIN)
def export(line,slots=()):
 j,h,t=raw[line]
 assert j['lang_code']=='it'
 p={'lemma':j['word'],'original_line':line,'source_edition_sha256':PIN,'raw_sha256':h,'trimmed_raw_sha256':t,'source_pos':j['pos']}
 if j.get('etymology_texts') and not any('mancante' in v for v in j['etymology_texts']):p['stated_etymology']=j['etymology_texts']
 if slots:
  s={i:j['senses'][i] for i in slots}
  assert all(r.get('glosses') and not (r.get('alt_of') or r.get('form_of')) for r in s.values())
  p['sense_slots']={i:r['glosses'] for i,r in s.items()}
 return p
b=Batch(Path(sys.argv[1]))
for n,(ln,slots,parents,(key,component,witness),urls,reason) in spec.items():
 d=b.archive(n)
 e=[v if v.startswith('https') else T+v+'/' for v in urls]
 p=export(ln,slots) if ln else {}
 if ln:assert p['lemma']==d['word']
 z=b.c.execute('select payload from intake_identity where id=?',(I(n),)).fetchone()
 if z:
  loc=json.loads(z[0])['source_loci']
  hits=[x for x in loc if isinstance(x,dict) and x.get('raw_sha256') in (p.get('raw_sha256'),p.get('trimmed_raw_sha256')) and x.get('slot') in slots and x.get('pos')==p.get('source_pos')]
  p['pinned_intake_loci']=hits or loc
 p.update(parent_articles=[export(x) for x in parents],publisher=e[0],source_documents=e,reason=reason)
 b.use(n,key,component,p,witness=witness)
b.write(sys.argv[3],len(spec))
