"""Reviewed exact recipient derivations for solu, st, tag, vest, viv."""
from recover import Batch, Path, source, I
import json,sys
PIN='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
T='https://www.treccani.it/vocabolario/'
def k(f,p,c,w=None):return f+':it:'+p,c,w
S=k('solu','latin-pivot:solvens','-nt-:lexicalized_present_participle')
TAN=k('tag','latin-pivot:tangens','-nt-:lexicalized_present_participle')
I_V=k('vest','prefix:direction:in','in-',12593)
V=k('viv','prefix:above:supra','supra-')
C=k('viv','prefix:together:con','con-')
spec={
10869:(137203,(0,),(),S,('solvente','solvere'),'Exact chemical solvent noun, not finance or a mere verb form. Treccani physical dictionary identifies Latin solvens; specialized noun lexicalized on the -nt- participial formative.'),
10876:(51741,(0,),(),k('solu','prefix:separation:ab','ab-',10875),('assoluto','assolvere'),'Exact independent/not linked adjective. Latin absolutus from already formed absolvere with ab-, not an independent adjective derived solely by -utus.'),
10877:(418409,(0,),(),k('solu','latin-pivot:solubilis','-bilis',10870),('solubilita','solubile'),'Exact dissolvability noun, not figurative resolvability. Italian noun from solubile, with early -bilis in Latin solubilis.'),
10879:(415042,(0,),(137202,),S,('insolvenza','insolvente','solvente'),'Exact inability to meet obligations. Three Treccani articles give insolvency from insolvente, in- plus financial adjective solvente, earlier lexicalized -nt- from solvere. Evidence uses financial solvente rather than the chemical exact sense to establish the immediate base; shared initial formative is not inferred solely from its spelling.'),
11203:(55148,(0,),(),k('st','latin-pivot:stabilis','-bilis',11202),('stabilimento','stabilire','stabile'),'Exact industrial establishment/building; from stabilire, which already incorporates Latin stabilis with -bilis.'),
11205:(138048,(0,),(),k('st','prefix:together:con','con-'),('costante','constare'),'Exact adjective invariant with time, not the noun for a mathematical constant. Latin constans from already formed con- + stare.'),
11206:(51900,(0,),(),k('st','prefix:direction:in','in-'),('istante2','instante','https://logeion.org/insto'),'Exact instant of time, not legal petitioner from another source slot. Latin instant- lexicalized from instare, which already combines in- with stare.'),
11207:(138586,(0,),(),k('st','greek-pivot:statikos','-tikos:deverbal_relational_adjective'),('statica','statico1'),'Exact mechanical field of statics, not building stability or merely the feminine adjective. Italian nominalized adjective statico from Greek statikos; relation to Greek ἵστημι and the στά-formative explicit.'),
11474:(38937,(0,),(),TAN,('tangente1',),'Exact touching/tangent adjective, not geometric noun, bribe, or mere verb spelling. Lexicalized Latin tangens from tangere, first -nt-.'),
11475:(417298,(0,),(38937,),TAN,('tangenziale','tangenza','tangente1'),'Exact ring road noun, not geometric adjective. Recipient Treccani supplies tangenza from tangente; later metonymic substantivation does not change initial -nt-.'),
11480:(175039,(0,),(),k('tag','latin-pivot:tactus','-tus:deverbal_sense_noun'),('tatto_res-2e3d0be9-0036-11de-9d89-0016357eee51','tangere'),'Exact sense of touch, not figurative social tact. Latin noun tactus from tangere, primary lexical action/sense -tus.'),
11481:(54548,(0,),(),k('tag','prefix:negative:in','in-',11477),('intatto','tangere'),'Exact unspoiled/intact. Treccani documents in- plus the grammatical participle tactus, not derived from the independent sense noun tactus. First lexical formative in-.'),
12594:(51561,(2,),(),I_V,('investimento','investire'),'Exact deployment of money into productive activity, not vehicle impact or other senses. Continuation of already prefixed investire (Latin in- and vestire).'),
12596:(51562,(1,),(),I_V,('investitore','investire'),'Exact person who invests money. Earlier investire from in- and vestire, before the agent suffix.'),
12597:(51563,(0,1),(),I_V,('investitura','investire'),'Exact conferral of authority, traditionally feudal/political. Medieval investitura formed after already prefixed investire, in- first.'),
12979:(419146,(0,),(),k('vest','prefix:across:trans','trans-',12595),('travestitismo','travestito','travestire'),'Exact Italian practice noun, not a person-denoting lexeme. This scope already has confirmed admission; no review or reopening of the separately excluded French word. Earlier Italian tra- (Latin trans-) on vestire.'),
12656:(38490,(0,),(),V,('sopravvivere',),'Exact outlive someone. Late Latin supravivere explicitly has supra- plus vivere.'),
12657:(None,(),(38490,),V,('sopravvivenza','sopravvivere'),'Exact survival noun, directly attested by Treccani; the frozen source has a narrower hardships gloss, so exact attestation is the publisher. First supra- in supravivere before -enza.'),
12658:(460328,(0,),(),C,('conviviale','convivio','convivere'),'Exact convivial relaxed social setting. Treccani carries the Latin banqueting adjective through convivium, derived from already prefixed convivere.'),
12659:(212951,(0,),(),C,('convivenza','convivere'),'Exact living together, not the narrower romantic noun or political meaning. The Italian noun follows Latin convivere = con- and vivere.'),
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
