"""Shared exact formula/constants from the archived D191 source sweep."""
from collections import Counter
from decimal import ROUND_CEILING
import unicodedata
from apply_bounds import RANKS,count_ipm,quant
WEB='de/sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json'

SUB='de/hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'

WEB_ORIG='1618a9b61e78e191000fa4fdca96416ff9df5dbd8086a28a34ce035eb018f60c'

WEB_BODY='0c18eca29f31c1999fbfb84995ae32c925bc26b064862c79242b779791780a3d'

SUB_ORIG='a5fc13f4efaaf70fd9226d11295fd3cd4c2264852ee1fad22c0abaf64acec8dc'

LOOKUP='0c0f5dac443205e90e0a38538b012b04333d88f8982cb82785caa8d1d0637884'

APP={WEB:'3f2ff24991667137c9b7b656d1572c435e236b15e900b9bd3aefbf36265bd289',
     SUB:'9a316d6dbba603f5765ff05f088a553aad4a15bd68a9fb70191290ff6e3278d2'}

WEB_DEN,SUB_DEN=1146309487,155349177

def normal(s):
 a=s.casefold()
 if a.isascii() and a.isalpha():return a
 return ''.join(ch for ch in unicodedata.normalize('NFKD',a) if ch.isascii() and ch.isalpha())

def derive_upper(web,sub,cleaned):
 W=sum(x[-1] for x in web);S=sum(x[-1] for x in sub)
 cv=Counter()
 for _,_,x,q in sub:cv[x]+=q
 w=quant(count_ipm(max(99,W),WEB_DEN),ROUND_CEILING)
 # Pad by at least one original token rather than claiming exact zero.
 s=max(quant(count_ipm(max(1,S),SUB_DEN),ROUND_CEILING),
       round(sum(quant(count_ipm(q,SUB_DEN),ROUND_CEILING) for q in cv.values()),6))
 return {WEB:max(w,round(sum(x[-1] for x in cleaned[WEB]),6)),
         SUB:max(s,round(sum(x[-1] for x in cleaned[SUB]),6))}
