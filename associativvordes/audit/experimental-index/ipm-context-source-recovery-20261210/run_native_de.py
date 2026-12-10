#!/usr/bin/env python3
"""Native acceleration of German OpenSubtitles 2018 exact-source replay.

Do not join a different selection or publish a partial corpus as full.
The previous D334 source version and all accepted lexical evidence remain
unchanged. Native source annotations are measured, not gold sense labels.
"""
import argparse,collections as C,decimal as D,gzip,json,os,subprocess,tempfile,zipfile
from pathlib import Path
from replay_opus import sha,need,J,published,records,selected,raw_words,doc_sents,one_to_one,gz_write,write,validate_zip
PIN='5ec7fe576b7280f6dc2b549b0dfa19500d91a9087e22259c97587df038ebe025'
RAW='b3af067a8f398bb50b728f97125c4a3787af500e24ac7d7a39f8213c63b0e418'
def hist(p,cols):
    out=C.Counter()
    with p.open(encoding='utf8') as f:
        for line in f:
            a=line.rstrip('\n').split('\t')
            need(len(a)==cols+1,'native count columns')
            k=a[0] if cols==1 else tuple(a[:-1])
            n=int(a[-1]);need(k not in out and n>0,'unique positive native count')
            out[k]=n
    return out
def execute(a,plan,wanted,root,threads):
    root.mkdir()
    with (root/'plan.tsv').open('w',encoding='utf8') as f:
        for x in plan:
            r=x['raw']['name'];p=x['parsed']['name'] if x['parsed'] else ''
            need(not any(c in r+p for c in '\t\r\n'),'literal archive paths')
            f.write(r+'\t'+p+'\n')
    (root/'wanted.txt').write_text('\n'.join(sorted(wanted))+'\n',encoding='utf8')
    pre=root/'native'
    subprocess.run([str(a.exe.resolve()),str(a.raw.resolve()),str(a.parsed.resolve()),str(root/'plan.tsv'),str(root/'wanted.txt'),str(pre),str(threads)],check=True)
    observed=hist(pre.with_suffix('.raw.tsv'),1);typed=hist(pre.with_suffix('.typed.tsv'),3)
    badraw=pre.with_suffix('.badraw.txt').read_text(encoding='utf8').splitlines()
    badparsed=pre.with_suffix('.badparsed.txt').read_text(encoding='utf8').splitlines()
    docs,total,sents,matched=map(int,pre.with_suffix('.stats.tsv').read_text().split())
    need(docs+len(badraw)==len(plan) and len(badraw)==len(set(badraw)),'every native selected document')
    with zipfile.ZipFile(a.raw) as rz:
        for path in badraw:
            try:
                for w in raw_words(rz.read(path)):
                    total+=1
                    if w in wanted:observed[w]+=1
            except (ValueError,UnicodeError,zipfile.BadZipFile):
                pass
            except Exception as e:
                import xml.etree.ElementTree as ET
                if not isinstance(e,ET.ParseError):raise
    by=C.Counter()
    for (w,h,p),n in typed.items():
        need(w in wanted and h and p,'native label field')
        by[w]+=n
    need(set(observed)<=set(wanted) and set(by)<=set(observed) and all(by[w]<=n for w,n in observed.items()),'per-surface token conservation')
    return observed,typed,dict(native_documents=docs,total_raw_tokens=total,matched_sentences=matched,compared_sentences=sents,bad_raw=sorted(badraw),bad_parsed=sorted(badparsed))
def reference(a,plan,wanted):
    obs=C.Counter();typed=C.Counter()
    with zipfile.ZipFile(a.raw) as rz,zipfile.ZipFile(a.parsed) as pz:
        for x in plan:
            raw=rz.read(x['raw']['name'])
            for w in raw_words(raw):
                if w in wanted:obs[w]+=1
            rs=doc_sents(raw);ps=doc_sents(pz.read(x['parsed']['name']))
            for sid,rsent in rs.items():
                for j,(lemma,pos) in (one_to_one(rsent,ps[sid]) if sid in ps else {}).items():
                    w=rsent[j][0]
                    if w in wanted and not any(c in lemma+pos for c in '\t\r\n'):typed[w,lemma,pos]+=1
    return obs,typed
