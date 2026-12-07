from urllib.parse import quote
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,hashlib
v=lambda w:'https://lexicography.online/etymology/vasmer/'+quote(w[0])+'/'+quote(w)
sources={
 'royal-ru':v('рояль'),'royal-fr':'https://www.dictionnaire-academie.fr/article/A9R3132-B',
 'manual-en':'https://ahdictionary.com/word/search.html?q=manual',
 'procedure-fr':'https://www.dictionnaire-academie.fr/article/A9P4389',
 'procede-fr':'https://www.dictionnaire-academie.fr/article/A9P4387?history=0',
 'contest-ru':v('конкурс'),'motif-ru':v('мотив'),'motif-fr':'https://www.dictionnaire-academie.fr/article/A9M2924',
 'static-ru':'https://ru.wikisource.org/wiki/'+quote('ТСД2/Статика'),
 'static-gr':'https://www.greek-language.gr/greekLang/modern_greek/tools/lexica/triantafyllides/search.html?lq='+quote('στατική'),
 'state-ru':v('штат'),'course-ru':v('курс'),'composer-ru':v('композитор')}
out=Path(__file__).parent/'ru-raw';out.mkdir(exist_ok=True)
def fetch(a):
 k,u=a;p=out/(k+'.html')
 r=subprocess.run(['curl','-fLsS','--max-time','13','-A','Mozilla/5.0',u,'-o',str(p)],stderr=subprocess.PIPE)
 print(k,u,hashlib.sha256(p.read_bytes()).hexdigest() if r.returncode==0 else r.stderr.decode(),flush=True)
with ThreadPoolExecutor(max_workers=8) as ex: list(ex.map(fetch,sources.items()))
