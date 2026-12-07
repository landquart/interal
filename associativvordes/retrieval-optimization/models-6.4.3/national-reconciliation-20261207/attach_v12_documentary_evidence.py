#!/usr/bin/env python3
"""Attach exact word/POS/locus evidence, not candidate admissions or scores."""
import argparse, hashlib, json, os, re, shutil, sqlite3, tempfile
from html.parser import HTMLParser
from pathlib import Path
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon, digest, require

BASE={'less':'84008015aa672732b1c20add904c130822e717968b39950377451c2ae315c6b6',
      'cond':'99d3cc0adf9c292ed0de551a7fffad1b1aeaf6fcaa20b8485dca2dd3c0c22c69'}
TABLE='stage643_v12_documented_de_comparisons'
D='https://www.duden.de/rechtschreibung/'
M='stage643:model:'
A={
 'Dignitar':('noun','dign:de:latin-pivot:dignitas','clerical-dignitary',{'Dignitar':('geistlicher Würdenträger','zu lateinisch dignitas')}),
 'extraordinär':('adj','ordin:de:latin-pivot:ordinarius','extraordinary',{'extraordinaer':('außergewöhnlich, außerordentlich','und ordinarius')}),
 'präjudiziell':('adj','judic:de:prefix:before:prae','law-and-precedent',{'praejudiziell':('als Präjudiz (1) dienend','spätlateinisch praeiudicialis'),'Praejudiz':('aus: prae','und iudicium')}),
 'Grazie':('noun','grat:de:latin-pivot:gratia','mythological-and-grace-readings',{'Grazie_Goettin':('Göttinnen der Anmut','Anmut, Liebreiz','lateinisch gratia')}),
 'propositional':('adj','pon:de:prefix:forward:pro','propositional-content',{'propositional':('die Proposition (3) betreffend',),'Proposition':('Inhalt eines Satzes','von: proponere')}),
 'Textilfaser':('noun','tex:de:latin-pivot:textilis','textile-fibre',{'Textilfaser':('Bedeutung ⓘ textile Faser',),'textil':('lateinisch textilis',)}),
 'Textilchemie':('noun','tex:de:latin-pivot:textilis','textile-chemistry',{'Textilchemie':('Verarbeitung textiler Rohstoffe',),'textil':('lateinisch textilis',)}),
 'Vakuumdestillation':('noun','vac:de:latin-pivot:vacuus','reduced-pressure-distillation',{'Vakuumdestillation':('Destillation bei vermindertem Gasdruck',),'Vakuum':('substantiviertes Neutrum von lateinisch vacuus',)}),
 'Vakuumglocke':('noun','vac:de:latin-pivot:vacuus','physical-bell-jar',{'https://www.uni-giessen.de/de/fbz/fb07/fachgebiete/physik/institute/zentral/exphysa/demoexp/abc/vakuumklingel':('Vakuumglocke','Luft'),'Vakuum':('substantiviertes Neutrum von lateinisch vacuus',)}),
 'Vakuumröhre':('noun','vac:de:latin-pivot:vacuus','electrotechnical-vacuum-tube',{'Vakuumroehre':('Bedeutung ⓘ Elektronenröhre',),'Elektronenroehre':('luftleerer Glas- oder Metallkolben',),'Vakuum':('substantiviertes Neutrum von lateinisch vacuus',)}),
 'eruptiv':('adj','rup:de:prefix:out:ex','geological',{'eruptiv':('durch Eruption (1) entstanden',),'Eruption':('vulkanischer Ausbruch','lateinisch eruptio'),'https://logeion.org/erumpo':('ē-rumpo',)}),
}
class Parse(HTMLParser):
    def __init__(self): super().__init__(); self.body=[]
    def handle_data(self,s):
        if s.strip(): self.body.append(s.strip())
def sha(b): return hashlib.sha256(b).hexdigest()
def evidence(spec,p):
    loc=[]
    for head,tokens in spec.items():
        url=head if head.startswith('https://') else D+head
        f=p/(sha(url.encode())+'.html')
        require(f.exists(),'missing exact source content '+url)
        raw=f.read_bytes(); a=Parse();a.feed(raw.decode()); t=' '.join(a.body)
        t=re.sub(r'\s+',' ',t.replace('\u00ad',''))
        require(all(s in t for s in tokens),'exact source locus not found '+url+': '+repr(tokens))
        loc.append(dict(url=url,source_sha256=sha(raw),loci=[sha(s.encode()) for s in tokens]))
    return loc

def make(index,queue,sources,lane):
    found={}
    for q in load(queue):
        if q['kind']!='external' or q['language']!='de':continue
        ref=q['reference'] or ''
        w,sep,pos=ref.partition('\t')
        if not sep or w not in A: continue
        p,m,s,spec=A[w]
        if pos!=p or M+m!=q['model'] or not any(o.get('word')==w for o in q['possible_origins']): continue
        k=(q['model'],ref,'dictionary-locus:de:'+s)
        require(k not in found,'ambiguous original comparison key '+repr(k))
        found[k]=dict(model_scope=q['model'],exact_reference=ref,word=w,reading=s,language='de',pos=pos,
                      original_comparison_sha256=sha(canon(q).encode()),original_frequency_upper=q['F_upper'],
                      source_proofs=evidence(spec,sources),scope_only=True,rank_changed=False,
                      lexical_identity_joined=False,other_readings_held=True,membership_unchanged=True,frequency_unchanged=True)
    out={}
    with sqlite3.connect(index.resolve().as_uri()+'?mode=ro',uri=True) as db:
        for (m,ref,s),item in found.items():
            raw=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
            if not raw: continue
            pool=json.loads(raw[0])
            matching=[x for x in pool['recorded_competitors'] if x[0]=='external' and x[1]==ref]
            if not matching: continue
            require(len(matching)==1 and matching[0][-1]==item['original_frequency_upper'],'exact current reference changed')
            out[(m,ref,s)]=item|{'current_pool_sha256':sha(raw[0].encode()),'current_edge':matching[0]}
    return out

def apply(index,out,rows):
    require(not out.exists(),'already exists')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite'
        shutil.copyfile(index,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?)',[(*k,canon(rows[k])) for k in sorted(rows)])
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args()
    idx=a.root/'national/live-v11'/f'{a.lane}.sqlite'
    q=a.root/'pos'/f'queue-{a.lane}'/'remaining-recorded-competitors.jsonl.gz'
    require(digest(idx)==BASE[a.lane],'wrong V11 checkpoint')
    rows=make(idx,q,a.root/'national/v12-proof',a.lane)
    require(rows,'no current scoped evidence')
    out=a.out/f'{a.lane}.sqlite'; apply(idx,out,rows)
    result=dict(lane=a.lane,input_sha256=BASE[a.lane],queue_sha256=digest(q),output_sha256=digest(out),
                evidence=[rows[k] for k in sorted(rows)],distinct_heads=len({x['word'] for x in rows.values()}),
                comparison_links=len(rows),membership_changes=0,frequency_changes=0,rank_changes=0)
    (a.out/f'{a.lane}.json').write_text(canon(result)+'\n')
    print(canon({k:v for k,v in result.items() if k!='evidence'}))
