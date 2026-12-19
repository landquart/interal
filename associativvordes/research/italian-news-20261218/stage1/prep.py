import os,re,sys,html,orjson as js,hashlib,fasttext,pycld2,unicodedata as ud,ftfy,collections,multiprocessing as mp,itertools
from pathlib import Path
src,work=map(Path,sys.argv[1:])
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(src/'corpus.jsonl')=='4166a059aaa1e15dac6a11327381143d496f5c35f6484fa4432eac8114b626c3'
assert sha(work/'lid.176.bin')=='7e69ec5451bc261cc7844e49e4792a85d7f09c06789ec800fc4a44aec362764e'
ft=fasttext.load_model(str(work/'lid.176.bin')).f
word=re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*")
breaks=re.compile(r'(?<=[.!?])\s+(?=[A-ZÀ-Ö«“"¿¡А-Я])|[\r\n]+')
bad=re.compile(r'[ÃÂ]|â€|ðŸ|[\x80-\x9f]|ï»¿|Ãƒ')
controls=re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff\u00ad]')
entities=re.compile(r'&(?:#[xX]?[0-9a-fA-F]+|[a-zA-Z]{2,16});')
tags=re.compile(r'<!--.*?-->|</?[a-zA-Z][\w:-]*(?:\s+[^<>]{0,800})?/?>|\[/?(?:caption|embed|gallery|youtube|video|social|wpvideo|audio|iframe)\b[^\]]{0,500}\]',re.I|re.S)
urls=re.compile(r"(?i)(?:\bhttps?://|\bwww\.|\bpic\.twitter\.com/|\bt\.co/)[^\s<>\"«»]+|[\w.+-]+@[\w.-]+\.[a-z]{2,15}\b")
glue=re.compile(r"\b(dell|dall|nell|sull|all|quell|quest|un|l|d|c|s|gl|anch|cos|com) *['’] +(?=[aeiouàèéìòù])",re.I)
dash=str.maketrans({'‐':'-','‑':'-','ʼ':'’','＇':"'",'\u00a0':' ','\u202f':' '})
apost=re.compile(r"(?<=[^\W\d_])['‘´`](?=[^\W\d_])")
scripts=re.compile(r"""var windowWidth\s*=\s*window\.innerWidth.{0,900}?['"]none['"];?\s*\}|\(function\s*\(d,\s*s,\s*id\).{0,900}?facebook-jssdk.{1,4};?|!function\(\)\{.{0,800}?datawrapper-height.{0,700}?\}\(\);|(?:#gallery-\d+|\.split-gal-el)[^{}\n]{0,80}\{[^{}]{0,350}\}|<(script|style)\b[^>]*>.*?</\1>""",re.S|re.I)
ad=re.compile(r"""Sei in cerca dei biglietti per QUESTO O ALTRI CONCERTI\?.{0,400}?\(offerta valida[^)]*\)|CLICCA QUI PER APPROFITTARE SUBITO DELLA PROMOZIONE(?: \(offerta valida[^)]*\))?|(?:Questo articolo non è più commentabile\.\s*)?Abbonati al Post per commentare le altre notizie\.?|(?:[^.!?\n]{0,95})?fa parte dei contenuti visibili agli abbonati del Post\. Se lo sei puoi accedere, se non lo sei puoi esserlo\.?|Se lo sei puoi accedere, se non lo sei puoi esserlo\.""")
nav=re.compile(r'\bContinua a leggere su (?:Fanpage\.it|[\w.-]{2,36})\s*|\bLeggi anche\s*[:–-]?\s*|Condividi su Facebook Condividi su Google\+ Tweetalo!|CLICCA QUI PER VOTARE|^\s*(?:Clicca qui|Pubblicità|Riproduzione riservata|Tutti i diritti riservati|Condividi su Facebook)[.! ]*$',re.I)
junk=re.compile(r'document\.(?:getElementById|createElement|write\()|window\.(?:innerWidth|_fpcmp|addEventListener)|googletag\.|datawrapper-height|\.push\(function|\.getElementsByTagName\(|\bfunction\s*\([^)]{0,60}\)\s*\{|\b(?:margin-left|font-size|text-align|background-color):|facebook-jssdk')
extra=re.compile(r"""(?:\{\s*)?var windowWidth\s*=.{0,150}?var isMobile.{0,1800}?embed\.parentElement\.querySelector\('script'\)\.remove\(\);\s*\}\)|(?:var windowWidth\s*=.{0,800}?|\}\);\s*\}\);\s*)(?:[^\n]{0,40}\n\s*){0,6}\d+\s+CONDIVISIONI\s+commenta\s+condividi\s+chiudi|(?:\n\s*[^\n]{0,35})?\s*\d+\s+CONDIVISIONI\s+commenta\s+condividi\s+chiudi|var codicePublisher\s*=.{0,700}?\*/(?: scarica)?|trends\.embed\.renderExploreWidget\(.{0,2500}?\);|(?:\.single-post-new article figure )?#gallery-\d+[^{}\n]{0,80}\{[^{}]{0,350}\}?|#(?:artista|titolo) #[^{}]{1,60}\{[^{}]{1,120}\}""",re.S)
italian=re.compile(r"\b(?:della|delle|degli|dello|nella|nelle|dal|dalla|anche|dopo|sono|hanno|alla|gli|anni|sulla|fra|perché|è|questo|mentre|secondo|oggi|sostiene)\b",re.I)
residue=re.compile(r"""\.single-post-new article figure|#gallery-\d+\s+img\s*\{[^}]{0,150}\}|new TradingView\.widget\(\{.{0,1500}?\}\);|^\s*Abbonati al giornale online[!. ]*$""",re.S)
num=re.compile(r"\d+(?:[.,:/-]\d+)*")
def comparison(t):
 # Keep numbers in the identity of their adjacent word without adding them to word counts.
 if not any(x.isdecimal() for x in t):return [a.lower().replace("'",'’') for a in word.findall(t)]
 prev=0;words=[]
 for m in word.finditer(t):
  prefix=''.join('#'+x for x in num.findall(t,prev,m.start()))
  words.append(prefix+m[0].lower().replace("'",'’'))
  prev=m.end()
 if words:words[-1]+=''.join('#'+x for x in num.findall(t,prev))
 return words
