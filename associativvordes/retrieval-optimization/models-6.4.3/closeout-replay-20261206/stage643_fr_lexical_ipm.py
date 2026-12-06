"""Generate and apply positive, source-locked French lexical IPM points."""
import argparse,collections,csv,gzip,hashlib,json,math,os,re,sqlite3,tempfile,unicodedata
from decimal import Decimal
from pathlib import Path
from lxml import html
from automatic_frequency import canon,digest,intersect,recalc,dbread
from recover_corpus_pos_strata import read_fr
BOOK='fr/lexique383.livres.lemma.cleaned_ipm6.json'
WEB='fr/lexik.wikipedia.lemma.cleaned_ipm6.json'
PINS={BOOK:('637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b','https://www.lexique.org/databases/Lexique383/Lexique383.tsv'),
      WEB:('a4ed2ad413883f1adc116fd99cabc1dc64568deed8e096247dbe749d6e819c23','https://lexique.lectura.world/telechargements/lexik/lexik_lemmes.tsv.gz')}
ARTICLES='90bc272d1970ef4c3989738065a7c703f84d38d9fda576fb61eb120e607b2ff9'
POS={'NOUN':('NOM','noun','substantif'),'ADJ':('ADJ','adj','adjectif'),'VERB':('VER','verb','verbe'),'ADV':('ADV','adv','adverbe')}
def rows(f):
    with gzip.open(f,'rt') as fp:
        yield from map(json.loads,fp)
def fold(s):
    return ''.join(x for x in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(x))
def read_tlfi(path,w,p):
    if not path.is_file():return None
    d=html.parse(str(path)); title=d.xpath('string(//h1)').strip()
    if title.casefold()!=w.casefold():return None
    entries=[]
    for h in d.xpath('//h2[contains(concat(\' \',normalize-space(@class),\' \'),\' s-entry \')]'):
        form=h.text_content().strip()
        if re.fullmatch(re.escape(fold(w))+r'\s*\d+',fold(form)):
            return None
        if fold(re.split(r'[, ]',form,maxsplit=1)[0])!=fold(w):continue
        gram=h.getparent().text_content()[len(h.text_content()):].strip()
        entries.append((form,gram))
    expected=POS[p][2]
    if len(entries)!=1 or not (' '+expected+' ' in ' '+entries[0][1].casefold()+' '):return None
    return dict(raw_sha256=digest(path),head=entries[0][0],pos=entries[0][1],source='TLFi (ATILF/CNRS)',url='https://www.cnrtl.fr/definition/'+w)
def single_cache(articles,p):
    keep=[]
    for e in ('fr','en'):
        candidates=[r for r in articles if r['edition']==e and r['pos']==p and any(not z['form_of'] for z in r['slots'])]
        if len(candidates)!=1 or not candidates[0]['text']:return None
        r=candidates[0];keep.append({k:r[k] for k in ('edition','source_sha256','raw_sha256','line','word','pos','text')})
    return keep
