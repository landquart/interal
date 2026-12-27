"""Diagnostic sample only. Absence of other related words/auxiliary corpus sources is not inferred. No update to any canonical form."""
import json,gzip,sys,pathlib
from standardize_root_position import choose
G={'en':'Germanic','de':'Germanic','fr':'Romance','es':'Romance','it':'Romance','ru':'Slavic','pl':'Slavic','sv':'Germanic','ca':'Romance','oc':'Romance','ro':'Romance'}
panel=[('en','depilatory',[('US','ɪ'),('UK-A','ɪ'),('UK-B','ɪ')],'English Wiktionary current pronunciation /dəˈpɪləˌtɔɹi/ etc.; the middle p_V_l is ɪ in all three https://en.wiktionary.org/wiki/depilatory'),('de','epilieren',[('DE','i')],'Pronunciation [epiˈliːʁən]; root p_i_l and not the subsequent long suffix vowel https://de.wiktionary.org/wiki/epilieren'),('ru','эпиляция',[('RU','ɪ')],'[ɛpʲɪˈlʲat͡sɨɪ̯ə], the vowel immediately following п, https://ru.wiktionary.org/wiki/эпиляция'),('es','pelo',[('ES','e')],'SpanishDictionary/Forvo Spanish noun pelo [ˈpe.lo], https://www.spanishdict.com/pronunciation/pelo ; R69 confirmed body-hair primary.'),('es','depilar',[('ES','i')],'SpanishDictionary published syllabified pronunciation of depilar, https://www.spanishdict.com/pronunciation/depilar ; RAE https://dle.rae.es/depilar. This word is a standardization witness, NOT a retrospective new associative derivative in an already fully primary country.')]
rank=json.load(gzip.open('r69-gated-ranks.json.gz'));lem=[]
for l,w,pron,sref in panel:
 ip={}
 for r in rank['files']:
  if r['language']!=l:continue
  h=r['hits'].get(w,[]);assert len(h)<=1,(l,w,r['file']);ip[r['file']]=h[0][2] if h else None
 assert any(z is not None for z in ip.values());lem.append(dict(l=l,lemma=w,pronunciations=[dict(id=i,segment=s) for i,s in pron],source=sref,IPM=ip))
D=json.load(open('r101-pinned-segment-distances.json'));out=choose(['i','e'],lem,G,D)
assert out['active_languages']==4 and out['winner']=='e' and out['score']['i']!='0'
P=dict(panel_scope='Only these five explicitly inspected lemmas in four languages, not a normative decision. Remaining national and auxiliary words NOT certified exhaustive, no replacement of the current form pil.',groups=G,lemmas=lem,distances=D,result=out)
pathlib.Path('r101-pil-pel-panel.json').write_text(json.dumps(P,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
from fractions import Fraction as F
print({s:round(float(F(v)),5) for s,v in out['score'].items()}, {s:round(float(F(v)),5) for s,v in out['language_shares']['es'].items()})
