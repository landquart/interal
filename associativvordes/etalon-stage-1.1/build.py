#!/usr/bin/env python3
"""Import the locked DOCX as source assertions, not validated gold labels."""
import argparse, base64, collections as C, csv, hashlib, json, lzma, math, os, re, shutil, tempfile, zipfile
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET

LANG=dict(zip(('Английский','Немецкий','Французский','Испанский','Итальянский','Русский'),('en','de','fr','es','it','ru')))
WEIGHTS={'subtitles':.3,'normative':.3,'web':.3,'mixed':.1}
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
LOCK=Path(__file__).with_name('repository-lock.json')

def sha(b): return hashlib.sha256(b).hexdigest()
def tool_lock(): return {n:sha(Path(__file__).with_name(n).read_bytes()) for n in ('build.py','schema.json','validate_schema.py','repository-lock.json')}
def enc(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n'
def put(p,b):
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_name(p.name+'.tmp')
    with t.open('wb') as f: f.write(b); f.flush(); os.fsync(f.fileno())
    os.replace(t,p)
def uid(kind,*parts): return 'et11:'+kind+':'+sha(enc(parts))
def loc(file,row=None,**extra): return {'source_id':'src:docx','file':file,**({'row':row} if row is not None else {}),**extra}
def table(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f,delimiter='\t'); out=[]
        for i,x in enumerate(r,1):
            assert None not in x and all(v is not None for v in x.values()),(p,i)
            out.append((i,x))
        return out

def extract(doc,work,lock):
    assert sha(doc.read_bytes())==lock['source_docx_sha256'],'source lock mismatch'
    manifest=[]
    with zipfile.ZipFile(doc) as z:
        assert z.testzip() is None
        root=ET.fromstring(z.read('customXml/item2.xml'))
        assert root.attrib['revision']=='frequency_update_20261129'
        for f in root:
            name=f.attrib['name']; assert name==Path(name).name and f.attrib['encoding']=='xz-base64'
            p=work/'raw'/name; expected=f.attrib['sha256']
            if not p.exists() or sha(p.read_bytes())!=expected:
                b=lzma.decompress(base64.b64decode(f.text,validate=True)); assert sha(b)==expected; put(p,b)
            manifest.append({'name':name,'sha256':expected,'bytes':p.stat().st_size})
        assert len({x['name'] for x in manifest})==len(manifest)==52
        parts=[]
        for name in sorted(z.namelist()):
            if name.startswith('word/') and name.endswith('.xml') and (name in ('word/document.xml','word/footnotes.xml','word/endnotes.xml') or re.match(r'word/(header|footer|comments)',name)):
                rr=ET.fromstring(z.read(name)); paragraphs=[]
                for i,p in enumerate(rr.findall('.//w:p',NS),1):
                    paragraphs.append({'locator':loc(name,i,unit='paragraph'),'text':''.join(t.text or '' for t in p.findall('.//w:t',NS))})
                parts.append({'file':name,'paragraphs':paragraphs,'tables':len(rr.findall('.//w:tbl',NS)),'sha256':sha(z.read(name))})
    put(work/'checkpoint.json',enc({'source_sha256':lock['source_docx_sha256'],'stage':'extracted','embedded_files':manifest}))
    return root.attrib,manifest,parts

def split_top(text):
    depth=0; start=0
    for i,c in enumerate(text):
        if c=='(': depth+=1
        elif c==')': depth-=1
        elif c==';' and depth==0:
            yield text[start:i].strip();start=i+1
    yield text[start:].strip()

def frequency_status(r):
    if r is None: return 'unavailable'
    if 'усеч' in r['status']: return 'truncated_absence'
    if r['ipm_min']==r['ipm_max']=='0': return 'observed_zero'
    if r['ipm_min']==r['ipm_max'] and r['ipm_min']: return 'observed'
    return 'uncertain'
def decimal_or_none(s):
    try:
        n=Decimal(s); return str(n) if n.is_finite() and n>=0 else None
    except Exception: return None

def calc(rows):
    groups=C.defaultdict(list)
    for r in rows: groups[r['category']].append(r)
    denom=sum(WEIGHTS[c] for c in groups); out={}; lo=hi=0.
    def F(x): return min(100.,100*math.log10(1+x)/math.log10(301))
    for c,rr in sorted(groups.items()):
        low=sum(float(r['ipm_min'] or 0) if not r.get('identity_conflict') else 0 for r in rr)/len(rr)
        high=None if any(r['ipm_max'] is None or r.get('identity_conflict') for r in rr) else sum(float(r['ipm_max']) for r in rr)/len(rr)
        f0=F(low);f1=100. if high is None else F(high);w=WEIGHTS[c]/denom
        out[c]={'n':len(rr),'ipm_min':low,'ipm_max':high,'F_min':f0,'F_max':f1,'weight':w};lo+=w*f0;hi+=w*f1
    return {'F_min':lo,'F_max':hi,'categories':out,'scope':'lemma_spelling_only'}

def build(doc,work,out,lock):
    attrs,manifest,parts=extract(doc,work,lock); raw=work/'raw'; R=lambda n:table(raw/n)
    active=attrs['current_registry'];removed=attrs['current_removed'];freqfile=attrs['current_ipm_per_source'];sourcefile=attrs['current_frequency_sources'];summaryfile=attrs['current_summary']
    rows=[(active,i,r,True) for i,r in R(active)]+[(removed,i,r,False) for i,r in R(removed)]
    ids={r['id']:(fn,i,r,on) for fn,i,r,on in rows}; assert len(ids)==len(rows)
    summary=json.loads((raw/summaryfile).read_text(encoding='utf-8-sig'))
    data=C.defaultdict(list); issues=[]; src={}; family={}; labels={}; models={}; memberships={}; lex={}; senses={}; corrs={}; allfreq={}; byfamily=C.defaultdict(list); bymodel=C.defaultdict(list); idmap=[]
    def add(t,r): data[t].append(r); return r['id']
    def issue(code,locator,**kw): issues.append({'code':code,'locator':locator,**kw})
    def source(sid,**kw):
        if sid not in src: src[sid]={'id':sid,**kw}
        return sid
    source('src:docx',kind='document',name=lock['source_docx_name'],sha256=lock['source_docx_sha256'],locator=loc('customXml/item2.xml'),revision=attrs['revision'])
    for p in next(x for x in parts if x['file']=='word/document.xml')['paragraphs']:
        m=re.fullmatch(r'(\d+)\. (\S+) — (.+)',p['text'])
        if not m: continue
        n,name,meaning=m.groups(); assert name not in family
        fid='et11:family:'+name;eid='et11:element:'+name
        family[name]=fid;labels[name]=fid
        add('families',{'id':fid,'source_family_id':name,'ordinal':int(n),'element_id':eid,'meaning':meaning,'languages':list(LANG.values()),'locator':p['locator'],'status':'working_etalon','repository_family_alias_candidate':lock.get('verified_root_aliases',{}).get(name)})
        add('elements',{'id':eid,'form':name,'meaning':meaning,'kind':None,'reported_kind':'root','kind_status':'source_summary_roots_label; normative_kind_not_independently_resolved','normative_acceptance':'not_assessed','locator':p['locator'],'previous_labels':[k for k,v in summary['roots'].items() if v==name]})
    assert len(family)==summary['families']==140
    assert set(family)=={r['family'] for _,_,r,on in rows if on}
    for name in sorted({r['family'] for _,_,r,on in rows if not on}-set(family)):
        labelid='et11:archive-family:'+name;labels[name]=labelid
        first=next((fn,i,r) for fn,i,r,on in rows if r['family']==name)
        add('archived_family_labels',{'id':labelid,'source_family_id':name,'mapped_current_family_id':family.get(summary['roots'].get(name,'')),'locator':loc(first[0],first[1]),'status':'archive_label_only'})
    # Frequency sources: compare independently observed Git tree blob IDs.
    corpus={}; bylang=C.defaultdict(list)
    for i,r in R(sourcefile):
        sid='src:frequency:'+r['blob_sha']; assert (r['language'],r['file']) not in corpus
        corpus[r['language'],r['file']]=sid; bylang[r['language']].append(r)
        source(sid,kind='frequency_list',name=r['file'],language=r['language'],category=r['category'],git_blob_sha=r['blob_sha'],repository_path='associativvordes/frequency lists/'+r['language']+'/'+r['file'],repository_commit=lock['commit'],record_count=int(r['records']),missing_policy=r['missing_policy'],verification='git_tree_blob_identity_matched; corpus_bytes_not_reloaded',locator=loc(sourcefile,i))
    assert {r['blob_sha'] for rr in bylang.values() for r in rr}==set(lock['frequency_blobs']) and len(corpus)==23
    fq={}
    for i,r in R(freqfile):
        key=(r['id'],r['corpus_file']); assert key not in fq and r['id'] in ids
        assert corpus[r['language'],r['corpus_file']]=='src:frequency:'+r['blob_sha']; fq[key]=(i,r)
    # IDs are conservatively scoped to source record, never inferred from spelling.
    for fn,i,r,on in rows:
        rid=r['id']; l=loc(fn,i,source_record_id=rid); lid='et11:lexeme:'+rid; sid='et11:sense:'+rid; mid='et11:membership:'+rid; cid='et11:correspondence:'+rid
        idmap.append({'id':rid,'lexeme_id':lid,'sense_id':sid,'membership_id':mid,'family_label_id':labels[r['family']],'canonical_id':None,'lemma_id':None,'identity_status':'unresolved_cross_record_and_production_identity','locator':l})
        lookup=sorted({fq[rid,q['file']][1]['lookup_form'] for q in bylang[r['language']] if (rid,q['file']) in fq and fq[rid,q['file']][1]['lookup_form']})
        spelling=r['word']; form=spelling
        if ' (' in spelling and spelling.split(' (',1)[0] in lookup: form=spelling.split(' (',1)[0]
        lex[rid]=lid;senses[rid]=sid;memberships[rid]=mid
        add('lexemes',{'id':lid,'source_record_id':rid,'language':r['language'],'original_spelling':spelling,'lemma_candidate':form,'lookup_forms':lookup,'pos':r['pos'],'canonical_id':None,'lemma_id':None,'identity_status':'provisional_source_record','locator':l})
        add('senses',{'id':sid,'lexeme_id':lid,'gloss':r['sense'],'status':'source_asserted_not_validated','locator':l})
        model_id=None
        if on and r['current_model']:
            key=(r['family'],r['language'],r['current_model']);model_id=uid('model',*key)
            if key not in models:
                models[key]=model_id;add('models',{'id':model_id,'family_id':family[r['family']],'language':r['language'],'source_model_id':r['current_model'],'status':'source_assignment_pending_linguistic_validation','locator':l})
            bymodel[model_id].append(rid)
        if on and r['current_role']=='unassigned': issue('model_unassigned',l,membership_id=mid)
        corrid=None
        if r['root_match']:
            corrid=cid;corrs[rid]=cid
            add('correspondences',{'id':cid,'family_label_id':labels[r['family']],'lexeme_id':lid,'sense_id':sid,'form':r['root_match'],'status':'source_form_screen_pending_boundary_validation','locator':l})
        eids=[]
        # Raw citations remain intact; parse only explicit dictionary locator syntax.
        fields=['sources','target_sources','same_pos_refs','matching_gloss_refs','review13_sources']
        for k in fields:
            if not r[k]:continue
            refs=[]
            for m in re.finditer(r'([a-z]+wiktionary)(?:@([0-9a-f]{64}))?:(\d+)',r[k]):
                edition,version,article=m.groups(); refid=uid('dictionary-source',edition,version)
                source(refid,kind='dictionary_edition',name=edition,version_sha256=version,verification='reported_by_document_not_reopened',locator=l)
                refs.append({'source_id':refid,'article_id':article,'raw':m[0]})
            for url in sorted(set(re.findall(r'https?://[^\s;|<>]+',r[k]))):
                u=uid('url-source',url);source(u,kind='cited_url',url=url,verification='reported_by_document_not_reopened',locator=l);refs.append({'source_id':u,'raw':url})
            if not refs:
                refid=uid('opaque-citation-source',r[k]);source(refid,kind='unparsed_citation',name=r[k],verification='unresolved_citation',locator=l);refs.append({'source_id':refid,'raw':r[k]})
            eid=uid('evidence',rid,k);eids.append(eid)
            add('evidence',{'id':eid,'membership_id':mid,'kind':'citation_assertion','field':k,'raw_text':r[k],'references':refs,'verification':'not_independently_reopened','locator':l})
        eid=uid('evidence',rid,'chains');eids.append(eid)
        add('evidence',{'id':eid,'membership_id':mid,'kind':'documented_chain','formal_chain':r['formal_chain'],'semantic_chain':r['semantic_chain'],'verification':'source_assertion_not_scientific_validation','locator':l})
        status='working_included' if on else 'excluded_from_working_register'
        add('memberships',{'id':mid,'family_label_id':labels[r['family']],'family_id':family.get(r['family']) if on else None,'lexeme_id':lid,'sense_id':sid,'correspondence_id':corrid,'model_id':model_id,'evidence_ids':eids,'status':status,'source_status':r['current_status'],'role':r['current_role'] or None,'locator':l,'scientific_label':None})
        add('decisions',{'id':uid('decision',rid),'membership_id':mid,'working_decision':status,'source_status':r['current_status'],'correction_status':r['correction_status'],'reason':r['correction_reason'],'gold_label':None,'exclusion_class':('frequency_only' if 'нет положительной частотности' in r['correction_reason'] else 'provisional_form_screen' if 'консервативный формальный фильтр' in r['correction_reason'] else 'author_scope_or_archived' ) if not on else None,'locator':l})
        add('source_rows',{'id':uid('row',rid),'membership_id':mid,'locator':l,'raw':r})
        if on: byfamily[r['family'],r['language']].append(r)
        fr=[]
        for q in bylang[r['language']]:
            pair=fq.get((rid,q['file']));j,x=pair if pair else (None,None);sourceid=corpus[r['language'],q['file']]
            lo=decimal_or_none(x['ipm_min']) if x else None;hi=decimal_or_none(x['ipm_max']) if x else None
            st=frequency_status(x); f_id=uid('frequency',rid,sourceid)
            rec={'id':f_id,'lexeme_id':lid,'membership_id':mid,'source_id':sourceid,'category':q['category'],'ipm':decimal_or_none(x['ipm']) if x else None,'ipm_min':lo,'ipm_max':hi,'status':st,'lookup_form':x['lookup_form'] if x else None,'lookup_method':'document_record_id; reported_lookup_form; original lookup algorithm not independently verified' if x else 'not_available','scope':'lemma_spelling_not_sense_disambiguated','locator':loc(freqfile,j,source_record_id=rid) if x else l,'raw':x,'included_in_source_registry':x['included'] if x else None}
            if x and any(x[k]!=r[k] for k in ('family','language','word')):
                issue('frequency_identity_spelling_or_label_mismatch',rec['locator'],membership_id=mid,frequency_id=f_id,source_word=x['word'],current_word=r['word']);rec['identity_conflict']=True
                # retain original frequency but do not use as disambiguated current evidence.
            add('frequency_records',rec);fr.append(rec)
        allfreq[rid]=calc(fr)
        add('frequency_aggregates',{'id':uid('aggregate',rid),'membership_id':mid,'source_ipm':r['ipm'],'previous_ipm':r['ipm_original'],'source_F_min':r['F_min'],'source_F_max':r['F_max'],'source_ipm_scope':r['ipm_scope'],'recomputed':allfreq[rid],'locator':l,'sense_frequency':None})
        if on and any(x['status']=='unavailable' for x in fr):issue('active_frequency_missing',l,membership_id=mid)
        if on and r['F_min'] and r['F_max'] and (abs(float(r['F_min'])-allfreq[rid]['F_min'])>1e-8 or abs(float(r['F_max'])-allfreq[rid]['F_max'])>1e-8):issue('stored_F_differs_from_recomputed_interval',l,membership_id=mid,stored=[r['F_min'],r['F_max']],recomputed=[allfreq[rid]['F_min'],allfreq[rid]['F_max']])
    # Existing representative choices are separate from calculated rankings.
    for key,model_id in models.items():
        group=bymodel[model_id]; selected=[rid for rid in group if ids[rid][2]['current_role']=='representative'];assert len(selected)==1,(key,selected)
        rid=selected[0]; fn,i,r,on=ids[rid]; possibles=[k for k in group if allfreq[k]['F_max']+1e-10>=max(allfreq[j]['F_min'] for j in group)]
        rec={'id':uid('representative',model_id),'model_id':model_id,'membership_id':memberships[rid],'candidate_membership_ids':[memberships[k] for k in possibles],'basis':r['representative_basis'],'status':'unique_by_recomputed_F' if possibles==[rid] else 'provisional_or_conflicting','locator':loc(fn,i)}
        add('representatives',rec)
        if possibles!=[rid]:issue('representative_requires_review',rec['locator'],model_id=model_id,source_selection_possible=rid in possibles,candidate_count=len(possibles))
    # Preserve allowed-form assertions and their actual example references.
    for i,r in R('allowed_forms_corrected.tsv'):
        links=[];unresolved=[]
        for k in re.findall(r'\d+',r['example_ids']):
            if k in memberships:links.append(memberships[k])
            else:unresolved.append(k)
        add('form_assertions',{'id':uid('form-assertion',i),'family_label_id':labels.get(r['family_id']),'raw':r,'example_membership_ids':links,'unresolved_source_record_ids':unresolved,'status':'archived_working_assertion','locator':loc('allowed_forms_corrected.tsv',i)})
        if unresolved:issue('historical_form_reference_unresolved',loc('allowed_forms_corrected.tsv',i),source_record_ids=unresolved)
    # Match every visible entry, including parentheses with internal semicolons.
    seen=[];coverage=[];current=None;count=None
    for p in next(x for x in parts if x['file']=='word/document.xml')['paragraphs']:
        t=p['text'];m=re.fullmatch(r'(\d+)\. (\S+) — (.+)',t)
        if m:current=m[2];continue
        m=re.fullmatch(r'Записей в рабочем составе: (\d+)\.',t)
        if m:
            actual=sum(len(byfamily[current,l]) for l in LANG.values());assert int(m[1])==actual;continue
        if ':' not in t or t.split(':',1)[0] not in LANG:continue
        name,content=t.split(':',1);lang=LANG[name];assert current
        entryids=[]; ptexts=content.split('Базовые формы:'); assert len(ptexts)<=2
        for n,chunk in enumerate(ptexts):
            for token in split_top(chunk):
                token=token.strip().rstrip('.')
                if token in ('','—'):continue
                m=re.fullmatch(r'(.+?)\s+\(([0-9.]+)(\*?)\)',token);assert m,(current,lang,token)
                role='base' if n else 'representative';word,ipm,star=m.groups()
                hits=[r for r in byfamily[current,lang] if r['current_role']==role and r['word']==word and Decimal(r['ipm'])==Decimal(ipm)]
                assert len(hits)==1,(current,lang,token,hits)
                rid=hits[0]['id'];seen.append(rid);entryids.append(memberships[rid]);
                assert bool(star)==('неполное покрытие' in hits[0]['ipm_scope']),(rid,star)
                add('visible_entries',{'id':uid('visible',rid),'membership_id':memberships[rid],'text':token,'ipm':ipm,'partial':bool(star),'role':role,'locator':p['locator']})
        coverage.append({'family_id':family[current],'language':lang,'active_count':len(byfamily[current,lang]),'visible_count':len(entryids),'membership_ids':entryids,'locator':p['locator']})
    expected={r['id'] for _,_,r,on in rows if on and r['current_role'] in ('base','representative')}
    assert set(seen)==expected and len(seen)==len(expected) and len(coverage)==140*6
    data['sources']=list(src.values());data['identifier_registry']=idmap;data['issues']=[{'id':uid('issue',i,x['code'],x['locator']),**x} for i,x in enumerate(issues)]
    # All entities are independently keyed; archives are retained as exact bytes.
    for name,rr in data.items():
        assert len({r['id'] for r in rr})==len(rr),name
        put(out/(name+'.jsonl'),b''.join(enc(r) for r in rr))
    put(out/'document_parts.json',enc(parts));put(out/'coverage.json',enc(coverage))
    put(out/'source_manifest.json',enc({'lock':lock,'registry_attributes':attrs,'embedded_files':manifest,'source_summary':summary,'dictionary_raw_bases':'not_reopened; historical extracts preserved','source_docx_sha256':lock['source_docx_sha256'],'tool_lock':tool_lock()}))
    # A conservative separate spelling index; it does not assert lexical identity.
    spelling=C.defaultdict(list)
    for r in data['lexemes']:spelling[r['language'],r['lemma_candidate']].append(r['id'])
    put(out/'spelling_index.jsonl',b''.join(enc({'language':k[0],'spelling':k[1],'lexeme_ids':v}) for k,v in sorted(spelling.items())))
    active_spelling={(r['language'],r['lemma_candidate']) for r in data['lexemes'] if ids[r['source_record_id']][3]}
    report={'source_revision':attrs['revision'],'scientifically_validated':False,'counts':{k:len(v) for k,v in sorted(data.items())},'active_rows':sum(on for _,_,_,on in rows),'removed_rows':sum(not on for _,_,_,on in rows),'active_distinct_spelling_keys':len(active_spelling),'active_distinct_original_labels':len({(r['language'],r['word']) for _,_,r,on in rows if on}),'active_roles':dict(C.Counter(r['current_role'] for _,_,r,on in rows if on)),'active_languages':dict(C.Counter(r['language'] for _,_,r,on in rows if on)),'archive_labels':len(labels)-len(family),'frequency_observed_source_rows':len(fq),'frequency_statuses':dict(C.Counter(r['status'] for r in data['frequency_records'])),'issue_counts':dict(C.Counter(x['code'] for x in issues)),'visible_records_matched':len(seen),'family_language_sections':len(coverage),'embedded_files_verified':len(manifest),'identity_resolution':'no confirmed production canonical/lemma IDs in source; no merges','source_status':'all 23 repository blob identities matched; raw corpus files not reloaded'}
    put(out/'report.json',enc(report))
    # Reference integrity (all internal links and source locators).
    verify(out)
    from validate_schema import validate_all
    validate_all(out)
    put(out/'SHA256SUMS.json',enc({p.name:sha(p.read_bytes()) for p in sorted(out.iterdir()) if p.is_file()}))
    return report

def verify(out):
    D={}
    for p in out.glob('*.jsonl'):
        if p.stem!='spelling_index':
            with p.open(encoding='utf-8') as f: D[p.stem]=[json.loads(s) for s in f]
    I={k:{x['id'] for x in v} for k,v in D.items()};
    for k,v in D.items():assert len(I[k])==len(v),k
    targets={'element_id':'elements','lexeme_id':'lexemes','sense_id':'senses','model_id':'models','membership_id':'memberships','correspondence_id':'correspondences','source_id':'sources','frequency_id':'frequency_records','family_id':'families','mapped_current_family_id':'families','family_label_id':None,'evidence_ids':'evidence','candidate_membership_ids':'memberships','example_membership_ids':'memberships'}
    def walk(v):
        if isinstance(v,dict):
            for k,x in v.items():
                if k in ('raw','raw_text'):continue
                if k in targets and x is not None:
                    dest=I['families']|I['archived_family_labels'] if k=='family_label_id' else I[targets[k]]
                    for a in x if isinstance(x,list) else [x]:assert a in dest,(k,a)
                elif isinstance(x,(dict,list)):walk(x)
        elif isinstance(v,list):
            for x in v:walk(x)
    for k,v in D.items():
        for r in v:walk(r)
    assert len(I['families'])==140 and len(D['visible_entries'])==len(D['representatives'])+sum(r['role']=='base' for r in D['memberships'])
    assert len({r['model_id'] for r in D['representatives']})==len(D['models'])==len(D['representatives'])
    for r in D['frequency_records']:
        assert r['ipm_min'] is None or r['ipm_max'] is None or Decimal(r['ipm_min'])<=Decimal(r['ipm_max'])
    return True

def main():
    p=argparse.ArgumentParser();p.add_argument('docx',type=Path);p.add_argument('output',type=Path);p.add_argument('--work',type=Path,required=True);p.add_argument('--resume',action='store_true');a=p.parse_args();lock=json.loads(LOCK.read_text());a.work.mkdir(parents=True,exist_ok=True)
    if a.output.exists():
        if not a.resume:raise SystemExit('output exists; use --resume to verify it')
        assert sha(a.docx.read_bytes())==lock['source_docx_sha256']; assert json.loads((a.output/'source_manifest.json').read_text())['tool_lock']==tool_lock(),'tool lock mismatch'; verify(a.output)
        from validate_schema import validate_all
        validate_all(a.output)
        sums=json.loads((a.output/'SHA256SUMS.json').read_text());assert all(sha((a.output/k).read_bytes())==v for k,v in sums.items());print((a.output/'report.json').read_text());return
    a.output.parent.mkdir(parents=True,exist_ok=True);stage=Path(tempfile.mkdtemp(prefix='.etalon-',dir=a.output.parent))
    try:
        report=build(a.docx,a.work,stage,lock);os.replace(stage,a.output);print(json.dumps(report,ensure_ascii=False,indent=2))
    finally:
        if stage.exists():shutil.rmtree(stage)
if __name__=='__main__':main()
