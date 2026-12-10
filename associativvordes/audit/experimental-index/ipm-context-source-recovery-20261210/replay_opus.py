#!/usr/bin/env python3
"""Replay publisher-selected OPUS documents against the entire locked HeRMIT
surface histogram. Only after exact parity may native contextual annotations
be joined. One raw source token is counted at most once; split/merged tokens,
unmatched sentences and missing annotations remain unassigned.

No raw subtitle content is redistributed. A complete source measurement is
not a gold sense-frequency certificate.
"""
import argparse,collections as C,decimal as D,gzip,hashlib,io,json,sys,unicodedata,zipfile,xml.etree.ElementTree as ET,subprocess,shutil
from pathlib import Path
from inspect_opus import RemoteZip,records,selected,need,J,BASE
Q=D.Decimal('.000001')
PUBLISHER='525f9b560de45753a5ea01069454e72e9aa541c6'
PINS={
(2016,'en'):('188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800',534751689),
(2016,'es'):('01b2329f998c4bbffb34c89ed64ba3d8c6e11dc92d4ce1606b098c10e54399f9',356348667),
(2016,'it'):('bbbbc4596e7c0d9a1192bb0b7ba851f7297bc4cab5da11cc7dbb4ee65631abf7',186145416),
(2018,'de'):('a5fc13f4efaaf70fd9226d11295fd3cd4c2264852ee1fad22c0abaf64acec8dc',155349177),
(2018,'en'):('7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506',690871578),
(2018,'es'):('b4794c425f3500c21a0ff9367175e36795a978c928a36670e9ad6ae206fb7728',421804324),
(2018,'fr'):('dda23c3025fc195b3a7996af26371dcf3abd1aa2cd7218dbbb7c92a49780ab0c',290030143),
(2018,'it'):('b23b0c6a3f59c1da1c7caa667b9df5699e95323fee20a05f343c7d7dae73c4be',241444117),
(2018,'ru'):('32dfd94138aea2667ec455dcc8512029e39bd4b8ea70b09410d569b69d511a30',152944432)
}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def norm(w):return unicodedata.normalize('NFC',w).lower()
def valid(w,l):
    k=w.strip().lower() if l=='ru' else norm(w.strip())
    return k.isalpha() and len(k)<=45
def published(a):
    pin,N=PINS[a.year,a.language];need(sha(a.frequency)==pin,'historical published frequency file')
    d={}
    with a.frequency.open(encoding='utf8') as f:
        for j,line in enumerate(f,1):
            w,n=line.rstrip('\r\n').rsplit(maxsplit=1);n=int(n)
            need(n>0 and w not in d,'unique historical surface row')
            if valid(w,a.language):d[w]=n
    need(sum(d.values())==N,'exact approved experimental denominator')
    return d,N
def local_tag(e):return e.tag.rsplit('}',1)[-1]
def token(e):
    return ''.join(e.itertext()).lower()
def raw_words(data):
    # Streaming events preserve the original publisher's partial counts if
    # a malformed XML file stops after already parsed word elements.
    root=io.BytesIO(data)
    for _,e in ET.iterparse(root,events=('end',)):
        if local_tag(e)=='w':
            yield token(e)
        if local_tag(e) in ('w','s'):e.clear()
def doc_sents(data):
    root=ET.fromstring(data);out={}
    for s in root.iter():
        if local_tag(s)!='s':continue
        sid=s.get('id');need(sid is not None and sid not in out,'unique native sentence ID')
        out[sid]=[(token(e),e.attrib) for e in s.iter() if local_tag(e)=='w']
    return out
def one_to_one(raw,parsed):
    """Align only exact character spans of normalized full sentence text.
    Do not map a contracted raw token to multiple parsed tokens.
    """
    rw=[norm(w) for w,_ in raw];pw=[norm(w) for w,_ in parsed]
    if ''.join(rw)!=''.join(pw):return {}
    starts={};pos=0
    for j,w in enumerate(pw):
        end=pos+len(w)
        if end>pos:starts[pos,end]=j
        pos=end
    out={};pos=0
    for i,w in enumerate(rw):
        end=pos+len(w);j=starts.get((pos,end))
        if j is not None and end>pos and w==pw[j]:
            at=parsed[j][1];lemma=at.get('lemma');upos=at.get('upos')
            if lemma and lemma!='_' and upos and upos!='_':
                out[i]=(norm(lemma),upos)
        pos=end
    return out
