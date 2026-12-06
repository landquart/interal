"""Reviewed exact recipient derivations for vol, alter, curr, cur, flu."""
from recover import Batch, Path, source, I
import json,sys
PIN='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
T='https://www.treccani.it/vocabolario/'
def k(f,p,c,w=None):return f+':it:'+p,c,w
V=k('vol','latin-pivot:voluntas','voluntas_deverbal_will_noun',12794)
A=k('alter','native-suffix:practice_or_doctrine:-isme','-isme')
K=k('cur','latin-pivot:curo','-are:denominal_verb',3381)
spec={
12795:(54634,(0,),(),V,('involontario','volontario','volonta'),'Exact unintentional adjective. Latin involuntarius layered negative in- on voluntarius; prior voluntas from the will verb, supported by canonical IT entry.'),
12796:(135588,(0,),(),k('vol','latin-pivot:benevolus','bene:lexical_compound'),('benevolo',),'Exact well-disposed adjective. Latin benevolus compounds the positive lexical adverb bene with the root of velle, not from already derived voluntas.'),
12797:(135259,(0,),(),k('vol','latin-pivot:malevolus','male:lexical_compound'),('malevolo',),'Exact malevolent adjective, not substantivized person; Latin malevolus directly combines male with velle.'),
12800:(57361,(0,),(54634,),V,('involontariamente','involontario','volontario'),'Exact involuntarily adverb; -mente follows already derived involontario, ultimately earlier voluntas.'),
1764:(119661,(0,1),(),k('alter','latin-pivot:alteritas','-itas:denominal_abstract_noun'),('alterita',),'Exact alterity difference of entities. Latin alteritas from alter with abstract -itas.'),
1765:(90574,(0,),(),k('alter','latin-pivot:altercor','-cari:depronominal_verb'),('alterco','altercare','https://logeion.org/altercor'),'Exact heated argument noun, not conjugated form. Takes Italian altercare as parent, from Latin altercari/altercor built on alter; the older alterc- verb formative precedes the nominal conversion.'),
1767:(48214,(0,),(),A,('altruismo','altrui','https://www.cnrtl.fr/etymologie/altruisme'),'Exact unselfish devotion to others. Italian and French descriptions both identify the -ism formation on oblique pronominal shape altrui; the prior dative is grammatical, not a counted lexical formative.'),
1768:(48216,(0,),(48214,),A,('altruista','altruismo','https://www.cnrtl.fr/etymologie/altruiste'),'Exact person who devotes themselves to the interests of others. Treccani derives the noun from the already formed altruism lexeme, so earlier -ism applies, not just the surface -ista.'),
3305:(32375,(0,),(),k('curr','latin-pivot:currens','-nt-:lexicalized_present_participle'),('corrente1','correre'),'Exact given qualifier “running” for water, not the noun current or the substantial “in circulation” sense. Treccani attests running water and water moving; this is the lexicalized adjectival participle of correre.'),
3308:(422722,(1,),(),k('curr','prefix:together:con','con-',3307),('concorrente','concorrere'),'Exact market competitor person, not adjective or sporting-only sense. Concorrente follows already compounded Latin concurrere; first con-.'),
3311:(459153,(0,),(),k('curr','latin-pivot:cursor','-tor:deverbal_agent_noun'),('cursore',),'Exact historical runner, not device or computer position. Treccani directly gives Latin cursor from currere in this reading; first -tor.'),
3313:(2370,(0,),(),k('curr','native-suffix:agent:-itore','-itore:deverbal_agent_formative'),('corridore2','correre'),'Exact running adjective and earlier Italian corritore; Treccani identifies independent Italian formation on correre rather than the learned loan cursor.'),
3379:(None,(),(),K,('curativo','curare'),'Exact curative adjective. Treccani identifies direct curare ancestry (frozen etymology lists generic cura), so earlier Latin denominal verb formative -are precedes -tivo.'),
3380:(34636,(0,),(),K,('curabile','curare'),'Exact curable adjective. Treccani traces Latin curabilis, with curare older; existing canonical Italian -are before -bilis in the cura-root family.'),
3387:(406284,(0,),(),k('cur','french-pivot:manucure','manus:lexical_compound'),('manicure','https://www.cnrtl.fr/etymologie/manucure'),'Exact professional, not manicure treatment. Classified relative to cura family, the first added independent element is the hand component from Latin manus. This does not alter the order in manu family.'),
3388:(406285,(0,),(),k('cur','french-pivot:pedicure','pedis:lexical_compound'),('pedicure','https://www.cnrtl.fr/etymologie/p%C3%A9dicure'),'Exact professional, not pedicure treatment. Classified relative to cura family, the first added independent element is the foot component from Latin pes/pedis. This does not alter the order in ped family.'),
4386:(107736,(1,),(),k('flu','latin-pivot:fluxus','-tus:deverbal_flow_noun'),('flusso','fluire'),'Exact literal flow, not a particular mathematical flux sense. Treccani distinguishes recipient fluxus noun from the passive participial form; first Latin deverbal flow noun, no redirection to fluctus waves based on formal similarity.'),
4388:(382651,(0,),(),k('flu','prefix:direction:ad','ad-'),('affluente','affluire'),'Exact tributary noun, not economic affluent adjective. The hydrological reading is directed to already prefixed Latin affluere with assimilated ad-, before noun lexicalization.'),
4390:(419792,(0,),(),k('flu','latin-pivot:fluctus','-tus:deverbal_motion_noun',4385),('fluttuazione','fluttuare'),'Exact undulating motion, not transport of logs or an abstract economic-only sense. Latin fluctuatio from fluctuare, then already formed fluctus with first -tus.'),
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