def run(a):
    a.year=2018;a.language='de';a.out.mkdir(parents=True,exist_ok=False)
    r=json.loads((a.inventory/'receipt.json').read_text())
    planpath=a.inventory/'selection-plan.jsonl.gz'
    need(sha(planpath)==PIN==r['selection_plan_sha256'],'exact historical selection plan')
    need(sha(a.raw)==RAW,'byte-identical archive from successful full surface parity run')
    with gzip.open(planpath,'rt',encoding='utf8') as f:plan=[json.loads(line) for line in f]
    wanted,N=published(a)
    need(len(plan)==34491 and len(wanted)==893302 and N==155349177,'known exact source roster and denominator')
    with zipfile.ZipFile(a.raw) as rz,zipfile.ZipFile(a.parsed) as pz:
        validate_zip(rz,r['raw_archive'],a.raw);validate_zip(pz,r['parsed_archive'],a.parsed)
        need(selected(records(rz,'de'))==[x['raw'] for x in plan],'raw selection identity')
        pp={x['relative']:x for x in records(pz,'de')}
        need(all(pp.get(x['raw']['relative'])==x['parsed'] for x in plan),'parsed archive member identity')
    with tempfile.TemporaryDirectory() as t:
        t=Path(t)
        sample=[plan[j*(len(plan)-1)//15] for j in range(16)]
        so,st,ss=execute(a,sample,wanted,t/'sample',2)
        ro,rt=reference(a,sample,wanted)
        need(so==ro and st==rt,'native replay must reproduce Python exact reference counts')
        print('NATIVE_REFERENCE_PARITY',J(dict(documents=len(sample),surface_mass=sum(so.values()),typed_mass=sum(st.values()))),flush=True)
        obs,typed,stats=execute(a,plan,wanted,t/'full',a.threads)
        diff=[dict(surface=w,expected=n,replayed=obs[w],difference=obs[w]-n) for w,n in wanted.items() if obs[w]!=n]
        gz_write(a.out/'surface-parity-disagreements.jsonl.gz',diff)
        need(not diff and sum(obs.values())==N,'full source histogram parity')
        by=C.Counter();heads=C.Counter()
        for (w,h,p),n in typed.items():by[w]+=n;heads[h,p]+=n
        unknown={w:n-by[w] for w,n in wanted.items() if n-by[w]}
        A=sum(typed.values());U=sum(unknown.values())
        need(A+U==N,'all source token events conserved')
        gz_write(a.out/'typed-surface-lemma-counts.jsonl.gz',(dict(surface=w,lemma=h,upos=p,count=n) for (w,h,p),n in sorted(typed.items())))
        gz_write(a.out/'unassigned-surface-counts.jsonl.gz',(dict(surface=w,count=n) for w,n in sorted(unknown.items())))
        Q=D.Decimal('.000001')
        gz_write(a.out/'typed-lemma-counts.jsonl.gz',(dict(lemma=h,upos=p,count=n,IPM=str((D.Decimal(n)*1000000/N).quantize(Q,rounding=D.ROUND_HALF_UP))) for (h,p),n in sorted(heads.items())))
    out=dict(year=2018,language='de',selected_documents=len(plan),eligible_source_rows=len(wanted),published_eligible_count=N,
             source_archive_sha256=RAW,parsed_archive_sha256=sha(a.parsed),selection_plan_sha256=PIN,frequency_sha256=sha(a.frequency),
             full_published_surface_count_parity_verified=True,mismatched_surface_rows=0,absolute_count_error=0,
             independent_reference_documents=len(sample),native_annotation_tokens=A,unassigned_source_tokens=U,
             native_annotation_coverage=A/N,typed_lemma_keys=len(heads),typed_surface_lemma_keys=len(typed),
             complete_native_contextual_recovery=True,native_annotation_not_gold=True,actual_lexical_IPM_certified=False,
             sense_IPM_certified=False,production_changed=False,context_stats=stats,
             output_sha256={p.name:sha(p) for p in sorted(a.out.glob('*.gz'))})
    write(a.out/'receipt.json',out);print('NATIVE_DE_RECEIPT',J(out),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('inventory','frequency','raw','parsed','exe','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--threads',type=int,default=4);run(p.parse_args())
