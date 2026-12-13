"""Reproduce the two development extracts from the locked original files."""
from pathlib import Path
import gzip,hashlib,sqlite3,json,sys
V25='43f84c544a47c17993f2e11ef9e4ebc50151896588b35f67f28b917ec29e7081'
PARENT='c0a4b06582e8025cfee3e6f0ecbff12217d4c2ec50d01aab8021303a3eec32b4'
GERMAN='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
STRUCTURE='99f95456295931b05c80cd003d2a0886ae1d314253d8110d3e48f6317a01792e'
GER_EXTRACT='1e7879eada54c485436aed8d564961612269c8db1d0afa3e68877da596cdf848'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def dump(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def save(out,data,expected):
    raw=dump(data).encode()
    got=hashlib.sha256(raw).hexdigest()
    if got!=expected:raise ValueError(got)
    with out.open('xb') as f:f.write(gzip.compress(raw,mtime=0))
    print(got)
def extract(v25,parent,out):
    if not __debug__ or sha(v25)!=V25 or sha(parent)!=PARENT:raise ValueError('input lock')
    c=sqlite3.connect(ro(v25),uri=True)
    q=c.execute
    q('attach ? as dev',(ro(parent),))
    result=dict(source=V25,parent=PARENT,decisions=[],corrections=[],alias=[],archive=[],intake=[],evidence=[],notes=[])
    for row in q("""select d.id,d.entry_id,d.status,d.family_id,e.language,e.word,e.lexeme_id,e.sense_id,
      d.payload,e.payload,o.id,o.payload from owner_decision d join owner_entry e on e.id=d.entry_id
      left join owner_confirmed_membership o on o.decision_id=d.id order by d.id"""):
        did,entry,status,f,lang,w,l,s,dtext,etext,oid,otext=row
        e=json.loads(etext);d=json.loads(dtext)
        assert q('select 1 from dev.family where id=?',(f,)).fetchone()
        assert (status=='eligible')==(oid is not None) and status in ('eligible','excluded')
        original=e.get('archive_membership_id')
        corr=d.get('correspondence')
        if oid:
            o=json.loads(otext)
            assert (o['authority'],o['owner_decision'],o['lexeme_id'],o['sense_id'],o['scope'])==('owner_explicit',did,l,s,f)
            assert (f,lang,w,l,s)==q('select family_id,language,word,lexeme_id,sense_id from owner_confirmed_membership where id=?',(oid,)).fetchone()
            assert (f,lang,w,l,s)==q("""select family,language,word,lexeme,sense from dev.catalogue c
              join dev.owner_link x on c.id=x.target_id where x.owner_id=?""",(oid,)).fetchone()
            original=o.get('archive_membership_id')
            corr=o.get('approved_correspondence') or corr
            reading=o['source_reading']
        else:
            assert not q('select 1 from dev.catalogue where family=? and language=? and lexeme=? and sense=?',(f,lang,l,s)).fetchone()
            reading=None
        result['decisions'].append([did,entry,status,f,lang,w,l,s,oid,original,corr,dump(reading) if reading else None,h(dtext),h(etext),h(otext) if otext else None])
    for key,status,p in q('select * from stage642_current_correction order by target'):
        x=json.loads(p)
        assert x['target']==key and x['status']==status
        if status.startswith('owner_'):assert q('select id from dev.history where id=?',(key,)).fetchone()
        if x.get('active_replacement'):assert q('select id from dev.intake where id=?',(x['active_replacement'],)).fetchone()
        result['corrections'].append([key,status,p,h(p)])
    for key,head,p in q('select * from stage642_source_alias_binding order by id'):
        x=json.loads(p)
        assert not x['new_membership'] and x['lexical_head_ref']==head
        assert q('select id from dev.family where id=?',(x['family'],)).fetchone()
        result['alias'].append([key,head,x['word'],x['language'],x['family'],x['relation'],x['head_lemma'],x['archive_lexeme_id'],x['target_sense_id'],x['exact_reading'],x['decision_id'],dump(x['source_locus']),dump(x['evidence_ids']),h(p)])
    for key,p in q('select * from stage642_archive_family_binding order by id'):
        x=json.loads(p)
        assert q('select language,word,lexeme,sense from dev.history where id=?',(key,)).fetchone()==tuple(x[k] for k in ('language','word','lexeme_id','sense_id'))
        result['archive'].append([key,x['archive_family'],x['family'],x['status'],x['reason'],h(p)])
    evidence=set()
    for i,f,lang,w,l,s,head,did,ev,loc,pos,raw,status,dt in q("""select i.id,i.family,i.language,i.word,i.lexeme,i.sense,i.head,i.decision_id,i.evidence_ids,i.source_loci,i.pos,e.payload,d.status,d.payload
      from dev.intake i join stage642_experimental_membership e on e.id=i.id
      join stage642_membership_decision d on d.id=i.decision_id order by i.id"""):
        x=json.loads(raw)
        assert [i,f,lang,w,l,s,head,did,pos]==[x.get(k) for k in ('id','family','language','word','lexeme_id','sense_id','lexical_head_id','decision_id','pos')]
        assert x['source_loci']==json.loads(loc) and x['evidence_ids']==json.loads(ev)
        g=x['gloss']
        if isinstance(g,dict):
            assert 'exact_source_slot' in g
            g=None
        result['intake'].append([i,did,status,dump(g) if g else None,h(raw),h(dt)])
        evidence.update(x['evidence_ids'])
    for k in sorted(evidence):
        p=q('select payload from stage642_membership_evidence where id=?',(k,)).fetchone()[0]
        x=json.loads(p);ref=x.get('ref',{})
        assert x['id']==k and '/' not in str(ref.get('file',''))
        result['evidence'].append([k,x.get('kind'),ref.get('file'),ref.get('file_sha256'),ref.get('row'),ref.get('row_sha256'),h(p)])
    for mid,word,language,loc,ev in q("""select m.id,m.word,m.language,m.source_loci,i.evidence_ids
      from dev.missing_reading m join dev.intake i on m.id=i.id order by m.id"""):
        ids=json.loads(ev)
        assert len(ids)==1
        x=json.loads(q('select payload from stage642_membership_evidence where id=?',(ids[0],)).fetchone()[0])
        assert (word,language,json.loads(loc))==(x['word'],x['language'],[x['locus']])
        r=x['record']
        result['notes'].append([mid,ids[0],r.get('explicit_component') or r.get('carrier'),r.get('reason') or r['documentary_alignment']])
    c.close()
    save(out,result,STRUCTURE)
LINES={51406:'Glaskörper',62709:'Oberkörper',77433:'Fremdkörper',
111501:'Dampflokomotive',132678:'Schwellkörper',398335:'Elektrolokomotive',
471748:'Sonnenaktivität',638689:'Körperhälfte',873449:'Körpermaß',
961510:'körpereigen',1071916:'maniküren',1182798:'Kreissegment'}
def german(raw,parent,out):
    if not __debug__ or sha(raw)!=GERMAN or sha(parent)!=PARENT:raise ValueError('input lock')
    q=sqlite3.connect(ro(parent),uri=True).execute
    needed={}
    for k,i,ref,s in q("select census_id,slot,reference,source from national where language='de' order by 1,2"):
        edition,n,j,hsh,_=json.loads(s)
        assert edition==GERMAN
        needed.setdefault(n,[]).append((k,i,ref,j,hsh))
    check=[];cross=[]
    with gzip.open(raw) as f:
        for n,b in enumerate(f,1):
            if n not in needed and n not in LINES:continue
            a=json.loads(b);linehash=hashlib.sha256(b.rstrip(b'\n')).hexdigest()
            assert a['lang_code']=='de'
            for k,i,ref,j,hsh in needed.get(n,[]):
                assert a['word']+'\t'+a['pos']==ref and hsh==linehash
                check.append([k,i,n,j,hsh,a['senses'][j]['glosses']])
            if n in LINES:
                assert a['word']==LINES[n]
                matches=q("""select m.id from missing_reading m join intake i on i.id=m.id
                    where m.language='de' and m.word=? and i.pos=?""",(a['word'],a['pos'])).fetchall()
                assert len(matches)==1
                cross.append([matches[0][0],a['word'],n,0,linehash,a['senses'][0]['glosses']])
    assert len(check)==517 and len(cross)==12
    save(out,dict(source=GERMAN,checked=check,parallel=cross),GER_EXTRACT)
if __name__=='__main__':
    v,p,g,d=map(Path,sys.argv[1:])
    extract(v,p,d/'structural.json.gz')
    german(g,p,d/'german.json.gz')
