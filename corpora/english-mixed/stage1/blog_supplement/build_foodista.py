#!/usr/bin/env python3
"""Stage 1 Foodista original editorial posts. Extract owner article body from archive HTML."""
import argparse,collections,datetime as dt,gzip,hashlib,json,re
from pathlib import Path
from urllib.parse import urlsplit
from lxml import html
import zstandard as zstd
import unicodedata

TOKEN=re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*|\d+(?:[.,]\d+)*")
BLOG=re.compile(r"^/blog/(\d{4})/(\d\d)/(\d\d)/[-a-z0-9]+/?$")
SEED="interal-en-mixed-1.0/foodista/v1"
PIN="f84290688956bdb64c90e44636fda1c02f286849"
LICENSE="https://creativecommons.org/licenses/by/3.0/"
AUTHORS = {'Leah Rodrigues','Amy Jeanroy','Marissa Brassfield','Rosemina Nazarali','Anthony Adragna','Kelsey Ganes','Shoshanna Levy','Sheri Wetherell','Carly Foy','Becky Bracken','Jameson Fink','Sarah Chappell','Andie Mitchell','Warren Bobrow','Rachael Stuart','Nathanial Rawson','Barnaby Dorfman','Jennifer Landis','Noelle Twiggs'}
EXCLUDE=re.compile(r"(?i)\b(?:recipe (?:by|courtesy|from|adapted|reprinted|republished|provided|developed)|(?:reprinted|republished|reproduced|reposted|adapted|excerpted)\s+(?:from|with|by)|courtesy\s+of|permission\s+from|contributed\s+by|guest (?:post|blog)|brought to you by|paid placement|affiliate links|(?:sponsored|paid for) (?:post|by|content|feature)|buy (?:this )?(?:photo|image)|all rights reserved|text copyright|via (?:flickr|pinterest|instagram))\b")
REC=re.compile(r"(?im)^\W*(?:ingredients|instructions|preparation|directions|yield|recipe|cooking instructions|photo (?:credit|by)|image (?:credit|by))\W*(?::|$)|^\s*(?:\d+(?:[./]\d+)?\s+)?(?:cups?|ounces?|teaspoons?|tablespoons?|tsp|tbsp|grams?|lbs?)\s+(?:of\s+)?\w+")
ANN=re.compile(r"(?i)\b(?:click here (?:for|to)|get the (?:full|complete) (?:recipe|article)|read (?:the full|more at)|(?:full|complete) (?:article|story|recipe) (?:at|here)|watch the video below)\b|(?:giveaway|gift guide|news roundup|blogroll|food blog of the day)")
AUTO=re.compile(r"(?i)\b(?:ai.generated|generated (?:by|with) (?:chatgpt|an ai|artificial intelligence)|machine.translat|automatically translated|translation by)\b")
BLOCK=set("p div h1 h2 h3 h4 h5 h6 blockquote section ul ol li dl dt dd pre tr".split())
OMIT=set("script style nav aside form footer noscript figure figcaption img iframe embed svg".split())
def cleaned(e):
    def inner(t):
        tag=t.tag if isinstance(t.tag,str) else ''
        if not tag or tag in OMIT or re.search(r'(?:^| )(?:field-name-field-tags|comment|advertisement|related|social)(?:[ -]|$)', t.get('class') or ''): return ''
        if tag=='br': return '\n'
        r=(t.text or '')+''.join(inner(c)+(c.tail or '') for c in t)
        return '\n\n'+r+'\n\n' if tag in BLOCK else r
    x=unicodedata.normalize("NFC",inner(e).replace('\r',''))
    return '\n\n'.join(y for z in re.split(r'\n\s*\n',x) if (y:=re.sub(r'\s+',' ',z).strip()))
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('output',type=Path);cli.add_argument('inputs',type=Path,nargs='+');cli.add_argument('--metadata',type=Path,nargs='+',required=True);cli.add_argument('--target',type=int,default=950000);cli.add_argument('--author-cap',type=int,default=125000)
    arg=cli.parse_args(); stats=collections.Counter(); metas={}
    for p in arg.metadata:
        with gzip.open(p,'rt') as f:
            for l in f:
                r=json.loads(l);m=r.get('metadata') or {};u=urlsplit(m.get('url') or ''); mo=BLOG.fullmatch(u.path)
                if not mo or u.hostname not in ('foodista.com','www.foodista.com'): continue
                lines=r.get('text','').splitlines()[:3]
                if len(lines)<3 or not lines[1].startswith('By: ') or not lines[2].startswith('Published: '): continue
                title=lines[0].strip();author=lines[1][4:].strip(); date='-'.join(mo.groups())
                # Named staff/contributor sole article author. Raw body excludes comments by structure.
                if author not in AUTHORS or author not in (m.get('authors') or []) or LICENSE not in (m.get('license') or ''):continue
                try: parsed=dt.datetime.strptime(lines[2][11:].strip(),'%B %d, %Y').date().isoformat()
                except ValueError: continue
                if date!=parsed or date<'2009-01-01' or date>(r.get('created') or '')[:10]:continue
                metas[u.path.rstrip('/')]=(author,date,title)
    pool={}; ids=set()
    for p in arg.inputs:
      with gzip.open(p,'rt') as f:
        for l in f:
            r=json.loads(l);stats['scanned']+=1
            m=r.get('metadata') or {};u=urlsplit(m.get('url') or '')
            if u.hostname not in ('foodista.com','www.foodista.com') or u.path.rstrip('/') not in metas:
                stats['not_matching_blog_byline_license_date']+=1; continue
            author,date,title=metas[u.path.rstrip('/')]
            try:
                doc=html.fromstring(r['text'])
            except (ValueError,TypeError):
                stats['invalid_html']+=1;continue
            body=doc.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," field-name-body ")]')
            heading=doc.xpath('//h1[normalize-space(.)]')
            if len(body)!=1 or not heading:
                stats['no_unique_full_article_body']+=1;continue
            if re.sub(r'\s+',' ',heading[0].text_content()).strip().casefold()!=title.casefold():
                stats['target_title_mismatch']+=1;continue
            if body[0].xpath('.//blockquote|.//*[@itemprop="recipeIngredient"]|.//*[@itemprop="recipeInstructions"]|.//iframe|.//embed'):
                stats['reused_quotes_recipes_or_embeds']+=1;continue
            text=cleaned(body[0])
            if any(rx.search(title+'\n'+text) for rx in (EXCLUDE,REC,ANN,AUTO)):
                stats['third_party_recipe_ads_teaser_or_unsafe']+=1;continue
            count=sum(1 for _ in TOKEN.finditer(text))
            if not 125<=count<=3000 or len(re.split(r'\n\n',text))<2 or re.search(r'(?:\.\.\.|…)\s*$',text):
                stats['too_short_oversized_or_no_paragraphs']+=1;continue
            h=digest(text); url='https://www.foodista.com'+u.path.rstrip('/')
            if h in pool or url in ids:
                stats['duplicate_text_or_url']+=1;continue
            ids.add(url)
            a=dict(id='foodista:'+digest(url)[:24],text=text,source='Foodista',genre='blog',url=url,date=date,country=None,license='CC-BY-3.0',words=count,sha256=h,title=title,author=author,attribution=author+' / Foodista / '+url,license_url=LICENSE,source_snapshot=PIN,changes='Original editorial body extracted from archived HTML; excludes comments, navigation and media; paragraph breaks preserved.')
            stats['eligible_docs']+=1;stats['eligible_words']+=count;pool[h]=a
    totals=collections.Counter();chosen=[]
    for a in sorted(pool.values(),key=lambda d:digest(SEED+d['id'])):
        if totals[a['author']]+a['words']>arg.author_cap:
            stats['author_cap']+=1;continue
        if totals['ALL']>=arg.target: break
        if totals['ALL']+a['words']>arg.target:
            stats['too_large_for_tail']+=1;continue
        chosen.append(a);totals['ALL']+=a['words'];totals[a['author']]+=a['words']
    tmp=arg.output.with_suffix('.tmp')
    with tmp.open('wb') as f,zstd.ZstdCompressor(level=7,write_checksum=True).stream_writer(f,closefd=False) as out:
        for a in chosen:out.write((json.dumps(a,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    tmp.replace(arg.output)
    summary={'documents':len(chosen),'words':totals['ALL'],'authors':{k:v for k,v in sorted(totals.items()) if k!='ALL'},'stats':dict(stats)}
    arg.output.with_suffix('.stats.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
