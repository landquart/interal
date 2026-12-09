"""D150: pinned full-queue source joins; never infer sense frequency."""
import collections, gzip, hashlib, json, re, sys, unicodedata
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
LOCKS={
'en':[('bnc-clean2.lemmatized_spacy_ipm6.json','2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'),('hermit_2016_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json','e196731638caafd1dc26c1cdfc14b7042204ba7b9bbf075a99c9b1c05679b89d'),('hermit_2018_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json','f2457a009c364a82bc6e43b30d591e5fd99f43ef8a763ed7fdba5a9eab7abc50'),('sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json','4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b')],
'de':[('deu_lemma_rank_word_ipm_corrected.json','ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a'),('dlexdb.lemma.cleaned_ipm6.json','250342bb0f61447f955253ae2d7941c6507c0bbd81d449ff3f08e49ffc701cd4'),('hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json','9a316d6dbba603f5765ff05f088a553aad4a15bd68a9fb70191290ff6e3278d2'),('sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json','3f2ff24991667137c9b7b656d1572c435e236b15e900b9bd3aefbf36265bd289')]}
SUB=[('en',2016,'188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800',955213,534751689,1),('en',2018,'7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506',1656996,690871569,2),('de',2018,'a5fc13f4efaaf70fd9226d11295fd3cd4c2264852ee1fad22c0abaf64acec8dc',1157685,155349177,2)]
LOOK={'en':'8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05','de':'0c0f5dac443205e90e0a38538b012b04333d88f8982cb82785caa8d1d0637884'}
WEB=[('en','uk','d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4','fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb',10938989,2128165157,1774340186),('de','de','1618a9b61e78e191000fa4fdca96416ff9df5dbd8086a28a34ce035eb018f60c','0c18eca29f31c1999fbfb84995ae32c925bc26b064862c79242b779791780a3d',14793403,1627169557,1146309487)]
QUEUE='b69f404f1654ba6546c42507e1fa65c6e17c3fc26e10e2dbdbdcd913b45f7015'
def check(ok,msg):
    if not ok: raise ValueError(msg)
def pin(p,h):
    with p.open('rb') as f: check(hashlib.file_digest(f,'sha256').hexdigest()==h,'wrong input '+str(p))
