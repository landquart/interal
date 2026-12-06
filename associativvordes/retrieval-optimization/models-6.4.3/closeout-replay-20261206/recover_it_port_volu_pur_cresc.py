"""Reviewed exact Italian port, volu, pur and cresc derivations."""
from recover import Batch, Path, source, I
import json,sys
PIN='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
T='https://www.treccani.it/vocabolario/'
def k(f,p,c,w=None):return f+':it:'+p,c,w
V=k('volu','prefix:back:re','re-',12850)
E=k('volu','prefix:out:e','e-')
X=k('port','prefix:out:ex','ex-')
D=k('port','prefix:away:de','de-')
C=k('cresc','native-suffix:noun:-ita','-ita:deverbal_action_noun')
B=k('cresc','prefix:together:con','con-')
spec={
12851:(31570,(1,),(),V,('rivoluzione','rivolgere'),'Exact rotation/orbital turning, not the socio-political sense. Treccani and native source derive revolutio from revolvere, re- plus volvere.'),
12852:(461872,(0,),(),E,('evolvere',),'Exact implementation of progressive change in the frozen Italian source; the historical formation is Latin e- + volvere.'),
12853:(50453,(0,1,2),(461872,),E,('evoluzione','evolvere'),'Exact evolution across progressive-change readings. Latin evolutio is derived from already prefixed evolvere; e- precedes -tio.'),
12854:(51586,(0,),(),k('volu','prefix:direction:in','in-'),('involuzione','involgere'),'Exact atrophy/developmental regression physiology reading; native and Treccani descend from involutio, already prefixed in- in involvere.'),
12857:(449637,(0,),(461872,),E,('evolutivo','evolvere'),'Exact evolutionary adjective. Italian or modeled adjectival suffixation follows already prefixed evolvere.'),
12858:(135016,(0,),(31570,),V,('rivoluzionario','rivoluzione','rivolgere'),'Exact participant noun, not the adjectival homograph. Political sense follows Italian rivoluzione, which continues re-volvere. Recipient historical article used only for the parent formation, not to infer the noun sense from astronomy.'),
3235:(133820,(0,),(),C,('crescita',),'Exact growth/development from crescere; Italian deverbal noun with -ita, not the substantivized present participle crescente.'),
3237:(32061,(0,),(),k('cresc','prefix:direction:ad','ad-'),('accrescere',),'Exact increase in quantity or number; Latin ad- + crescere.'),
3240:(39209,(0,),(),B,('concreto','concrescere'),'Exact adjective real (opposed to abstract), not homographic noun. Latin concrētus from already combined con- + crescere.'),
3241:(None,(),(133820,),C,('https://www.treccani.it/magazine/lingua_italiana/articoli/parole/decrescita.html','crescita'),'Treccani supplies both reduction of growth and the later economic degrowth sense. Explicit de- on derived noun crescita, not a direct nominalization of the verb decrescere; -ita first.'),
3242:(452009,(0,),(),k('cresc','prefix:away:de','de-',3238),('decremento','decrescere'),'Exact gradual diminution; Latin decrementum derives from already prefixed decrescere, so de- first, unlike independently formed decrescita.'),
3244:(458826,(0,),(39209,),B,('concretizzare','concreto','concrescere'),'Exact materialize a plan or work, from concreto. Latin concrescere contributes initial con-, earlier than verbal -izzare.'),
9298:(45848,(0,),(),k('port','native-suffix:capacity:-atile','-atile'),('portatile',),'Exact portable adjective, not portable computer noun. Treccani treats it as direct derivative of portare; the participial stem mentioned by the extract is not an independent lexical base, so adjectival -atile is first.'),
9302:(49223,(0,),(),X,('esportare',),'Exact carry abroad. Latin exportare directly adds ex- to portare.'),
9305:(462213,(0,),(),D,('deportare',),'Exact forcible transportation away. The Italian verb through French déporter continues Latin deportare, de- with portare.'),
9306:(None,(),(462213,),D,('deportazione','deportare'),'Exact penalty of forced residence away from homeland, not another historical term. The Latin action noun deportatio through French déportation follows earlier prefixed deportare.'),
9308:(None,(),(),k('port','native-suffix:capacity:-abile','-abile'),('portabilita','portabile'),'Exact portability noun; the publisher’s multiple senses share portabile as the parent, prior -abile on portare.'),
9310:(51065,(0,),(),k('port','prefix:direction:in','in-',9301),('importatore','importare'),'Exact importing adjective, not person noun; importare latent in importatore already has in- with portare.'),
9311:(419466,(0,),(49223,),X,('esportatore','esportare'),'Exact exporting adjective, distinct from a person noun; first ex- in already formed esportare.'),
9312:(419816,(0,),(),k('port','prefix:back:re','re-',9303),('reporter','https://www.merriam-webster.com/dictionary/report','https://ttabvue.uspto.gov/ttabvue/ttabvue-77372056-EXA-4.pdf#page=20'),'Exact journalist/correspondent. English report from Anglo-French reporter < Latin reportare re- + portare, before -er. Same root model as independently verified Italian riportare.'),
9684:(136680,(0,1,2,3),(),k('pur','native-suffix:quality:-ezza','-ezza:denominal_abstract_noun'),('purezza',),'Exact physical or figurative purity. Treccani and native record derive it from puro, Italian abstract -ezza, not the separately inherited purità.'),
9688:(51128,(0,),(),k('pur','prefix:negative:in','in-',9687),('impurita','impuro'),'State of being impure; Late Latin impuritas follows impurus, with earlier negative in-.'),
9691:(None,(),(),k('pur','native-suffix:purity_practice:-iste','-iste'),('purista','https://www.cnrtl.fr/etymologie/puriste'),'Exact linguistic purist from French puriste, which TLFi directly derives from pur with -iste and attests in exact sense in 1625.'),
9692:(539208,(0,),(),k('pur','native-suffix:practice_or_doctrine:-isme','-isme'),('purismo','https://www.cnrtl.fr/etymologie/purisme'),'Exact movement seeking linguistic purity. Italian dictionary attributes the loan to French; TLFi specialized source language article analyzes the exact 1701 sense as French pur + -isme independently of puriste, contrary to Treccani/Coverage description of the donor. Matches previously resolved donor lexeme scope.'),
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
