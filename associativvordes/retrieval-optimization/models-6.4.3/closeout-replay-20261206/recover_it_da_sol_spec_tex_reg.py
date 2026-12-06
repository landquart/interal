"""Reviewed exact recipient derivations for da, sol, spec, tex, and one recovered reg scope."""
from recover import Batch, Path, source, I
import json,sys
PIN='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
T='https://www.treccani.it/vocabolario/'
def k(f,p,c,w=None):return f+':it:'+p,c,w
D=k('da','latin-pivot:data','-t-:lexicalized_participle',3451)
S=k('sol','compound:ipse','ips-:lexical_compound')
P=k('spec','prefix:forward:pro','pro-')
X=k('tex','prefix:together:con','con-')
Y=k('tex','latin-pivot:textus','-tus:deverbal_action_noun')
spec={
3449:(448194,(0,),(),k('da','latin-pivot:donum','donum_deverbal_gift_noun',3456),('donatore','donare','dono2'),'Exact giving adjective, not transplant/chemical noun. Latin donator derives through donare, already a derivative on the noun donum.'),
3450:(49934,(0,1),(),D,('dato','data1'),'Exact input or item of information understood as something given; the homographic forms of the verbs dare/datare do not constitute this noun. Treccani treats lexicalized dato as the dare past participle, same first -t- as independently attested nominal data; no implication that the computer datum came from the calendar noun.'),
3454:(49932,(1,),(),D,('datazione','datare','data1'),'Exact archaeological dating, not merely putting a date on a letter. Italian datare from nominal data from the lexicalized Latin participle with earlier -t-.'),
3455:(None,(),(),D,('datato','datare','data1','https://dizionario.internazionale.it/parola/datato'),'Exact lexicalized adjective dated in the sense outdated, not the native file’s purely grammatical participle reading. The stem derives via datare from older nominal data.'),
3457:(None,(),(49934,),D,('https://www.treccani.it/enciclopedia/metadati_%28altro%29/','dato'),'Exact metadati item; Treccani expressly derives from the noun dato with meta-, after lexicalization of the dat- participle. Independently mirrors the documented control models.'),
10803:(52207,(0,),(),k('sol','prefix:away:de','de-'),('desolato','desolare','https://stel.ub.edu/diccaxv/dictionary/ViewLema/7113'),'Exact deserted/abandoned not courteous apology. Italian desolato from Latin desolatus/desolare, whose etymological derivation directly combines de- with solus in the root family.'),
10804:(73924,(1,),(),k('sol','latin-pivot:soliloquium','loqui:lexical_compound'),('soliloquio',),'Talking to oneself. Late Latin soliloquium explicitly combines solus and the loqui formative.'),
10805:(545553,(0,),(),k('sol','native-suffix:agent:-ista','-ista'),('solista',),'Exact adjective referring to a solo performer, not the paired noun record or dance reading. Italian solo with -ista.'),
10806:(62797,(0,),(),S,('solipsismo',),'Exact theoretical or practical denial of outside existence, not merely a generic selfish disposition. Modern Latin solipsismus explicitly compounds solus + ipse, the first independent semantic formative.'),
10807:(112206,(0,),(62797,),S,('solipsista','solipsismo'),'Exact adherent of solipsism, from already formed solipsismo with earlier ipse.'),
11027:(53916,(0,),(),k('spec','prefix:back:re','re-'),('rispetto','https://alatius.com/ls/index.php?l=respiciens'),'Exact respect as deference, not corresponding verb form. From Latin respectus, itself from respicere, originally re- + specere.'),
11029:(249284,(0,),(),P,('prospetto',),'Exact frontal architectural view/prospect representation, not the verb and not a table. Latin prospectus from prospicere explicitly combines pro- and specere.'),
11031:(8592,(0,),(),k('spec','prefix:under:sub','sub-'),('sospetto2','sospettare','https://alatius.com/ls/index.php?l=suspicio'),'Exact distrust or suspicion noun, separate from the homographic adjective and verb. Continued Latin suspectus/suspicio from sub- plus specere.'),
11032:(56076,(0,),(),k('spec','latin-pivot:specto','spectare_frequentative_from_specere',11022),('spettacolare','spettacolo'),'Exact pertaining to spectacle. From spettacolo < spectaculum < frequentative spectare, not an independent relative adjective directly from specere.'),
11036:(404357,(0,),(249284,),P,('prospettiva1','prospettivo','prospetto'),'Exact geometrical picture showing depth, not the Russian avenue. From adjective prospettivo on Latin prospectus, earlier pro- of prospicere.'),
12031:(43909,(1,2),(),X,('contesto2','contessere'),'Exact context, textual or situational, not the conjugated verb contestare. Latin contextus derives from contexere with earlier con- on texere.'),
12034:(462786,(0,),(),Y,('testuale','testo3','https://dizionario.internazionale.it/parola/testo'),'Exact textual adjective; Italian testo in text sense from Latin textus/textum on texere. The lexicalized -t- stem is shared by the formally parallel Latin noun/participle analyses; retain standard -tus action-noun label used in other control languages.'),
12035:(None,(),(462786,),Y,('https://dizionario.internazionale.it/parola/testualita','testuale','testo3'),'Exact De Mauro noun text-quality. The abstract -ità follows the documented earlier adjective testuale from the noun corresponding to Latin textus, so earliest -tus.'),
12036:(111394,(0,),(43909,),X,('contestuale','contesto2'),'Exact pertaining to context, not legal contemporaneous. From contesto2, ultimately contexere where con- precedes -uale.'),
12037:(538697,(0,),(111394,43909),X,('contestualizzare','contestuale','contesto2'),'Exact contextualize; recipient extract explicitly identifies the contextual adjective plus -izzare, and the previous con- is independently established.'),
12974:(None,(),(),k('reg','latin-pivot:regimentum','-mentum:classical_deverbal_noun'),('reggimento','https://publikationen.badw.de/en/040453075/040453075%5BCC%20BY-NC-ND%5D%7BThLL%20vol.%2011%2C2%2C5%20col.%200657%E2%80%930784%20%28refodio%E2%80%93regnum%29%7D.pdf#page=40','https://www.cnrtl.fr/etymologie/r%C3%A9giment'),'Exact Italian unit/regiment. Treccani chooses Latin regimentum from regere; Latin-focused ThLL col. 736 explicitly labels regimentum a regere with cf. regimen as a parallel, not the source. French-focused TLFi instead proposes regimen as antecedent in its French pathway; this alternative is kept explicitly in provenance, but ThLL’s direct Latin analysis and recipient Treccani agree, including older governor senses.'),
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
