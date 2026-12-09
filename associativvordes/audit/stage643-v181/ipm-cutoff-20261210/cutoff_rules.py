import re, unicodedata, hashlib, json
SPECS={
'en':('en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json','d129-exact-ukwac-and-fanac-rank-proof-20261209/ukwac-receipt.json',1774340186,10938989,2128165157,'fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb'),
'de':('de/sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json','d130-exact-dewac-and-ruwac-replays-20261209/dewac-receipt.json',1146309487,14793403,1627169557,'0c18eca29f31c1999fbfb84995ae32c925bc26b064862c79242b779791780a3d')}
BASE='f0fd132354796149ab260bcfb00cfd02920aa0d7c036912eb551e2ac023a041f'
P=' \t\n\r.,;:!?()[]{}<>"«»`'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def normal(w):
 x=w.lower()
 return (x if x.isascii() else unicodedata.normalize('NFKC',x)).strip().strip(P)
def broad(w):
 x=normal(w).casefold()
 return x if x.isascii() else ''.join(c for c in unicodedata.normalize('NFD',x) if unicodedata.category(c)!='Mn')
def eligible(l,x):
 if not re.fullmatch('[a-z]+' if l=='en' else '[a-zäöüß]+',x):return False
 if l=='en':return (len(x)>1 or x in {'a','i'}) and len(x)<=36 and not re.search(r'([aeiouy])\1\1|^www|xxx|n\'t$',x)
 return 1<len(x)<=42 and not re.search(r'([aeiouäöüh])\1\1|^www',x) and (not x.startswith('ü') or x.startswith(('üb','üpp')))
