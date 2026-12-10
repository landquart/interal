#!/usr/bin/env python3
"""D336 residual source audit with independent Russian source identity check.

No estimate is substituted for an approved source. The classic RNC 2009
dictionary is only an identity probe, not a new frequency source. Preserve
every unresolved ID, observed native row, and exact reason for holding it.
"""
import argparse,collections as C,csv,decimal,gzip,hashlib,io,json,lzma,sqlite3,sys,unicodedata,zipfile
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'ipm-recovery-d182-wikiforms'))
from replay import proper_scope,raw_member,sha,J,need,RNC,LEXIQUE,LEXIK
D=decimal.Decimal
BASE='68a2ec1c2706104cce1ff7813235d58713ba7e7f7d2fd00f42ddfefe144eff27'
CLASSIC_BLOB='0b4225b8caafe6be10a8b10af0f088e5bf0efcd0'
CLASSIC_COMMIT='849f7099e23dfc78dc98427661aa386614ffda0a'
SRC={RNC,LEXIQUE,LEXIK}
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def gz(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as f:
        for x in rows:f.write((J(x)+'\n').encode())
def exact(w):return unicodedata.normalize('NFC',w)
def read_classic(p):
    data=p.read_bytes()
    need(hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==CLASSIC_BLOB,'classic mirror git blob identity')
    rows=C.defaultdict(list)
    for i,r in enumerate(csv.DictReader(io.StringIO(data.decode('utf-8-sig')),delimiter='\t'),2):
        rows[(exact(r['Lemma']),r['PoS'])].append(dict(line=i,lemma=r['Lemma'],pos=r['PoS'],
                    ipm=r['Freq(ipm)'],documents=r['Doc']))
    return rows
def rnc_rows(raw):
    out=C.defaultdict(list);mass=0;rows=0
    for i,line in enumerate(lzma.decompress(raw).decode('utf8').splitlines(),1):
        a=line.split('\t');w,sep,pos=a[0].rpartition('_')
        need(len(a)>=5,'native RNC column count');rows+=1;mass+=int(a[1])
        if not sep or not pos:continue
        out[exact(w)].append(dict(line=i,lemma=w,pos=pos,raw_count=int(a[1]),adjusted_count=int(a[2]),documents=int(a[4])))
    need((rows,mass)==(55425,66577252),'RNC census')
    return out
def compare_rnc(native,classic):
    # The classic dictionary publishes IPM rounded to one decimal and describes
    # a 92 million token corpus. Its exact denominator is not claimed.
    # An equal underlying count vector requires a common denominator even
    # allowing every published rounding cell. Test exact same lemma/POS rows.
    lo=D(0);hi=None;common=0;docdiff=0;examples=[];conflict=[]
    for w,rs in sorted(native.items()):
        for r in rs:
            q=classic.get((w,r['pos']),[])
            if len(q)!=1:continue
            x=q[0];v=D(x['ipm'])
            if v<=D('.05'):continue
            n=D(r['raw_count']);a=n*1000000/(v+D('.05'));b=n*1000000/(v-D('.05'))
            common+=1;docdiff+=int(r['documents']!=int(x['documents']))
            if len(examples)<8:examples.append(dict(native=r,classic=x,denominator_interval=[str(a),str(b)]))
            lo=max(lo,a);hi=b if hi is None else min(hi,b)
            if lo>hi and len(conflict)<5:conflict.append(dict(native=r,classic=x,denominator_interval=[str(a),str(b)]))
    need(common>100,'substantial exact typed comparison')
    return dict(common_exact_typed_rows=common,document_count_disagreements=docdiff,
                common_denominator_interval=[str(lo),str(hi)],common_denominator_possible=lo<=hi,
                examples=examples,incompatible_examples=conflict,classic_git_blob=CLASSIC_BLOB,
                classic_commit=CLASSIC_COMMIT,classic_sha256=None,
                published_classic_corpus_size_description=92000000,
                same_source_identity_proven=False,approved_source_replacement_authorized=False)
def lexique_rows(raw,wanted):
    out=C.defaultdict(list)
    for i,r in enumerate(csv.DictReader(io.StringIO(raw.decode('utf-8-sig')),delimiter='\t'),2):
        k=exact(r['lemme'])
        if k not in wanted:continue
        out[k].append(dict(line=i,lemma=r['lemme'],orthography=r['ortho'],pos=r['cgram'],
                      lemma_ipm=r['freqlemlivres'],surface_ipm=r.get('freqlivres'),is_lemma=r.get('islem')))
    return out
def lexik_rows(raw,wanted):
    out=C.defaultdict(list)
    with gzip.open(io.BytesIO(raw),'rt',encoding='utf-8-sig',newline='') as f:
        for i,r in enumerate(csv.DictReader(f,delimiter='\t'),2):
            k=exact(r['lemme'])
            if k not in wanted:continue
            out[k].append(dict(line=i,lemma=r['lemme'],pos=r['upos'],lemma_id=r.get('id_lemme'),
                               wikipedia_ipm=r['freq_wikipedia']))
    return out
def run(a):
    parent=json.loads(a.parent.read_text());manifest=json.loads(a.manifest.read_text())
    need(parent['checkpoint']=='D336' and parent['physical_sha256']==sha(a.base)==BASE,'exact D336 physical source')
    a.out.mkdir(parents=True,exist_ok=False)
    with sqlite3.connect(a.base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'checkpoint integrity')
        pending=list(db.execute('SELECT lexeme_id,source_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source WHERE ipm_upper IS NULL ORDER BY source_id,lexeme_id'))
        need(len(pending)==807,'exact D336 unresolved census')
        actual=C.Counter((r[2],r[1]) for r in pending)
        need(actual==C.Counter({(r['language'],r['source']):r['unknown'] for r in parent['remaining']}),'source-specific census')
        jobs=[];wanted=C.defaultdict(set)
        for i,s,l,w,lo,hi,pt,st,ev in pending:
            scope=proper_scope(db,i,l,w)
            words=[exact(x) for x in scope['words']] if scope else []
            wanted[s].update(words)
            jobs.append(dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],scope=scope,keys=words,evidence_sha256=hashlib.sha256(ev.encode()).hexdigest()))
    native={}
    for s in sorted(SRC):
        raw=raw_member(a.artifacts,manifest[s])
        if s==RNC:native[s]=rnc_rows(raw)
        elif s==LEXIQUE:native[s]=lexique_rows(raw,wanted[s])
        else:native[s]=lexik_rows(raw,wanted[s])
    classic=read_classic(a.classic);comparison=compare_rnc(native[RNC],classic);comparison['classic_sha256']=sha(a.classic)
    write(a.out/'rnc-source-identity.json',comparison)
    byword=C.defaultdict(list)
    for (w,pos),rr in classic.items():byword[w].extend(rr)
    stats=C.Counter();new=[]
    for j in jobs:
        s=j['source'];keys=j['keys'];rs=[r for k in keys for r in native.get(s,{}).get(k,[])]
        if s==RNC:
            j['classic_unapproved_observations']=[r for k in keys for r in byword.get(k,[])]
            stats['classic_positive_diagnostic_only']+=bool(j['classic_unapproved_observations'])
        j['original_source_sha256']=manifest[s]['sha256']
        j['native_exact_rows']=rs
        if not j['scope']:reason='unresolved_canonical_identity'
        elif s==RNC:reason='native_rows_require_scope_validation' if rs else 'document_filtered_RNC_no_exact_native_head'
        elif s==LEXIQUE:reason='native_rows_require_scope_validation' if rs else 'Lexique_dictionary_missing_exact_head'
        elif s==LEXIK:
            reason='native_rows_require_scope_validation' if any(r['wikipedia_ipm'].strip() for r in rs) else ('Lexik_head_present_frequency_unmeasured' if rs else 'Lexik_dictionary_missing_exact_head')
        else:reason='other_source_requires_locked_context_or_native_identity'
        j['hold_reason']=reason;j['source_slot_changed']=False
        stats[reason]+=1;new.append(j)
    gz(a.out/'unresolved-source-rows.jsonl.gz',new)
    report=dict(checkpoint='D336-residual-audit',base_sha256=BASE,source_pairs=parent['source_pairs'],
                residual_records=len(new),remaining_by_source={s:n for (_,s),n in sorted(actual.items())},
                reason_census=dict(stats),source_slots_changed=0,original_approved_sources_unchanged=True,
                production_changed=False,global_certified=False,complete=False,
                residual_sha256=sha(a.out/'unresolved-source-rows.jsonl.gz'),
                rnc_identity_sha256=sha(a.out/'rnc-source-identity.json'))
    write(a.out/'receipt.json',report);print('D336_RESIDUAL_AUDIT',J(report),flush=True)
    print('RNC_IDENTITY',J({k:v for k,v in comparison.items() if k not in ('examples','incompatible_examples')}),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('base','parent','manifest','artifacts','classic','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
