#!/usr/bin/env python3
import csv, re, hashlib, subprocess, json, os, time, urllib.request, concurrent.futures, collections
from pathlib import Path
import zstandard as zstd
p=Path(__file__).resolve().parent
W = re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*|\d+(?:[.,]\d+)*")
BASE='https://gutenberg.pglaf.org/cache/epub/'
CAT='https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv'
USER_AGENT='Interal corpus research / stage 1 (public domain texts from official bulk mirror)'
SHA=lambda t: hashlib.sha256(t).hexdigest()
SEED='Interal_EN_Mixed_1.0/fiction/v1'
wanted=5_650_000
LOCC={'PR','PS','PZ'}
NAMES={'Fiction','Short stories','Detective and mystery stories','Adventure stories','Science fiction','Spy stories','Ghost stories','Sea stories','Humorous stories','Love stories','Western stories'}
START=re.compile(r'(?im)^\s*\*\*\*\s*START OF (?:THIS|THE) PROJECT GUTENBERG EBOOK[^\n]*\n')
END=re.compile(r'(?im)^\s*\*\*\*\s*END OF (?:THIS|THE) PROJECT GUTENBERG EBOOK[^\n]*')
EXCL=re.compile(r'\b(?:complete works|collected works|anthology|collection of|selected works|illustrated edition|first series|second series|in \d+ volumes|part \d|vol(?:ume)?[. ]+\d)\b',re.I)
TRANS=re.compile(r'(?im)^\s*(?:translat(?:or|ion)|translated (?:by|from)|English version by|rendered into English)\b|\btranslated (?:by|from)\b')
PD=re.compile(r'copyright (?:notice|status|restrictions?)|copyrighted project gutenberg',re.I)
def norm(s): return re.sub(r'\W+',' ',s.split('\n')[0].casefold()).strip()
def fetch(r):
 k=r['Text#']; url=BASE+f'{k}/pg{k}.txt'; q=urllib.request.Request(url,headers={'User-Agent':USER_AGENT})
 raw=None
 for i in range(2):
  url=(('https://mirror.cs.odu.edu/gutenberg-epub/' if (int(k)+i)%2==0 else BASE)+f'{k}/pg{k}.txt'); q=urllib.request.Request(url,headers={'User-Agent':USER_AGENT})
  try:
   with urllib.request.urlopen(q,timeout=9) as f:raw=f.read(4_000_000)
   break
  except Exception as e:
   err=type(e).__name__+':'+str(e); time.sleep(2**i)
 if raw is None:return (k,None,'download:'+err)
 try:s=raw.decode('utf-8-sig').replace('\r\n','\n').replace('\r','\n')
 except UnicodeDecodeError:return(k,None,'not UTF-8')
 a=START.search(s); b=END.search(s)
 if not a or not b or a.end()>=b.start():return(k,None,'missing boundaries')
 h=s[:a.start()]; t=s[a.end():b.start()].strip()
 if not re.search(r'not protected by U\.S\. copyright law|for the use of anyone anywhere',s,re.I):return(k,None,'missing standard rights')
 if re.search(r'(?i)used with (?:the )?permission|copyrighted (?:work|eBook)|protected by copyright law',h):return(k,None,'rights exception')
 if TRANS.search(h+'\n'+t[:13000]):return(k,None,'translator present')
 if re.search(r'(?im)^\s*\[\s*transcrib(?:er|ers|\w+)\W+(?:note|notes)\s*[]:]',t):return(k,None,'explicit transcriber note')
 n=sum(1 for _ in W.finditer(t))
 if not 2000 <= n <= 145000:return(k,None,'document outside size bounds')
 return(k,dict(id='pg:'+k,text=t,source='Project Gutenberg',genre='fiction',url='https://www.gutenberg.org/ebooks/'+k,date=None,country=None,license='Public domain in the United States (original book text only)',words=n,sha256=SHA(t.encode()),title=r['Title'],author=r['Authors'],attribution=f'{r["Authors"]}; Project Gutenberg ebook {k}',original_payload_sha256=SHA(raw),catalog_issue_date=r['Issued'],source_download_url=url,catalog_subjects=r['Subjects']),None)
