"""Non-admitting review of the 21 frozen source positions."""
from pathlib import Path
import argparse, collections, hashlib, json, os, re, shutil, sqlite3, tempfile

ROOT=Path(__file__).resolve().parent
REPORT=ROOT.parents[2]/'stage643-v181/ipm-cutoff-20261210/d402-national-pend-codependency/astra-29-scope-review.md'
PARENT='1ee6157a581de73e4eb1a34b61a7524e3844f5a1cf7cbb1179d64c77e9ab6581'
REPORT_HASH='bf270bcaab129f3b948c74652ffb7cfa47d9e75a49f7e373d612dfd0c7691ac3'
LOCKS={'cases.tsv':'c9623588520ed4ed409ce11788c1fb8cb8ea62ed5f3b0d93aab92808e502a02a',
       'routes.tsv':'72ec7f63dd8aedc6aef102977a83607235b311c1d75778d3061e3f9d7587eba7',
       'sources.tsv':'61d948e8a333d207e65856dc30d4d63ba0c5de0bd7809769407bbbff4bd421c1'}
KINDS=dict(family_supported=4,other_branch=1,definition_defect=2,meaning_open=8,path_open=6)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def ro(path):
    return path.resolve().as_uri()+'?mode=ro&immutable=1'


def dump(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))


def tab(name):
    if sha(ROOT/name)!=LOCKS[name]:
        raise ValueError(name)
    return [line.split('\t') for line in (ROOT/name).read_text(encoding='utf-8').splitlines()]


def populate(c,report):
    q=c.execute
    sections=re.split('^## ',report,flags=re.M)
    for section,kind,reason,remaining in tab('cases.tsv'):
        number=int(section)
        text=sections[number]
        assert text.startswith(section+'. ')
        k,src=re.search(r'`census_id=([0-9a-f]{64})`.*?`exact_source=(\[.*?\])`',text).groups()
        rows=q("""select r.census_id,r.slot,r.record_id,r.sense_index,n.source,n.reference,n.language
              from review r join national n using(census_id,slot) where section=?""",(number,)).fetchall()
        (cid,slot,line,offset,source,ref,lang),=rows
        ed,n,j,row_hash,dict_id=json.loads(src)
        assert k==cid and json.loads(src)==json.loads(source) and (line,offset)==(n,j)
        assert '#'+str(line)+':'+str(offset)+' ' in text.splitlines()[0]
        article='article:'+digest(dump([lang,ref,ed,n,row_hash]))
        reading='reading:'+digest(dump([article,j,dict_id]))
        q('insert into scope_finding values(?,?,?,?,?,?,?,?,?)',
          (cid,slot,number,kind,reason,remaining,article,reading,digest(text)))
        links=re.findall(r'\]\((https?://[^)]+)\)',text)
        assert links
        for ordinal,url in enumerate(links):
            q('insert into archive_reference values(?,?,?)',(number,ordinal,url))
    c.executemany('insert into reading_source values(?,?,?,?)',tab('sources.tsv'))
    c.executemany('insert into reading_attestation values(?,?,?)',[
        (7,4,'С. 13. Пример остановки собственной речи.'),
        (11,6,'С. 18. Понижение натяжения на границе фаз.'),
        (11,5,'Значение существительного Tensid.'),
        (22,8,'Boll, 1861, с. 24. Образование геологических слоёв.'),
        (22,16,'Геологическое значение 1a.'),
        (23,8,'Rast, Vulkane, 1980, с. 124. Способ выброса материала.'),
        (26,12,'Ива и ивовый прут.'),
        (26,13,'Применение прутьев в плетении.'),
        (26,14,'История названия ивы.'),
        (26,15,'Разграничение омонимов в исходной словарной традиции.')])
    counts=collections.Counter()
    for section,carrier,route,refs in tab('routes.tsv'):
        i=counts[section]
        q('insert into family_route values(?,?,?,?)',(section,i,carrier,route))
        for ref in refs.split(','):
            q('insert into route_source values(?,?,?)',(section,i,ref))
        counts[section]+=1


def check(c):
    q=c.execute
    assert q('pragma main.integrity_check').fetchall()==[('ok',)]
    assert not q('pragma main.foreign_key_check').fetchone()
    for name, in q("select name from parent.sqlite_master where type='table' union select 'catalogue' union select 'membership_register'"):
        for a,b in [('parent','main'),('main','parent')]:
            assert not q(f'select * from {a}.{name} except select * from {b}.{name}').fetchone(),name
        assert q('select count(*) from parent.'+name).fetchone()==q('select count(*) from main.'+name).fetchone()
    assert dict(q('select kind,count(*) from scope_review group by kind'))==KINDS
    assert not q('select census_id,slot,section from review except select census_id,slot,section from scope_review').fetchone()
    assert not q('select section from scope_review except select section from archive_reference').fetchone()
    assert not q("select 1 from scope_review where model is not null or prior_status<>'undecided'").fetchone()
    assert q('select count(distinct reading_key),count(distinct article_key) from supported_reading').fetchone()==(4,3)
    assert q('select count(distinct reading_key) from scope_review').fetchone()==(21,)
    assert dict(q('select section,count(*) from family_route group by section'))=={7:2,11:2,22:3,23:3}
    assert not q('select section,ordinal from family_route except select section,ordinal from route_evidence').fetchone()
    assert not q('select section from supported_reading except select section from reading_attestation').fetchone()
    assert not q('select id from reading_source except select source_id from route_source except select source_id from reading_attestation').fetchone()
    assert not q('select 1 from membership_register where active=0 and model is not null').fetchone()


def build(parent,dest,dry,report_path=REPORT):
    if not __debug__ or sha(parent)!=PARENT:
        raise ValueError('D420 lock')
    report=report_path.read_text(encoding='utf-8').rstrip()+'\n'
    if digest(report)!=REPORT_HASH:
        raise ValueError('review file')
    if dest.exists():
        raise FileExistsError(dest)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        path=Path(tmp)/'index.db'
        shutil.copyfile(parent,path)
        c=sqlite3.connect(path,uri=True)
        try:
            c.execute('pragma foreign_keys=on')
            c.execute('attach ? as parent',(ro(parent),))
            c.executescript((ROOT/'schema.sql').read_text(encoding='utf-8'))
            populate(c,report)
            check(c)
            counts={t:c.execute('select count(*) from '+t).fetchone()[0] for t in
                'scope_finding scope_sources archive_reference family_route reading_source reading_attestation route_source supported_reading catalogue membership_register entry model family national'.split()}
            c.commit()
        finally:
            c.close()
        result=dict(counts=counts,kinds=KINDS,parent=PARENT,sha256=sha(path),sqlite=sqlite3.sqlite_version,
                    files=LOCKS,report=REPORT_HASH,schema=sha(ROOT/'schema.sql'))
        if not dry:
            os.link(path,dest)
        return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dry-run',action='store_true')
    p.add_argument('--report',type=Path,default=REPORT)
    p.add_argument('parent',type=Path)
    p.add_argument('dest',type=Path)
    args=p.parse_args()
    print(dump(build(args.parent,args.dest,args.dry_run,args.report)))
