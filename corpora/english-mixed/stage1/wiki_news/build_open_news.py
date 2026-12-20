#!/usr/bin/env python3
"""Open news publishers. Strict allowlist; not blanket licences for webscrapes."""
import argparse, collections, gzip, json, re, tarfile
from pathlib import Path
from urllib.parse import urlsplit
from build_wiki_news import rec, dateparse, write, select, sha

CC = 'https://creativecommons.org/licenses/'
NEWS = {
 '360info': ('360info', '360info.org', '4.0'),
 'globalvoices': ('Global Voices','globalvoices.org','3.0'),
 'balkandiskurs': ('Balkan Diskurs','balkandiskurs.com','3.0'),
 'oxpeckers': ('Oxpeckers','oxpeckers.org','4.0'),
}
translate=re.compile(r'(?im)^\W*(?:translation\s+(?:by|of)|translated\s+(?:by|from)|translator\s*[:–]|this (?:article|story|piece) (?:was |is )?(?:translated|republished|originally appeared|originally published)|this (?:article|story|piece) first appeared (?:in|on))\b')
foreign=re.compile(r'\btranslated (?:by |from (?:the )?)(?!into\b)|machine.translat|automatically translated|generated (?:by|with) (?:chatgpt|an ai|artificial intelligence)\b',re.I)
thirdparty=re.compile(r'(?im)(?:^|[–—(])\s*(?:©|copyright(?:\s+\d{4})?|source\s*:|by\s+)?\s*(?:Associated Press|The Associated Press|Reuters|Agence France.Presse|AFP|AP)\s*(?:[)—–:.\-]|$)|\b(?:The Associated Press|Reuters|Agence France.Presse|AFP)\s+(?:contributed|provided|produced)\b')
opinion=re.compile(r'(?i)^(opinion|op-ed|viewpoint|editorial|column|letter (?:to the editor|from)|blog roundup)\s*[:–—]')
def from_pile(p,key,stats):
    source,host,v=NEWS[key]
    with gzip.open(p,'rt') as f:
        for line in f:
            a=json.loads(line); stats['scanned']+=1
            m=a.get('metadata') or {}; url=m.get('url') or ''
            u=urlsplit(url)
            if u.scheme!='https' or (u.hostname or '').removeprefix('www.')!=host or (key=='balkandiskurs' and not u.path.startswith('/en/')):
                stats['not_licensed_publisher_host_or_nonenglish']+=1; continue
            if len(a.get('text',''))<100:
                stats['missing_text']+=1; continue
            mlic=m.get('license') or ''
            if not re.search(r'creativecommons\.org/licenses/by(?:-sa)?/',mlic) or not m.get('author'):
                stats['missing_attribution_or_incompatible_license']+=1; continue
            lines=a['text'].splitlines(); title=lines.pop(0).strip()
            by=m['author'].strip()
            if lines and lines[0].strip()==by: lines.pop(0)
            rawdate=(a.get('created') or '').strip()
            if lines and rawdate and lines[0].strip()==rawdate: lines.pop(0)
            date=dateparse(re.sub(r'^Published on ','',rawdate))
            if not date:
                datepath=re.match(r'^/(?:en/)?(\d{4})/(\d{1,2})/(\d{1,2})/',u.path)
                if datepath: date=dateparse('-'.join(datepath.groups()))
            if not date and key=='oxpeckers':
                mp=re.match(r'^/(\d{4})/(\d{1,2})/',u.path)
                if mp and int(mp[1])>=2014: date=dateparse(rawdate+' '+mp[1])
                else: stats['old_or_unknown_date']+=1; continue
            elif not date or date.year<2014:
                stats['old_or_unknown_date']+=1; continue
            text='\n'.join(lines)
            if translate.search(text) or foreign.search(text) or thirdparty.search(text):
                stats['translation_syndication_or_third_party_marker']+=1; continue
            if opinion.search(title) or u.path.startswith(('/special-report-','/special-report/')) or re.search(r'/((?:about|author|partners|topics|resources|category|podcasts?|guides|page|opinion|editorials?|letters|tag|events|press-releases)/|(?:opinion|blog-roundup)[-/])',u.path,re.I):
                stats['non_news']+=1; continue
            if re.search(r'\b(?:all rights reserved|republished (?:with|by)|used with permission)\b',text,re.I):
                stats['copyright_exception_marker']+=1; continue
            lid='by-sa' if key=='oxpeckers' else 'by'
            row=rec(text,source,'news','common-pile:'+key+':'+str(a['id']),url,'CC-'+lid.upper()+'-'+v,date.isoformat() if date else None,title,by+' / '+source+' / '+url,author=by,publisher_license_url=CC+lid+'/'+v+'/',snapshot_id='common-pile/news@13e76bdc8d49ed14d710fac7e3b61186cf74c8d3',changes='Common Pile HTML extraction; title/byline/date as metadata; whitespace normalized.')
            if not 200<=row['words']<=4500 or len(row['text'])/row['words']>10 or '\n' not in row['text']:
                stats['bad_length_or_nonprose']+=1;continue
            if key=='360info':
                bins={'AU':{'Reece Hooker','Lachlan Guselli','Sam Hendricks','Suzannah Lyons','Chris Bartlett','Grace Jennings-Edquist','Emma Shortis'},'IN':{'Bharat Bhushan','Piya Srinivasan','Samrat Choudhury'}}
                authors={x.strip() for x in by.split(',')}
                matched=[country for country,names in bins.items() if authors and authors<=names]
                if len(matched)==1:
                    row['country']=matched[0]
                    row['country_basis']='Original byline; publisher-documented local staff bureau or author affiliation (not story location or proof of native dialect).'
                    row['country_basis_url']='https://360info.org/about-us/our-team/' if by!='Emma Shortis' else 'https://360info.org/2021-was-a-critical-year-for-climate-2022-will-be-even-bigger/'
            if key=='oxpeckers':
                countries={'Fiona Macleod':('ZA','Founding editor and South Africa based publisher'), 'Oscar Nkala':('ZW','Publisher editorial biography identifies Zimbabwean journalist; original sole byline'), 'Estacio Valoi':('MZ','Publisher editorial biography identifies Mozambique correspondent; original sole byline'), 'Estácio Valói':('MZ','Publisher editorial biography identifies Mozambique correspondent; original sole byline')}
                if by in countries:
                    row['country'],row['country_basis']=countries[by]
                    row['country_basis_url']='https://oxpeckers.org/about/'
            yield row