def main():
 with (p/'pg_catalog.csv').open(encoding='utf-8-sig',newline='') as f:
  rows=[]; excluded=collections.Counter()
  for r in csv.DictReader(f):
   if r['Type']!='Text' or r['Language']!='en' or not (set(r['LoCC'].split('; ')) & LOCC):excluded['not classified English literature text']+=1; continue
   if 'fiction' not in r['Subjects'].casefold() and not (set(r['Subjects'].split('; ')) & NAMES):excluded['no fiction subject']+=1; continue
   if not ('Category: Novels' in r['Bookshelves'] or 'Category: Short Stories' in r['Bookshelves'] or 'Category: Science Fiction' in r['Bookshelves'] or 'Category: Historical Novels' in r['Bookshelves']):excluded['no matching curated shelf']+=1;continue
   death=re.search(r',\s*\d{4}-(\d{4})$',r['Authors'])
   if not death or not 1900<=int(death[1])<=1955 or ';' in r['Authors'] or EXCL.search(r['Title']):excluded['unknown or out-of-period author; compilation; multiple contributors']+=1;continue
   if re.search(r'\b(?:translation|translated|adapted|retold|abridged|condensed)\b',r['Title']+' '+r['Subjects'],re.I):excluded['translation/adaptation suspect']+=1;continue
   rows.append(r)
 def order(r):return SHA((SEED+'\0'+r['Text#']).encode())
 rows.sort(key=order)
 # Keep equal opportunity for UK/US catalogs. LoCC does not establish nationality.
 groups=[[r for r in rows if g in r['LoCC'].split('; ')] for g in ('PR','PS','PZ')]
 seen_id=set();rows=[]
 while any(groups):
  for g in groups:
   if g:
    r=g.pop(0)
    if r['Text#'] not in seen_id:seen_id.add(r['Text#']);rows.append(r)
 journal=p/'gutenberg-progress.jsonl.zst'
 all_raw={}
 if journal.exists():
  try:
   with zstd.open(journal,mode='rt') as f:
    for line in f:
     item=json.loads(line);all_raw[item[0]]=item
  except zstd.ZstdError as e:raise SystemExit(f'Corrupt journal {journal}: {e}')
 h=set(); title_author=set(); authorcount=collections.Counter(); outputs=[]; count=0; downloaded=0
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
  for i in range(0,len(rows),18):
   batch=[r for r in rows[i:i+18] if r['Text#'] not in all_raw]
   for batch_row,result in zip(batch,pool.map(fetch,batch)):
    if result[2] and result[2].startswith('download:'): continue
    serial=(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n').encode()
    with journal.open('ab') as f:
     f.write(zstd.ZstdCompressor(level=7).compress(serial));f.flush();os.fsync(f.fileno())
    all_raw[batch_row['Text#']]=result
   for r in rows[i:i+18]:
    id_=r['Text#']; result=all_raw.get(id_)
    if result is None:excluded['network/download']+=1; continue
    _,d,e=result;downloaded+=1
    if e:excluded[e]+=1;continue
    key=(norm(d['title']),d['author'])
    if d['sha256'] in h or key in title_author:excluded['exact or same titled work duplicate']+=1;continue
    if authorcount[d['author']]+d['words']>180000:excluded['author word cap']+=1;continue
    h.add(d['sha256']);title_author.add(key);authorcount[d['author']]+=d['words'];outputs.append(d);count+=d['words']
   print(f'fiction scanned={i+len(rows[i:i+18])}/{len(rows)} docs={len(outputs)} words={count}',flush=True)
   if count>=wanted:break
 dst=p/'fiction.jsonl.zst'; tmp=dst.with_suffix('.tmp')
 with zstd.open(tmp,'wb',cctx=zstd.ZstdCompressor(level=12,write_checksum=True)) as f:
  for d in outputs:f.write((json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n').encode())
 tmp.replace(dst)
 report=dict(genre='fiction',catalog_url=CAT,catalog_sha256=SHA((p/'pg_catalog.csv').read_bytes()),doc_count=len(outputs),words=count,unique_authors=len(authorcount),author_word_max=max(authorcount.values(),default=0),exclusions=excluded,seed=SEED,orig_download_count=downloaded,artifact_sha256=SHA(dst.read_bytes()),artifact_bytes=dst.stat().st_size)
 (p/'fiction-stats.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__':main()
