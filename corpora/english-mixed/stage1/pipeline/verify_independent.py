#!/usr/bin/env python3
"""Independent Stage-1 streaming verification. The system Zstd CLI decompresses; no calls to the builder.
Read complete private output only. Reports no source text or names. Does not lemmatize or compute frequencies.
"""
import argparse, collections, datetime, hashlib, json, os, re, subprocess
from pathlib import Path
C=collections.Counter
PAT=re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*|\d+(?:[.,]\d+)*")
REQUIRED="id text source genre url date country license words sha256".split()
def primary(path):
    compressed=hashlib.sha256()
    with path.open('rb') as f:
        while b:=f.read(1024*1024):compressed.update(b)
    size=path.stat().st_size; ids=set();bodyhash=set();forums={};fneeds=set(); checksum=hashlib.sha256()
    sizes=C();docs=C();countries=C();known=C();unknown=C();datec=C();unknown_date=C();oldnone=0;bad=0;para=C();sl=C();sources=C();licenses=C()
    country_genres=collections.defaultdict(C); source_genres=collections.defaultdict(C); count_year=collections.defaultdict(C)
    counts=0; nwords=0; mwords=0; md=0; longest=C(); country_bases=C()
    with subprocess.Popen(['zstd','-q','-d','-c','--',str(path)],stdout=subprocess.PIPE) as proc:
        for i,line in enumerate(proc.stdout,1):
            checksum.update(line);counts+=1;d=json.loads(line)
            if set(REQUIRED)-d.keys() or not line.endswith(b'\n'):raise ValueError(f'line/schema {i}')
            ident=d['id'];g=d['genre'];t=d['text']; emb=hashlib.sha256(t.encode()).hexdigest(); w=len(PAT.findall(t))
            if w<=0 or type(d['words']) is not int or w!=d['words'] or emb!=d['sha256'] or ident in (None,''):raise ValueError(f'checksum/count {i}')
            if ident in ids or emb in bodyhash: raise ValueError(f'duplicate {i}')
            ids.add(ident);bodyhash.add(emb);nwords+=w;sizes[g]+=w;docs[g]+=1;longest[g]=max(longest[g],w)
            sources[d['source']]+=w;source_genres[g][d['source']]+=w;licenses[d['license']]+=w
            if len(t.splitlines())>1:para[g]+=1
            if not d['license'] or not (d.get('attribution') or (d.get('author') and d.get('url'))):raise ValueError(f'missing attribution {i}')
            if d['source'].startswith('OANC/') and ('Terms of the License' not in d.get('license_full_text','') or not d.get('origin') or not d['origin'].get('member')):raise ValueError(f'OANC EULA/origin {i}')
            co=d['country']
            if co is not None and not re.fullmatch(r'[A-Z]{2}',co):raise ValueError(f'invalid country code {i}:{co}')
            if co:known[g]+=w;countries[co]+=w;country_genres[g][co]+=w
            else:unknown[g]+=w
            y=d['date']
            if y:
                if not re.match(r'^\d{4}(?:$|[-/T])',y): raise ValueError(f'date format {i} {y}')
                year=int(y[:4])
                if year>2026 or year<1400:raise ValueError(f'year bounds {i}')
                if len(y)>=10 and re.fullmatch(r'\d{4}-\d\d-\d\d.*',y):datetime.date.fromisoformat(y[:10])
                datec[str(year)]+=w;count_year[g][str(year)]+=w
                if year>=2000: mwords+=w;md+=1
            else: unknown_date[g]+=w
            if g=='forum':
                tid=d.get('thread_id')
                if not tid or not d.get('parent_url'):raise ValueError(f'forum missing context {i}')
                if ident==tid:forums[tid]=1
                else:fneeds.add(tid)
        code=proc.wait()
    if code:raise ValueError('external zstd integrity failure')
    if fneeds-set(forums):raise ValueError('answers missing full parent question: '+str(len(fneeds-set(forums))))
    return dict(zstd_cli_ok=True,documents=counts,words=nwords,unique_ids=len(ids),unique_text_sha256=len(bodyhash),size_bytes=size,
      compressed_sha256=compressed.hexdigest(),decompressed_stream_sha256=checksum.hexdigest(),documents_by_genre=docs,words_by_genre=sizes,words_by_source=sources,genre_by_source_words=source_genres,
      words_by_license=licenses,words_by_known_country=countries,known_country_words_by_genre=known,unknown_country_words_by_genre=unknown,known_country_by_genre=country_genres,
      known_publication_year_counts_words=datec,known_publication_years_by_genre=count_year,unknown_publication_year_by_genre=unknown_date,
      post2000_known_date_words=mwords,post2000_known_date_docs=md,known_country_count=len(countries),forum_complete_questions=len(forums),forum_answer_roots_without_full_question=0,
      maximum_document_words_by_genre=longest,multiple_line_documents_by_genre=para)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument("corpus",type=Path);a.add_argument("out",type=Path);args=a.parse_args()
    o=primary(args.corpus);args.out.write_text(json.dumps(o,sort_keys=True,ensure_ascii=False,indent=2)+'\n');print({k:o[k] for k in ('documents','words','compressed_sha256','post2000_known_date_words')})

