#!/usr/bin/env python3
"""Offline GLeMM development reading probe; distinct from JS identity acceptance."""
import argparse, bz2, collections, hashlib, io, json, re, unicodedata as u, zipfile
from pathlib import Path
LANG={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'}
POS={'N':'noun','V':'verb','A':'adjective','J':'adjective','D':'adverb','R':'adverb'}
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(s):return u.normalize('NFC',s).lower()
def loose(s):return u.normalize('NFC',''.join(c for c in u.normalize('NFD',norm(s)) if not u.category(c).startswith('M')))
def clean(s):return ' '.join(re.findall(r'[^\W_]+',norm(s)))
def overlap(a,b):
    a,b=set(clean(a).split()),set(clean(b).split())
    return len(a&b)/len(a|b) if a and b else 0
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--development',type=Path,required=True)
    p.add_argument('--labels',type=Path,default=Path(__file__).with_name('glemm-reading-labels.json'))
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    labels=json.loads(a.labels.read_bytes()); raw=a.development.read_bytes()
    if a.development.suffix=='.json':
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='e1e0f43f653717b9db7e92ba0061e41930870c54'
        rows=json.loads(raw)['rows']
        assert all(r['role']=='development_diagnostic' for r in rows)
        raw=('\n'.join('\t'.join([r['id'].split(':')[-1],r['language'],r['lemma'],r['pos'],r['sense']]) for r in rows)+'\n').encode()
    assert sha(raw)==labels['queryProjectionSHA256']
    assert sha(a.archive.read_bytes())==labels['archiveSHA256']
    rows=[x.split('\t') for x in raw.decode().splitlines()];assert len(rows)==93
    q=collections.defaultdict(list)
    for i,l,w,p,g in rows:q[(l,loose(w))].append(i)
    stats={i:collections.Counter() for i,*_ in rows};result=collections.defaultdict(list)
    hashes={i:hashlib.sha256() for i,*_ in rows};count={}
    with zipfile.ZipFile(a.archive) as z:
        manifest=json.loads(z.read('source-lock.json'))
        for source in manifest['artifacts']:
            path=source['path'];l=LANG[source['language']];content=z.read(path)
            assert len(content)==source['bytes'] and sha(content)==source['sha256']
            n=0
            with bz2.BZ2File(io.BytesIO(content)) as f:
                h=f.readline().decode().rstrip('\r\n').split('\t')
                for line,rawrow in enumerate(f,2):
                    n+=1;v=rawrow.decode().rstrip('\r\n').split('\t');assert len(v)==len(h)
                    for side,j in ((1,0),(2,2)):
                        for i in q.get((l,loose(v[j])),()):
                            st=stats[i];st['observations']+=1;st['side'+str(side)]+=1
                            if side==2 and len(v)>7 and v[7].strip():
                                st['definitionSlots']+=1
                                result[i].append({'artifact':source['id'],'sha256':source['sha256'],'line':line,'rawSha256':sha(rawrow),'lemma1':v[0],'pos1':v[1],'lemma2':v[2],'pos2':v[3],'definition':v[7]})
                            hashes[i].update(f'{source["id"]}\t{line}\t{side}\t{sha(rawrow)}\n'.encode())
            count[source['id']]=n
    assert sum(count.values())==2802615
    coverage={}
    for i,l,w,p,g in rows:
        v=coverage.setdefault(l,collections.Counter());v['cases']+=1;v['withCandidates']+=bool(stats[i]['observations']);v['withDefinitions']+=bool(stats[i]['definitionSlots']);v['observations']+=stats[i]['observations'];v['definitionSlots']+=stats[i]['definitionSlots']
    assert {i for i,v in result.items() if v}==set(labels['rows'])
    queries={i:(l,w,p,g) for i,l,w,p,g in rows}
    methods=['formal','context','dictionary','hybrid']
    totals={m:collections.Counter() for m in methods};bylang={l:{m:collections.Counter() for m in methods} for l in LANG.values()};counts=collections.Counter();details=[]
    for i,r in labels['rows'].items():
        l,w,p,g=queries[i];c=result[i];assert set(str(x['line']) for x in c)==set(r['labels']);candidates=[]
        for x in c:
            label=r['labels'][str(x['line'])];counts[label]+=1
            exact=u.normalize('NFC',w)==u.normalize('NFC',x['lemma2'])
            case=norm(w)==norm(x['lemma2'])
            po=0 if x['pos2'] not in POS else 1 if POS[x['pos2']]==p else -1
            cx=(int(clean(r['target'])==clean(x['definition'])),overlap(r['target'],x['definition']))
            vectors={'formal':(int(exact),int(case)),'context':(*cx,po),'dictionary':(po,),'hybrid':(po,*cx,int(exact),int(case))}
            candidates.append((x,label,vectors))
        row={'id':'et32:case:'+i,'language':l,'labels':dict(collections.Counter(y for _,y,_ in candidates)),'top':{}}
        for m in methods:
            top=max(v[m] for _,_,v in candidates);winners=[y for _,y,v in candidates if v[m]==top];s=collections.Counter(winners);row['top'][m]=dict(s)
            for dest in [totals[m],bylang[l][m]]:
                dest['queries']+=1;dest['topSlots']+=len(winners);dest['topCompatible']+=s['P'];dest['topIncompatible']+=s['N'];dest['topUncertain']+=s['U'];dest['queriesWithCompatible']+=any(y=='P' for _,y,_ in candidates);dest['queriesWithCompatibleAtTop']+=bool(s['P']);dest['queriesWithIncompatibleAtTop']+=bool(s['N']);dest['topTieQueries']+=len(winners)>1
        details.append(row)
    report={'scope':'all 58 available GLeMM definition slots for 93 previously reviewed development queries; compatibility diagnostics only; not scientific identity accuracy; hand translations of non-English target glosses are post-hoc','labels':dict(counts),'methods':totals,'byLanguage':bylang,'details':details,'confirmedIdentityAlignments':0,'independentTest':False,'productionChanged':False}
    receipt={'archiveSha256':labels['archiveSHA256'],'queryProjectionSha256':labels['queryProjectionSHA256'],'records':count,'byLanguage':coverage,'cases':[{'id':'et32:case:'+i,'language':l,'lemma':w,'counts':stats[i],'digest':hashes[i].hexdigest()} for i,l,w,p,g in rows]}
    a.output.mkdir(parents=True,exist_ok=False)
    for name,obj in [('coverage.json',receipt),('definitions.local.json',result),('reading-results.json',report)]:
        (a.output/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'coverage':coverage,'labels':report['labels'],'methods':report['methods']},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
