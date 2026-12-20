#!/usr/bin/env python3
"""Source adapters for English corpus Stage 1. No linguistic annotation."""
import argparse, bz2, collections, datetime as dt, hashlib, heapq, io, json, os, re, unicodedata
from pathlib import Path
from urllib.parse import quote, urlsplit
import xml.etree.ElementTree as ET
import zstandard as zstd

TOKEN=re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*|\d+(?:[.,]\d+)*")
SEED='interal-en-mixed-1.0/wiki-news/v1'
SPACE=re.compile(r'[\t\u00a0 ]+')
def norm(s): return re.sub(r'\n{3,}', '\n\n', '\n'.join(SPACE.sub(' ',x).strip() for x in unicodedata.normalize("NFC",s.replace('\r\n','\n').replace('\r','\n')).split('\n'))).strip()
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def rec(text,source,genre,id,url,license,date=None,title=None,attribution=None,**kwargs):
    text=norm(text)
    return dict(id=id,text=text,source=source,genre=genre,url=url,date=date,country=None,license=license,words=sum(1 for _ in TOKEN.finditer(text)),sha256=sha(text),title=title,attribution=attribution,**kwargs)

def wiki_documents(input,stats):
    import pyarrow.parquet as pq
    for b in pq.ParquetFile(input).iter_batches(batch_size=512,columns=['id','url','title','text']):
        for a in b.to_pylist():
            if int(sha(SEED+'/gate/'+a['id'])[:8],16)%12:
                stats['not_in_hash_sample']+=1; continue
            t=a['title']
            if re.match(r'^(list of|lists of|index of|outline of|glossary of|timeline of|comparison of|disambiguation of)\b',t,re.I) or t.endswith('(disambiguation)') or re.match(r'^\d{1,4}$',t):
                stats['list_or_meta']+=1; continue
            url=a['url']; id='enwiki:'+a['id']
            row=rec(a['text'],'Wikipedia','encyclopedia',id,url,'CC-BY-SA-4.0',title=t,attribution=url+' (English Wikipedia contributors; page history)',snapshot_date='2023-11-01',license_url='https://creativecommons.org/licenses/by-sa/4.0/',source_shard=input.name,changes='Wikimedia plain-text extraction, whitespace normalized.')
            if row['words']<200 or row['words']>12000:
                stats['too_short_or_oversized']+=1; continue
            if row['words'] < len(row['text'])/11:
                stats['non_prose_density']+=1; continue
            if re.match(r'^(?:the following|this is a list of)\b',row['text'],re.I) or re.search(r'may refer to:\s*\n',row['text'][:250],re.I):
                stats['list_or_meta']+=1; continue
            yield row

def dateparse(w):
    from datetime import date
    for fmt in ('%B %d, %Y','%d %B %Y','%Y-%m-%d','%B %d %Y','%b %d, %Y'):
        try: return dt.datetime.strptime(w.strip(),fmt).date()
        except ValueError: pass