def generate(a):
    assert digest(a.articles)==ARTICLES and digest(a.books)==PINS[BOOK][0] and digest(a.wiki)==PINS[WEB][0]
    words=set(a.words.read_text().splitlines()); art=collections.defaultdict(list)
    for r in rows(a.articles):
        if r['language']=='fr' and r['edition'] in ('fr','en') and r['word'] in words:art[r['word']].append(r)
    b=collections.defaultdict(list);v=collections.defaultdict(list)
    with a.books.open() as fp:
        for i,r in enumerate(csv.DictReader(fp,delimiter='\t',quoting=csv.QUOTE_NONE),2):
            w=r['lemme']
            if w in words and r['ortho']==w and r['islem']=='1':
                b[w].append((i,None,r['cgram'],Decimal(r['freqlemlivres'])))
    for i,raw_id,w,p,ipm in read_fr(a.wiki,words):
        v[w].append((i,raw_id,p,ipm))
    c=dbread(a.index); out=[];decisions=collections.Counter()
    protected={i for i, in c.execute('select id from residual where protected=1')}
    for w in sorted(words):
        if len(b[w])>1 or len(v[w])>1 or not (b[w] or v[w]):
            decisions['nonunique_native_corpus_lemma_POS']+=1; continue
        p={k for k,(bpos,_,_) in POS.items() if (not b[w] or b[w][0][2]==bpos) and (not v[w] or v[w][0][2]==k)}
        if len(p)!=1:
            decisions['rejected_corpus_POS_disagreement']+=1; continue
        p=p.pop(); e=single_cache(art[w],POS[p][1]); t=read_tlfi(a.tlfi/(w+'.html'),w,p)
        if not (e and t):
            decisions['not_three_exact_head_confirmations']+=1;continue
        rec=c.execute("select id,payload from ipm_lexeme where language='fr' and word=?",(w,)).fetchall()
        if len(rec)!=1:decisions['lexical_identity_not_unique']+=1;continue
        (le,pay),=rec; prof=json.loads(pay)
        if prof['conflicts']:decisions['prior_source_conflict']+=1;continue
        refs=c.execute('''select m.id,m.sense_id,m.family,b.model_id,m.payload from membership m join
         binding b on m.id=b.membership_id where m.lexeme_id=? and m.language='fr' order by m.id''',(le,)).fetchall()
        if not refs or any(x[0] in protected for x in refs):
            decisions['not_current_unprotected_binding']+=1;continue
        scope=[dict(scope=i,sense_locator=s,family=f,model=m,archived_reading=json.loads(payload).get('gloss')) for i,s,f,m,payload in refs]
        points=[]
        for s,x in ((BOOK,b[w]),(WEB,v[w])):
            if not x or x[0][-1]<=prof['IPM'][s][0]:continue
            line,raw_id,tag,val=x[0]
            match=c.execute("select observed_ipm from ipm_spelling where source_id=? and language='fr' and word=?",(s,w)).fetchone()
            if not match or match[0] is None or val!=Decimal(str(match[0])):
                decisions['source_point_not_reconciled']+=1;continue
            rawsha,url=PINS[s]; sid=c.execute('select sha256 from ipm_source where id=?',(s,)).fetchone()[0]
            points.append(dict(language='fr',word=w,lexeme=le,source=s,source_sha256=sid,IPM=[float(val),float(val)],
                    evidence_id=f'stage643-fr-exact-head:{rawsha}:{line}',raw_sha256=rawsha,raw_url=url,raw_line=line,raw_id=raw_id,raw_POS=tag,
                    scope='verified_lexeme_not_sense',sense_IPM_certified=False,archived_bindings=scope,
                    dictionary_heads=e,editorial_head=t,expected_POS=p))
        out.extend(points);decisions['reviewed_lexical_heads']+=bool(points)
    c.close()
    out.sort(key=lambda x:(x['lexeme'],x['source']))
    payload=''.join(canon(x)+'\n' for x in out).encode()
    a.out.write_bytes(gzip.compress(payload,mtime=0))
    record=dict(schema='stage643-fr-exact-lexical-head-ipm-delta/1',source_index_sha256=digest(a.index),article_cache_sha256=ARTICLES,
      shortlist_sha256=digest(a.words),delta_sha256=digest(a.out),points=len(out),counts=dict(decisions),
      lexeme_scope=[list(x) for x in sorted({(r['lexeme'],r['word']) for r in out})])
    a.out.with_suffix('.json').write_text(json.dumps(record,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in record.items() if k!='lexeme_scope'},sort_keys=True))
