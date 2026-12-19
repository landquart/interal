from clean import *
import subprocess
def check(text):
 r=dict(text=text,language_score=.999,hash='test')
 status,rm=clean(r)
 return status,r['text']
s='En el barrio de San José los vecinos crearon una biblioteca pública para los niños y los jóvenes de la ciudad.'
assert check('Utilizamos cookies propias y de terceros.\n'+s)[1]==s
assert check(s+'\n'+s)[1]==s
assert check('Este artículo ha sido traducido automáticamente.')[0]=='machine'
assert check('This is a book about the culture of the English speaking world. '*10)[0]=='foreign'
assert check('Este es un mensaje en español para todos los usuarios que desean recibir noticias.')[0]=='keep'
def encoded(words):
 v=' '.join(map(str,words));return hashlib.sha256(v.encode()).hexdigest()+' '+v
a=list(range(100));d=[a,a,a[:40]+[999]+a[41:],a[:80],list(range(500,600)),a[:45]+list(range(300,355))]
r=subprocess.check_output(['./near'],input=('\n'.join(map(encoded,d))+'\n').encode()).decode().splitlines()
assert {int(x.split()[0]) for x in r}=={1,2,3},r
assert all(x.split()[2]=='0' for x in r)
print('OK')