def norm(w): return unicodedata.normalize('NFC',w).lower()
def ipm(n,d): return (D(n)*1000000/D(d)).quantize(D('0.000001'),rounding=ROUND_HALF_UP)
def dump(o): return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n'
def run(queue,locked,orig,member_bytes):
    pin(queue,QUEUE)
    scopes=[json.loads(s) for s in queue.read_text().splitlines()]
    check(len(scopes)==46 and len({dump(s['scope_key']) for s in scopes})==46,'scope mismatch')
    words={l:sorted({norm(s['reference'].split('\t')[0]) for s in scopes if s['language']==l}) for l in LOCKS}
    check(sum(map(len,words.values()))==38,'head mismatch')
    obs={l:{w:{} for w in ws} for l,ws in words.items()}
    for l,files in LOCKS.items():
        for i,(name,h) in enumerate(files):
            p=locked/l/name; pin(p,h)
            for w in words[l]: obs[l][w][str(i)]={'retained':[]}
            data=json.loads(p.read_bytes(),parse_float=D)
            for rank,row in data.items():
                for w,v in row.items():
                    if norm(w) in obs[l]: obs[l][norm(w)][str(i)]['retained'].append([rank,w,str(v)])
            del data
    def compare(l,i,w,n):
        retained=obs[l][w][str(i)]['retained']
        if retained: check(len(retained)==1 and D(retained[0][2])==n,'retained mismatch '+l+' '+w+' '+str(i))
    for l,y,h,rows,den,i in SUB:
        p=orig/f'{y}-{l}.txt'; q=orig/f'{l}.lookup.gz';pin(p,h);pin(q,LOOK[l])
        lex=json.loads(gzip.decompress(q.read_bytes())); counts=collections.Counter(); loci=collections.defaultdict(list); total=0
        extra='\u0132\u0133\u01f1\u01f2\u01f3\u207f' if l=='en' else ''
        valid=lambda w:len(w)<=45 and w.isalpha()
        for j,line in enumerate(p.open(encoding='utf-8',errors='ignore'),1):
            w,n=line.rstrip().rsplit(maxsplit=1);w=w.lower().strip();n=int(n)
            if not valid(w):continue
            v=lex.get(w) or w
            if isinstance(v,(list,tuple)):v=v[0] if v else w
            v=str(v).lower().strip()
            if not valid(v):v=w
            total+=n
            k=v if v.isascii() else ''.join(unicodedata.normalize('NFKC',c) if ('\ufb00'<=c<='\ufb06' or '\uff01'<=c<='\uff5e' or c in extra) else c for c in v)
            if k in obs[l]:counts[(k,v)]+=n;loci[k].append([j,w,v,n])
        check((j,total)==(rows,den),'subtitle census mismatch')
        for w in words[l]:
            pieces={v:n for (k,v),n in counts.items() if k==w}; value=sum((ipm(n,den) for n in pieces.values()),D(0));compare(l,i,w,value)
            obs[l][w][str(i)].update(raw_loci=loci[w],raw_bucket_count=sum(pieces.values()),raw_bucket_ipm=str(value),raw_denominator=den,raw_rows=rows,raw_sha256=h,raw_kind='historical_lookup_bucket_before_exclusions')
    for l,name,h,bodysha,rows,total,den in WEB:
        p=orig/f'{name}.7z';pin(p,h);rest=b'';nr=nt=0;body=hashlib.sha256();loci=collections.defaultdict(list)
        P=' \t\n\r.,;:!?()[]{}<>"«»`';valid=re.compile(r"[a-z]+(?:[-'][a-z]+)*\Z" if l=='en' else r"[a-zäöüß]+(?:[-'][a-zäöüß]+)*\Z");repeat=re.compile(r"([aeiouy])\1\1|^www|xxx|n't$" if l=='en' else r"([aeiouäöüh])\1\1|^www")
        for chunk in member_bytes(p):
            body.update(chunk);lines=(rest+chunk).split(b'\n');rest=lines.pop()
            for line in lines:
                a,b=line.rstrip(b'\r').split(b'\t',1);n=int(a);nr+=1;nt+=n
                w=b.decode('latin1');v=w.lower();x=(v if v.isascii() else unicodedata.normalize('NFKC',v)).strip().strip(P)
                if x not in obs[l]:continue
                eligible=bool(valid.fullmatch(x) and (len(x)>1 or (l=='en' and x in {'a','i'})) and x.count('-')<=3 and x.count("'")<=2 and len(x)<=(36 if l=='en' else 42) and not repeat.search(x))
                if n==1 and x.count('-')>=3:eligible=False
                if l=='de' and ((x.startswith('ü') and not x.startswith(('üb','üpp'))) or (x.count('-')>=2 and sum(len(y)==1 for y in x.split('-'))>=2)):eligible=False
                loci[x].append([nr,w,n,eligible])
        check(not rest.strip() and (nr,nt,body.hexdigest())==(rows,total,bodysha),'web census mismatch')
        for w in words[l]:
            n=sum(r[2] for r in loci[w] if r[3]);retained=obs[l][w]['3']['retained'];check(bool(retained)==(n>=100),'web cutoff mismatch '+w);compare(l,3,w,ipm(n,den))
            obs[l][w]['3'].update(raw_loci=loci[w],raw_bucket_count=n,raw_bucket_ipm=str(ipm(n,den)),raw_denominator=den,raw_rows=rows,raw_sha256=bodysha,raw_kind='original_eligible_lemma_bucket_before_min100')
    return {'schema':'stage643-v181-d150-all-residual-frequency-joins/1','queue_sha256':QUEUE,'scope_count':len(scopes),'head_count':sum(map(len,words.values())),'source_head_joins':sum(len(v)*4 for v in words.values()),'scope_source_joins':len(scopes)*4,'source_locks':LOCKS,'scopes':[{'scope_key':s['scope_key'],'language':s['language'],'reference':s['reference'],'head_key':norm(s['reference'].split('\t')[0]),'typed_ipm':None,'prior_gate':s['next_gate']} for s in scopes],'observations':obs,'canonical_writes':0,'closed_scopes':0,'absence_is_not_semantic_zero':True}
if __name__=='__main__':
    root,queue,locked,orig,out=map(Path,sys.argv[1:]);sys.path.insert(0,str(root));from read_public_7z import member_bytes
    out.write_text(dump(run(queue,locked,orig,member_bytes)),encoding='utf-8')