def gz_write(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for x in rows:g.write((J(x)+'\n').encode())
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def inspect_local(z,plan,l):
    rs=records(z,l);sel=selected(rs)
    expected=[x['raw'] for x in plan]
    need(sel==expected,'exact archived document selection and CRCs')
    return sel
def validate_zip(z,metadata,p):
    need(p.stat().st_size==metadata['bytes'],'exact archive length')
def surface_pass(z,sel,wanted):
    counts=C.Counter();bad=[];n=0;total=0
    for j,r in enumerate(sel,1):
        try:
            for w in raw_words(z.read(r['name'])):
                total+=1
                if w in wanted:counts[w]+=1;n+=1
        except (ET.ParseError,zipfile.BadZipFile,UnicodeError) as e:
            bad.append(dict(relative=r['relative'],error=type(e).__name__))
        if j%5000==0:print('RAW_DOCUMENTS',j,len(sel),n,flush=True)
    return counts,total,bad
def context_pass(rz,pz,plan,wanted,observed):
    typed=C.Counter();unassigned=C.Counter();surface=C.Counter();stats=C.Counter();bad=[]
    for j,x in enumerate(plan,1):
        r,p=x['raw'],x['parsed'];doc_counts=C.Counter();aligned=C.Counter()
        try:
            rs=doc_sents(rz.read(r['name']))
            for v in rs.values():
                for w,_ in v:
                    if w in wanted:doc_counts[w]+=1
            if p is None:stats['missing_parsed_documents']+=1
            else:
                ps=doc_sents(pz.read(p['name']))
                for sid,raw in rs.items():
                    matches=one_to_one(raw,ps[sid]) if sid in ps else {}
                    stats['sentences']+=1;stats['sentences_with_aligned_tokens']+=bool(matches)
                    for i,(w,_) in enumerate(raw):
                        if w not in wanted:continue
                        if i in matches:
                            lemma,upos=matches[i]
                            aligned[w,lemma,upos]+=1
                stats['parsed_documents']+=1
        except (ET.ParseError,zipfile.BadZipFile,UnicodeError,ValueError) as e:
            # Recover exact raw observed events even if the native parsed
            # document is malformed. Do not retain partial annotations.
            doc_counts=C.Counter();aligned=C.Counter()
            try:
                for w in raw_words(rz.read(r['name'])):
                    if w in wanted:doc_counts[w]+=1
            except (ET.ParseError,zipfile.BadZipFile,UnicodeError):pass
            bad.append(dict(relative=r['relative'],error=type(e).__name__))
        per=C.Counter()
        for (w,lemma,upos),n in aligned.items():typed[w,lemma,upos]+=n;per[w]+=n
        need(all(per[w]<=n for w,n in doc_counts.items()) and set(per)<=set(doc_counts),'no duplicate native token assignment')
        for w,n in doc_counts.items():surface[w]+=n;unassigned[w]+=n-per[w]
        if j%5000==0:print('CONTEXT_DOCUMENTS',j,len(plan),sum(surface.values()),flush=True)
    need(surface==observed,'exact second full surface replay')
    by=C.Counter()
    for (w,lemma,upos),n in typed.items():by[w]+=n
    need(all(by[w]+unassigned[w]==n for w,n in observed.items()),'per-surface token conservation')
    return typed,unassigned,dict(stats),bad
def main(a):
    a.out.mkdir(parents=True,exist_ok=False)
    receipt=json.loads((a.inventory/'receipt.json').read_text())
    need((receipt['year'],receipt['language'])==(a.year,a.language),'document selection source')
    planpath=a.inventory/'selection-plan.jsonl.gz'
    need(sha(planpath)==receipt['selection_plan_sha256'],'document selection lock')
    with gzip.open(planpath,'rt',encoding='utf8') as f:plan=[json.loads(line) for line in f]
    wanted,N=published(a)
    report=dict(year=a.year,language=a.language,frequency_sha256=sha(a.frequency),eligible_source_rows=len(wanted),
                published_eligible_count=N,selection_plan_sha256=sha(planpath),
                selected_documents=len(plan),source_archive_sha256=sha(a.raw),
                complete_native_contextual_recovery=False,actual_lexical_IPM_certified=False,sense_IPM_certified=False,
                production_changed=False)
    with zipfile.ZipFile(a.raw) as rz:
        validate_zip(rz,receipt['raw_archive'],a.raw)
        sel=inspect_local(rz,plan,a.language)
        obs,total,bad=surface_pass(rz,sel,wanted)
        diff=[dict(surface=w,expected=n,replayed=obs[w],difference=obs[w]-n) for w,n in wanted.items() if obs[w]!=n]
        report.update(replayed_eligible_count=sum(obs.values()),all_raw_tokens=total,malformed_raw_documents=bad,
                      mismatched_surface_rows=len(diff),absolute_count_error=sum(abs(x['difference']) for x in diff),
                      full_published_surface_count_parity_verified=not diff)
        gz_write(a.out/'surface-parity-disagreements.jsonl.gz',diff)
        print('RAW_SURFACE_PARITY',J({k:v for k,v in report.items() if k!='malformed_raw_documents'}),flush=True)
        if not diff and a.parsed is None and a.acquire_parsed and receipt['parsed_archive']:
            a.parsed=a.raw.with_name('parsed.zip')
            m=receipt['parsed_archive'];need(shutil.disk_usage(a.parsed.parent).free>m['bytes']+500000000,'sufficient disk for complete parsed archive')
            subprocess.run(['curl','-fLsS','--retry','2','--max-time','1200','-H','Cache-Control: no-cache','-D',str(a.parsed.with_suffix('.headers')),m['url']+'?interal_full_archive=1','-o',str(a.parsed)],check=True)
            headers=a.parsed.with_suffix('.headers').read_text(encoding='latin1')
            need(any(line.partition(':')[2].strip()==m['etag'] for line in headers.splitlines() if line.lower().startswith('etag:')),'same parsed archive ETag')
        if diff or a.parsed is None:
            report['state']='historical_selection_not_reproduced' if diff else 'exact_surface_replay_context_annotation_unavailable'
            write(a.out/'receipt.json',report);return
        with zipfile.ZipFile(a.parsed) as pz:
            validate_zip(pz,receipt['parsed_archive'],a.parsed)
            native={r['relative']:r for r in records(pz,a.language)}
            need(all(x['parsed']==native.get(x['raw']['relative']) for x in plan),'exact parsed native document identities')
            typed,unknown,stats,bad=context_pass(rz,pz,plan,wanted,obs)
        count=sum(typed.values());un=sum(unknown.values())
        need(count+un==N,'exact native context count conservation')
        gz_write(a.out/'typed-surface-lemma-counts.jsonl.gz',
                 (dict(surface=w,lemma=h,upos=p,count=n) for (w,h,p),n in sorted(typed.items())))
        gz_write(a.out/'unassigned-surface-counts.jsonl.gz',
                 (dict(surface=w,count=n) for w,n in sorted(unknown.items()) if n))
        heads=C.Counter()
        for (w,h,p),n in typed.items():heads[h,p]+=n
        gz_write(a.out/'typed-lemma-counts.jsonl.gz',
                 (dict(lemma=h,upos=p,count=n,IPM=str((D.Decimal(n)*1000000/N).quantize(Q,rounding=D.ROUND_HALF_UP)))
                  for (h,p),n in sorted(heads.items())))
        report.update(parsed_archive_sha256=sha(a.parsed),native_annotation_tokens=count,unassigned_source_tokens=un,
                      native_annotation_coverage=count/N,typed_lemma_keys=len(heads),context_stats=stats,context_errors=bad,
                      complete_native_contextual_recovery=True,native_annotation_not_gold=True,
                      state='exact_published_surface_parity_native_context_observation')
    write(a.out/'receipt.json',report);print('NATIVE_CONTEXT_RECEIPT',J({k:v for k,v in report.items() if k not in ('malformed_raw_documents','context_errors')}),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--year',type=int,required=True);p.add_argument('--language',required=True)
    for k in ('inventory','frequency','raw','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--parsed',type=Path);p.add_argument('--acquire-parsed',action='store_true');main(p.parse_args())
