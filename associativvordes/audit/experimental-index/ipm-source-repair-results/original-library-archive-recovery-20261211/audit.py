import csv, gzip, hashlib, io, json, lzma, re, sys, unicodedata, zipfile
from collections import Counter, defaultdict
from pathlib import Path

src=Path(sys.argv[1]); targets=Path(sys.argv[2]); output=Path(sys.argv[3])
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def git_blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def norm(s): return unicodedata.normalize('NFC', s.casefold().replace('\xad','')).strip()
def diag(s): return ''.join(c for c in unicodedata.normalize('NFD',norm(s).replace('œ','oe')) if c.isalnum() and not unicodedata.combining(c))
def russian(prefix, names):
    p=next(src.glob(prefix+'*.tsv.xz')); zpath=next(src.glob(prefix+'*.zip'))
    exact, variants = defaultdict(list), defaultdict(list)
    wanted=set(map(norm,names)); aliases=set(map(diag,names)); raw_rows=0; raw_count=0; raw_keys=set()
    with lzma.open(p,'rt',encoding='utf8') as f:
        for i,line in enumerate(f,1):
            token,*counts=line.rstrip('\r\n').split('\t'); word,sep,pos=token.rpartition('_'); word=word if sep else token; w=norm(word)
            raw_rows+=1; raw_count+=int(counts[0]); raw_keys.add(w)
            if w in wanted: exact[w].append([i,token,*counts])
            if diag(w) in aliases: variants[diag(w)].append([i,token,*counts])
    z=zipfile.ZipFile(zpath); clean={}; clean_hashes={}
    for name in z.namelist():
        if not name.endswith('.json'):continue
        b=z.read(name); clean_hashes[name]={'sha256':hashlib.sha256(b).hexdigest(),'git_blob':git_blob(b)}
        if 'recommended' not in name: clean={norm(k):v for row in json.loads(b).values() for k,v in row.items()}
    return {'source_sha256':digest(p),'archive_sha256':digest(zpath),'raw_rows':raw_rows,'raw_total_count':raw_count,'cleaned_keys':len(clean),'cleaned_hashes':clean_hashes,'raw_simple_cyrillic_missing_from_cleaned':sum(1 for w in raw_keys-clean.keys() if re.fullmatch('[а-яё]+(?:-[а-яё]+)*',w)),'target_records':len(names),'unique_target_heads':len(wanted),'exact_target_records':sum(bool(exact.get(norm(w))) for w in names),'diagnostic_target_records':sum(bool(variants.get(diag(w))) for w in names),'cleaned_target_records':sum(norm(w) in clean for w in names),'exact_matches':dict(exact),'diagnostic_matches':dict(variants),'cleaning_report':z.read('cleaning_report.csv').decode()}

def french(names):
    p=src/'Interal_frequency_audit.zip'; z=zipfile.ZipFile(p); counts=Counter(); exact=[]; variants=[]; wanted=set(map(norm,names)); aliases=set(map(diag,names))
    for f in ('accepted_source_rows.tsv.gz','excluded_or_unresolved.tsv.gz'):
        with gzip.GzipFile(fileobj=z.open(f)) as g:
            for row in csv.DictReader(io.TextIOWrapper(g,encoding='utf8'),delimiter='\t'):
                if row['source']!='wikipedia':continue
                counts[f]+=1
                forms=[row['source_lemma'],row.get('output_lemma','')]
                if any(norm(w) in wanted for w in forms):exact.append([f,row])
                if any(diag(w) in aliases for w in forms):variants.append([f,row])
    m=json.loads(z.read('metrics.json'))
    return {'archive_sha256':digest(p),'archive_testzip':z.testzip(),'targets':names,'row_counts':dict(counts),'raw_source_id_count':m['raw_lexik']['id_count'],'row_coverage_equals_source_id_count':sum(counts.values())==m['raw_lexik']['id_count'],'exact_matches':exact,'diagnostic_matches':variants,'input_hashes':m.get('input_hashes')}

rnc=targets.read_text().strip().split('|'); ruwac=['ридикюльный','ридикюльно','альтер эго','капасите','капаситет']; lexik=['transvestite','pulmonologie','adrénalectomie','plurinationalité','préterintentionnel']
h=2166136261
for c in '|'.join(rnc):h=((h^ord(c))*16777619)&0xffffffff
assert len(rnc)==620 and len(set(rnc))==567 and h==0x034c2dda
result={'target_snapshot':'bad51dc8d8ea620ab7d8a474740f27d8672eb1ad','rnc_target_blob':'4222bfb2048195329a97f34062d8d5645982c1ad','rnc_target_head_sequence_fnv1a32':f'{h:08x}','rnc':russian('rnc',rnc),'ruwac':russian('ruwac',ruwac),'lexik':french(lexik)}
assert result['rnc']['cleaned_hashes']['rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json']['git_blob']=='a82fc72b9f4f04a93f7ab112e033a5c624bd4804'
assert result['ruwac']['cleaned_hashes']['ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json']['git_blob']=='7226c5bd8c077fcacc5986572e29fda79fb623f9'
assert result['lexik']['row_coverage_equals_source_id_count']
output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