def apply(a):
    if digest(a.delta)!=a.delta_sha:raise ValueError('bad delta lock')
    old=dbread(a.index); roster=collections.defaultdict(list); keys=set()
    src={i:json.loads(p)['lock'] for i,p in old.execute("select id,payload from ipm_source where language='fr'")}
    protected={i for i, in old.execute('select id from residual where protected=1')}
    for r in rows(a.delta):
        i,s=r['lexeme'],r['source']; key=(i,s)
        if key in keys or PINS[s][0]!=r['raw_sha256'] or src[s]['sha256']!=r['source_sha256']:
            raise ValueError('duplicate evidence or wrong source pin')
        keys.add(key); lo,hi=r['IPM']
        if r['scope']!='verified_lexeme_not_sense' or r['sense_IPM_certified'] or r['language']!='fr' or not (0<lo==hi and math.isfinite(lo)) or not r['raw_line']:
            raise ValueError('evidence outside permitted lexical interval')
        if old.execute("select id from ipm_lexeme where language='fr' and word=?",(r['word'],)).fetchall()!=[(i,)]:
            raise ValueError('lexical identity no longer unique')
        actual=old.execute("select observed_ipm from ipm_spelling where source_id=? and language='fr' and word=?",(s,r['word'])).fetchone()
        if actual!=(lo,):raise ValueError('raw stratum no longer reconciles')
        for x in r['archived_bindings']:
            m=old.execute('select lexeme_id,sense_id,family from membership where id=?',(x['scope'],)).fetchone()
            if m!=(i,x['sense_locator'],x['family']) or x['scope'] in protected:
                raise ValueError('original binding is not unchanged: '+x['scope'])
        roster[i].append(r)
    if a.out.exists():raise FileExistsError(a.out)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    stats=collections.Counter(); changes=[]
    with tempfile.TemporaryDirectory(dir=a.out.parent,prefix='.fr-proof-') as td:
        tmp=Path(td)/'index.sqlite'; c=sqlite3.connect(tmp);old.backup(c);c.execute('pragma foreign_keys=on')
        with c:
            for i,proofs in sorted(roster.items()):
                lo,hi,p=c.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(i,)).fetchone();v=json.loads(p)
                if v['conflicts']:raise ValueError('existing corpus conflict requires separate review')
                old_records={x.get('evidence_id'):x for x in v['source_evidence'] if x.get('evidence_id')}
                applied=[]
                for proof in sorted(proofs,key=lambda x:x['source']):
                    s=proof['source']; z=intersect(v['IPM'][s],proof['IPM'])
                    if z is None:raise ValueError('source bounds contradict the evidence')
                    eid=proof['evidence_id']
                    if eid in old_records:
                        if old_records[eid]!=proof:raise ValueError('evidence id drift')
                        stats['already_applied']+=1; continue
                    v['IPM'][s]=z; v['source_evidence'].append(proof)
                    l,h=z; p=json.loads(c.execute('select evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone()[0]);p['proofs'].append(proof)
                    assert not p['sense_IPM_certified'] and l==h
                    c.execute("update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,state='verified_point',evidence=? where lexeme_id=? and source_id=?",(l,h,l,canon(p),i,s))
                    stats['new_lexical_source_points']+=1;applied.append(eid)
                if not applied:continue
                was_typed=v['typed_frequency'];v['source_F'],v['categories']=recalc(src,v['IPM']);v['F']=v['source_F']
                for scope,iv in v['legacy_F_constraints']:
                    v['F']=intersect(v['F'],iv)
                    if v['F'] is None:raise ValueError('frequency proof contradicts locked prior score')
                v['typed_frequency']=True; assert v['F'][0]>=lo-1e-10 and v['F'][1]<=hi+1e-10
                c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*v['F'],canon(v),i))
                c.execute("update binding set F_lower=?,F_upper=?,typed_frequency=1 where membership_id in (select id from membership where lexeme_id=?)",(*v['F'],i))
                stats['lexemes']+=1;stats['newly_typed_lexemes']+=not was_typed
                changes.append(dict(lexeme=i,word=v['word'],before_F=[lo,hi],after_F=v['F'],source_evidence=applied))
        assert c.execute('pragma integrity_check').fetchall()==[('ok',)]
        assert not c.execute('pragma foreign_key_check').fetchall()
        for table in ('membership','lexical_identity','residual','owner_model_resolution','ipm_spelling','ipm_source'):
            q='select * from '+table+' order by 1,2'
            assert c.execute(q).fetchall()==old.execute(q).fetchall(),table
        assert c.execute('select membership_id,model_id from binding order by 1,2').fetchall()==old.execute('select membership_id,model_id from binding order by 1,2').fetchall()
        c.close();old.close();os.replace(tmp,a.out)
    rec=dict(schema='stage643-fr-exact-lexical-head-ipm-applied/1',input_index_sha256=digest(a.index),delta_sha256=a.delta_sha,
             output_sha256=digest(a.out),membership_changes=0,model_binding_changes=0,protected_changes=0,counts=dict(stats),lexeme_changes=changes)
    a.out.with_suffix('.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    print(json.dumps(rec['counts'],sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); subs=p.add_subparsers(dest='command',required=True)
    g=subs.add_parser('generate'); x=subs.add_parser('apply')
    for n in ('index','articles','books','wiki','words','tlfi','out'):g.add_argument('--'+n,type=Path,required=True)
    for n in ('index','delta','out'):x.add_argument('--'+n,type=Path,required=True)
    x.add_argument('--delta-sha',required=True)
    a=p.parse_args()
    (generate if a.command=='generate' else apply)(a)