def language(s):
 v=ft.predict(s+'\n',2,0.,'strict')
 return (v[0][1][9:],round(v[0][0],5)) if v else ('und',0.)
embedded=re.compile(r"""if\s*\(!window\.setAttributes[^{}]*\{.{0,700}?return tag;\s*\}\s*\}\s*window\._fpcmp\.push\(function \(gdpr\)\s*|!function\(d,s,id\).{0,500}?twitter-wjs.\);|!function\(\)\{.{0,220}?datawrapper-height.{0,440}?(?:\}\(\);?|for\(var r=0;r\s*$)""",re.S)
remnants=re.compile(r"(?i)#gallery-\d+\s+img\s*\{border:2px(?:\s*solid\s*#cfcfcf\}?)?|https?://|www\.")
calls=re.compile(r"""(?i)\(clicca qui[^()\n]{0,80}\)|(?:per (?:saperne di più|ulteriori informazioni|proseguire l’articolo) )?clicca qui(?: per (?:la soluzione|saperne di più|ulteriori informazioni|acquistare i biglietti[^.?!\n]{0,100}))?|leggi tutto\s*[.…]+\s*$|scopri di più (?:leggendo il resto [^!\n]{1,40}|su Amazon Prime Student)!|iscriviti alla newsletter per ricevere altre informazioni sugli omaggi|manda email con gmail condividi su reddit""")
def process(r):
 key=r['id']; raw=r['text'];i=0;parts=[];flags=[];drop=[];review=[]
 for a,b,other in r.get('exclude',[]):
  parts.append(raw[i:a]);i=b
 parts.append(raw[i:]);s='\n'.join(parts)
 def sub(p,to,name):
  nonlocal s
  s,n=p.subn(to,s)
  if n:flags.append([name,n])
 if 'window.setAttributes =' in raw or '!function' in raw:sub(embedded,' ','embedded_code')
 if '&' in s:
  for _ in range(10):
   old=s;sub(entities,lambda m:html.unescape(m[0]),'entity')
   if old==s:break
 if bad.search(s):
  x=ftfy.fix_encoding(s)
  if x!=s:flags.append(['encoding',1]);s=x
 sub(controls,'','control')
 x=ud.normalize('NFC',s.translate(dash))
 if x!=s:flags.append(['unicode',1]);s=x
 if any(c in s for c in ('{','<','facebook-jssdk','windowWidth','CONDIVISIONI','var codicePublisher','#gallery-')):
  sub(extra,' ','widget')
  sub(scripts,' ','script')
 if any(c in s for c in ('#gallery-','.single-post-new','TradingView.widget','Abbonati al giornale')):sub(residue,' ','template')
 if '<' in s or '[' in s:sub(tags,' ','tag')
 if 'CLICCA' in s or 'abbonati del Post' in s or 'Abbonati al Post' in s or 'ALTRI CONCERTI' in s:sub(ad,' ','promotion')
 if any(c in s.lower() for c in ('leggi anche','continua a leggere','condividi','pubblicità','clicca qui','riservat')):sub(nav,' ','navigation')
 if any(c in s.lower() for c in ('http','www.','@','t.co/','pic.twitter')):sub(urls,' ','url')
 if any(c in s for c in ("'",'’','‘','´',chr(96))):
  sub(apost,'’','apostrophe')
  if "' " in s or "’ " in s:sub(glue,r'\1’','elision')
 if 'www.' in s.lower() or 'http' in s.lower() or '#gallery-' in s:sub(remnants,' ','template_fragment')
 if any(c in s.lower() for c in ('clicca qui','leggi tutto','scopri di più','iscriviti alla newsletter','condividi su reddit')):sub(calls,' ','call_to_action')
 s=s.strip()
 result=[];labels=collections.Counter()
 for j,part in enumerate(breaks.split(s)):
  t=' '.join(part.split())
  if not t:continue
  if junk.search(t):drop.append([j,'code',t]);continue
  if '�' in t:drop.append([j,'broken_unicode',t]);continue
  lang,conf=language(t);labels[lang]+=1
  if lang!='it':
   n=len(word.findall(t))
   if n>=3 and conf>=.40:
    try: reliable,_,votes=pycld2.detect(t,isPlainText=True)
    except pycld2.error:reliable=False
    if n>=7 and not italian.search(t) and not (key.startswith('L:') and n<12) and ((reliable and votes[0][1]==lang and votes[0][2]>=75 and conf>=.82) or (n>=10 and conf>=.98)):
     drop.append([j,lang,conf,t]);continue
    review.append([j,lang,conf])
  result.append(t)
 t=' '.join(result)
 toks=comparison(t)
 audit=[flags,drop,review]
 return js.dumps([key,t,r['words'],audit,labels]),' '.join(toks).encode()
def batch(idx):
 f=work/f'p{idx:03}';tmp=f.with_suffix('.tmp')
 if f.exists() and f.with_suffix('.words').exists() and f.with_suffix('.ok').exists() and f.with_suffix('.ok').read_text()==runkey:return
 with open(src/'corpus.jsonl','rb') as raw,open(tmp,'wb') as out,open(f.with_suffix('.words'),'wb') as words:
  raw.seek(cuts[idx])
  while raw.tell()<cuts[idx+1]:
   a,b=process(js.loads(raw.readline()))
   out.write(a+b'\n');words.write(b+b'\n')
 tmp.rename(f)
 f.with_suffix(".ok").write_text(runkey)
runkey=sha(__file__)
size=(src/'corpus.jsonl').stat().st_size
cuts=[0]
with open(src/'corpus.jsonl','rb') as raw:
 for j in range(1,48):
  raw.seek(size*j//48);raw.readline();cuts.append(raw.tell())
cuts.append(size)
if __name__=='__main__':
 with mp.get_context('fork').Pool(7) as pool:
  for j,_ in enumerate(pool.imap_unordered(batch,range(48))):print(j+1,flush=True)