def wikinews_documents(input,stats):
    import mwparserfromhell as mw
    from mwparserfromhell.nodes import Template, Tag, Wikilink, ExternalLink, Comment
    with bz2.open(input) as stream:
      for _,p in ET.iterparse(stream,events=('end',)):
        if not p.tag.endswith('}page'): continue
        try:
            if p.findtext('{*}ns')!='0' or p.find('{*}redirect') is not None:
                stats['not_article_or_redirect']+=1; continue
            rev=p.find('{*}revision'); w=p.findtext('{*}revision/{*}text') or ''; title=p.findtext('{*}title')
            published=re.search(r'\{\{\s*(?:publish|archived-cc-2\.5|archived-cc-by-4\.0)\b|\[\[Category:published[|\]]',w,re.I)
            if not published:
                stats['not_marked_published']+=1; continue
            if re.search(r'\{\{\s*(?:translated|translation|translated article|notice-copyright|copyright violation|copyvio|non-free|prepublish)\b|automatically translated|machine.translat',w,re.I):
                stats['translation_or_copyright_marker']+=1; continue
            m=re.search(r'\{\{\s*date\s*\|\s*([^|}\n]+)',w,re.I)
            date=dateparse(m[1]) if m else None
            if not date or date<=dt.date(2005,9,25) or date==dt.date(2024,12,16):
                stats['license_date_unknown_or_ambiguous']+=1; continue
            version='2.5' if date<dt.date(2024,12,16) else '4.0'
            oldid=rev.findtext('{*}id')
            url='https://en.wikinews.org/wiki/'+quote(title.replace(' ','_'))
            # Drop sections that contain citations, not body; preserve article headings and paragraphs.
            w=re.split(r'(?im)^\s*=+\s*(?:sources?|related news|related stories|external links|see also|sister links|references|notes and references)\s*=+\s*$',w,maxsplit=1)[0]
            tree=mw.parse(w)
            for n in list(tree.nodes):
                if isinstance(n,Template):
                    name=str(n.name).strip().lower()
                    if name in ('quote','blockquote','cquote','quotation','pull quote'):
                        value=next((str(a.value) for a in n.params if str(a.name).strip() in ('1','text','quote')),'')
                        tree.replace(n, '\n\n'+mw.parse(value).strip_code()+'\n\n')
                    else: tree.remove(n)
                elif isinstance(n,Wikilink) and re.match(r'^(?:category|image|file|wikt|commons):',str(n.title),re.I): tree.remove(n)
                elif isinstance(n,Tag) and str(n.tag).strip().lower() in ('ref','gallery','references','math','timeline','mapframe','table'): tree.remove(n)
                elif isinstance(n,Comment): tree.remove(n)
            text=tree.strip_code(normalize=True,collapse=False)
            text='\n'.join(re.sub(r'^([*#:;]+)\s*','',x) if x.lstrip().startswith(('*','#',':',';')) else x for x in text.splitlines())
            row=rec(text,'Wikinews','news','enwikinews:'+p.findtext('{*}id'),url,'CC-BY-'+version,date=date.isoformat(),title=title,attribution='Wikinews and its contributors; '+url+'?action=history',license_url='https://creativecommons.org/licenses/by/'+version+'/',revision_url='https://en.wikinews.org/?oldid='+oldid,author='Wikinews contributors',snapshot_date='2026-12-01',changes='News body extracted from wikitext; templates/citations/media stripped and whitespace normalized.')
            if row['words']<80 or row['words']>5000:
                stats['too_short_or_oversized']+=1; continue
            yield row
        finally: p.clear()

def write(path,rows):
    temp=path.with_suffix(path.suffix+'.tmp')
    with temp.open('wb') as f, zstd.ZstdCompressor(level=7,write_checksum=True).stream_writer(f,closefd=False) as out:
        for a in rows: out.write((json.dumps(a,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    os.replace(temp,path)
def select(rows,target):
    # All IDs are hashed independent of source ordering; retain 140% of estimated count at most,
    # then emit whole documents without crossing target. Final corpus assembler dedups across sources.
    kept=[]; total=0; seen=set()
    for a in rows:
        key=a['sha256']
        if key in seen: continue
        seen.add(key)
        priority=int(sha(SEED+a['id']),16)
        heapq.heappush(kept,(-priority,a['id'],a)); total+=a['words']
        while total-kept[0][2]['words']>=target:
            total-=heapq.heappop(kept)[2]['words']
    return [a for _,_,a in sorted(kept,key=lambda x:(-x[0],x[1]))]
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('kind',choices=['wiki','wikinews']); cli.add_argument('output',type=Path); cli.add_argument('inputs',type=Path,nargs='+'); cli.add_argument('--target',type=int,default=5_650_000)
    arg=cli.parse_args(); stats=collections.Counter(); fn=wiki_documents if arg.kind=='wiki' else wikinews_documents
    def rows():
        for p in arg.inputs:
            for a in fn(p,stats):
                stats['eligible_docs']+=1;stats['eligible_words']+=a['words'];yield a
    data=select(rows(),arg.target); write(arg.output,data)
    result={'docs':len(data),'words':sum(a['words'] for a in data),'stats':dict(stats),'inputs':list(map(str,arg.inputs))}
    arg.output.with_suffix('.stats.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
if __name__=='__main__':main()
