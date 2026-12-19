from common import *
import unicodedata as ud,pycld2 as cld,multiprocessing as mp
freq={bytes.fromhex(k):v for k,v in json.load(open('frequent.json')).items()}
word=re.compile(r'[^\W\d_]+')
boiler=re.compile(r'\b(?:utiliza(?:mos)? cookies|usamos cookies|uso de cookies|aceptar (?:las |todas las )?cookies|cookies (?:propias|de terceros)|política de cookies|si continúas navegando|este sitio (?:web )?usa cookies|todos los derechos reservados|suscríbete a (?:nuestro|nuestra)|debes (?:iniciar sesión|estar registrado)|inicia sesión para|campos obligatorios están marcados|tu dirección de correo electrónico no será publicada|habilit[ae] (?:el )?javascript|compartir en facebook|publicado por .{1,40} en \d+:\d+|pulsa aquí para compartir|haz clic para compartir)\b',re.I)
nav=re.compile(r'^(?:saltar al contenido|iniciar sesión|menú principal|deja (?:tu|un) comentario|entradas (?:recientes|antiguas)|siguiente|anterior|leer más|ver más|publicidad|volver arriba|cerrar sesión|aceptar|compartir|síguenos|comentarios cerrados|política de privacidad|aviso legal)[ .:…»]*$',re.I)
url=re.compile(r'(?i)\b(?:https?://|www\.)[^\s<>]+|[\w.+-]+@[\w.-]+\.\w{2,}')
bad=re.compile(r'[\x00-\x08\x0b-\x1f\x7f-\x9f\u200b\ufeff\u00ad]')
spam=re.compile(r'(?i)\b(?:comprar (?:viagra|cialis)|casino online|sin receta|apuestas online|préstamos rápidos|tragamonedas gratis)\b')
machine=re.compile(r'(?i)(?:esta (?:página|entrada|traducción) (?:ha sido|fue) traducida automáticamente|este (?:artículo|texto) (?:ha sido|fue) traducido automáticamente|traducción automática (?:de|por) google)')
def language(s):
 try:
  reliable,_,a=cld.detect(s,isPlainText=True)
  return (a[0][1],a[0][2]) if reliable else ('un',0)
 except cld.error:return ('un',0)
def clean(r):
 s=r['text'];removed=C();seen=set();lines=[]
 if machine.search(s):return 'machine',{}
 for idx,line in enumerate(s.splitlines()):
  x=ud.normalize('NFC',bad.sub('',line)).strip()
  if not x:continue
  reason=None
  if nav.fullmatch(x) or (len(x)<=650 and boiler.search(x)):reason='template'
  elif len(x)>=60 and x in seen:reason='internal_repeat'
  elif 20<=len(line)<=1800 and freq.get(key(line),0)>=5 and (len(x)>=100 or freq[key(line)]>=15):reason='shared_line'
  elif x.count('�')>=2 or x.count('Ã')>=4:reason='encoding'
  elif len(x)>35 and (x.count('|')>=5 or x.count('://')>=4 or x.count('{')>=4 or x.count('>')>=7):reason='markup'
  if reason:removed[reason]+=1;continue
  seen.add(x)
  if '@' in x or '://' in x or 'www.' in x:
   x,count=url.subn(' ',x);removed['url_email']+=count
  if x.strip():lines.append(x.strip())
 text='\n'.join(lines)
 if not text:return 'empty',removed
 if len(spam.findall(text))>=4:return 'spam',removed
 lang,p=language(text)
 if lang not in ('es','un') and p>=80:return 'foreign',removed
 if p<94 and len(lines)>1:
  kept=[]
  for x in lines:
   if len(x)>=100:
    l,q=language(x)
    if l not in ('es','un') and q>=90:removed['foreign_line']+=1;continue
   kept.append(x)
  text='\n'.join(kept);lang,p=language(text)
  if lang not in ('es','un') and p>=60:return 'foreign',removed
 words=word.findall(text);n=len(words)
 if not n:return 'empty',removed
 if sum(map(len,words))<len(text)*0.43:return 'noise',removed
 if n>=80 and len(set(w.lower() for w in words))<min(60,n*0.16):return 'repetitive',removed
 if lang!='es' and (lang!='un' or r['language_score']<.90 or n<10 or not set(text.lower().split()).intersection('el la los las del para con que una en por se como más es un al tiene está pero desde hay también sobre sus este esta son'.split())):return 'uncertain',removed
 r.update(text=text,words=n,raw_hash=r['hash'],hash=hashlib.sha256(text.encode()).hexdigest(),cld=[lang,p])
 return 'keep',removed
def worker(args):
 i,prefix=args;tot=C();changes=C();before=after=0
 inp=f'pilot{i}.zst' if prefix=='pilot' else f'split{i}.zst'
 forname=prefix+str(i)
 with writer(forname+'.tmp') as out,writer(forname+'.audit.tmp') as log:
  for r in read(inp):
   w=r['words'];before+=w;status,rm=clean(r);tot[status]+=1;changes.update(rm)
   if status=='keep':put(out,r);after+=r['words']
   put(log,[r['id'],status,w,r['words'] if status=='keep' else 0,rm])
 os.replace(forname+'.tmp',forname+'.clean.zst');os.replace(forname+'.audit.tmp',forname+'.audit.zst')
 print(forname,before,after,tot,changes,flush=True)
if __name__=='__main__':
 with mp.Pool(6) as pool:pool.map(worker,[(i,sys.argv[1]) for i in ([1,2] if sys.argv[1]=='pilot' else [f'{p}_{j}' for p in (1,2) for j in range(3)])])
