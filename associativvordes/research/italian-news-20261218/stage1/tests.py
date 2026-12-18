import os,subprocess,sys,orjson
from pathlib import Path
import prep
def test(s,id='I:test:0'):
 a,b=prep.process({'id':id,'words':0,'text':s})
 return orjson.loads(a)[1],b
assert test('Il prezzo è 10 euro.')[1]!=test('Il prezzo è 15 euro.')[1]
assert test("L'Italia è qui.")[0]=='L’Italia è qui.'
assert test("No, mi tengo Fabio - sentenzia Carrera -.")[0]
assert test("Su Twitter la Cgil tiene il punto.",'L:0')[0]
assert test('Questo articolo non è più commentabile. Abbonati al Post per commentare le altre notizie.')[0]==''
assert test('Ho letto un libro. This is a sentence written entirely in English and it does not contain any other language.')[0]=='Ho letto un libro.'
assert test('Prima. <br>  https://example.org  Dopo.')[0]=='Prima. Dopo.'
assert test('È andato a scuola. .single-post-new article figure #gallery-5 img{border:2px solid #cfcfcf}')[0]=='È andato a scuola.'
assert test('La casa è qui.  Il giorno dopo.')[0]=='La casa è qui. Il giorno dopo.'
assert test('La pubblicità è al centro del dibattito.')[0].endswith('dibattito.')
assert test('La città è bella.')[0]==test('La citta\u0300 è bella.')[0]
assert test('La casa è in via Roma.')[0]
s=' '.join('word'+str(i) for i in range(24))
r=subprocess.run([prep.work/'repeats.bin'],input=(s+'\n'+s+'\nnew '+s+' end\n'+' '.join(s.split()[:-1])+'\n').encode(),capture_output=True,check=True)
assert r.stdout.splitlines()==[b'1 0 24 0 0 exact',b'2 1 25 0 0 span'],r.stdout
print('OK')