def from_voa(p,stats):
    # The VOA conditions exclude all third-party copy. Do not select by hostname alone.
    with tarfile.open(p,'r|gz') as tar:
        for member in tar:
            if not member.isfile() or not member.name.endswith('.json') or '/article/' not in member.name or member.size>500000: continue
            a=json.load(tar.extractfile(member)); stats['scanned']+=1
            url=a.get('url') or ''; u=urlsplit(url)
            if (u.hostname or '').removeprefix('www.')!='voanews.com' or a.get('content_type')!='article' or a.get('site_language')!='eng' or a.get('predicted_language')!='eng':
                stats['not_main_news']+=1;continue
            by=a.get('author') or a.get('authors') or a.get('byline') or ''
            if isinstance(by,list) and all(isinstance(x,str) for x in by): by=', '.join(by)
            if not isinstance(by,str) or not re.fullmatch(r'(?:Voice of America|VOA(?: News)?)(?:\s+Staff)?',by.strip(),re.I):
                stats['no_explicit_voa_only_byline']+=1;continue
            date=str(a.get('publication_date') or a.get('date_published') or a.get('date') or a.get('time_published') or '')[:10]
            if not re.fullmatch(r'20(?:1[4-9]|2[0-6])-\d\d-\d\d',date):
                stats['old_or_unknown_date']+=1;continue
            body=a.get('paragraphs')
            if not isinstance(body,list) or not all(isinstance(x,str) for x in body) or len(body)<2:
                stats['not_paragraph_article']+=1;continue
            text='\n\n'.join(body)
            if thirdparty.search(text) or translate.search(text) or foreign.search(text) or re.search(r'(?:\bVOA affiliate\b|\b(?:AP|Reuters|AFP) copyright\b|\ball rights reserved\b|\b(?:©|copyright)\b)',text,re.I):
                stats['translation_syndication_or_third_party_marker']+=1;continue
            title=a.get('title') or ''
            if opinion.search(title):
                stats['non_news']+=1;continue
            row=rec(text,'Voice of America','news','voa:'+sha(url)[:24],url,'PD-US-GOV',date,title,'Voice of America / '+url+'; MOT v1.11 (Palen-Michel, Kim & Lignos)',author=by,source_license_url='https://www.voanews.com/p/5338.html',collection_license='CC-BY-4.0',changes='MOT paragraph extraction; whitespace normalized.')
            if not 200<=row['words']<=4500:
                stats['bad_length']+=1;continue
            row['country']='US'  # publisher/origin; not the place the article describes
            row['country_basis']='Original byline Voice of America/VOA, a U.S. federal news service; publisher provenance, not topic.'
            yield row

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('kind',choices=[*NEWS,'voa']);parser.add_argument('input',type=Path);parser.add_argument('output',type=Path);parser.add_argument('--target',type=int,default=3_300_000)
    arg=parser.parse_args(); stats=collections.Counter()
    def rows():
        for a in (from_voa(arg.input,stats) if arg.kind=='voa' else from_pile(arg.input,arg.kind,stats)):
            stats['eligible_docs']+=1;stats['eligible_words']+=a['words'];yield a
    data=select(rows(),arg.target);write(arg.output,data)
    result={'docs':len(data),'words':sum(a['words'] for a in data),'stats':dict(stats),'input':arg.input.name}
    arg.output.with_suffix('.stats.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
if __name__=='__main__':main()
