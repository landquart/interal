"""Reconcile Lexique books strata to the three reviewed hered French lexemes."""
import argparse,csv,hashlib,json,math,sqlite3
from decimal import Decimal
from pathlib import Path
from automatic_frequency import canon, digest, intersect, recalc, dbread
from recover_corpus_pos_strata import read_fr, PINS
WIKI='fr/lexik.wikipedia.lemma.cleaned_ipm6.json'
WIKI_URL='https://lexique.lectura.world/telechargements/lexik/lexik_lemmes.tsv.gz'

SOURCE='fr/lexique383.livres.lemma.cleaned_ipm6.json'
RAW_SHA='637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b'
APPROVED_SHA='c8fde28c6ba2d1c77b85ef58d0a84f0914616e13fea706c080d8a16685464671'
URL='https://www.lexique.org/databases/Lexique383/Lexique383.tsv'
CASES={
    5301:('hérédité','NOM','https://www.dictionnaire-academie.fr/article/A9H0530','hérédité: inherited rights/biological heredity are under one feminine noun, the latter matches the indexed reading'),
    5302:('héréditaire','ADJ','https://www.dictionnaire-academie.fr/article/A9H0528','héréditaire: one adjective for something inherited including hereditary features'),
    5304:('héritage','NOM','https://www.dictionnaire-academie.fr/article/A9H0542','héritage: one masculine noun for action/patrimony and figurative heritage, not a homograph; branch status unchanged'),
}
def run(a):
    assert digest(a.raw)==RAW_SHA
    if a.out.exists():raise FileExistsError(a.out)
    targets={x[0] for x in CASES.values()}; hits={w:[] for w in targets}
    with a.raw.open(encoding='utf-8',newline='') as fp:
        for n,r in enumerate(csv.DictReader(fp,delimiter='\t',quoting=csv.QUOTE_NONE),2):
            w=r['lemme']
            if w in targets and r['ortho']==w and r['islem']=='1':
                hits[w].append([n,r['cgram'],Decimal(r['freqlemlivres'])])
    old=dbread(a.index);b=dbread(a.base);r=old.execute('select sha256 from ipm_source where id=?',(SOURCE,)).fetchone()
    assert r==(APPROVED_SHA,)
    src={i:json.loads(p)['lock'] for i,p in old.execute("select id,payload from ipm_source where language='fr'")}
    wiki={}
    if a.wiki:
        assert digest(a.wiki)==PINS['fr']
        wiki={w:[] for w in targets}
        for line,raw_id,w,upos,value in read_fr(a.wiki,targets):wiki[w].append((line,upos,value,raw_id))
    compiled=[]
    for n,(word,pos,ac,explanation) in sorted(CASES.items()):
        scope=f'et11:membership:{n}';lex=f'et11:lexeme:{n}';sense=f'et11:sense:{n}'
        fam,lang,w,x,s,p=b.execute('select family,language,word,lexeme_id,sense_id,payload from archival_diagnostic where id=?',(scope,)).fetchone()
        assert (fam,lang,w,x,s)==('et11:family:hered','fr',word,lex,sense)
        assert len(hits[word])==1
        line,tag,value=hits[word][0]; assert tag==pos and value>0
        def proof_for(source,raw_sha,url,line,tag,value,raw_id=None):
            observed=old.execute('select observed_ipm from ipm_spelling where language=? and word=? and source_id=?',(lang,word,source)).fetchone()[0]
            if Decimal(str(observed))!=value:raise ValueError('approved row mismatch')
            return dict(source=source,source_sha256=src[source]['sha256'],raw_sha256=raw_sha,raw_url=url,
                       raw_line=line,raw_cgram=tag,raw_id=raw_id,word=word,lexeme=lex,language=lang,archive_membership=scope,
                       archive_sense_locator=sense,scope='verified_lexeme_not_sense',IPM=[float(value),float(value)],
                       evidence_id=f'hered-corpus-pos:{raw_sha}:{line}',
                       evidence_head_review=[ac,'https://www.cnrtl.fr/definition/'+word],reason=explanation)
        proofs=[proof_for(SOURCE,RAW_SHA,URL,line,tag,value)]
        if a.wiki:
            assert len(wiki[word])==1
            q,upos,v0,raw_id=wiki[word][0]; assert upos=={'ADJ':'ADJ','NOM':'NOUN'}[pos] and v0>0
            proofs.append(proof_for(WIKI,PINS['fr'],WIKI_URL,q,upos,v0,raw_id))
        compiled.append((proofs,json.loads(p)['gloss']))
    con=sqlite3.connect(a.out);old.backup(con);con.execute('pragma foreign_keys=on');results=[]
    with con:
        for proofs,gloss in compiled:
            lex=proofs[0]['lexeme']; lo,hi,p=con.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(lex,)).fetchone();v=json.loads(p)
            assert not v['conflicts']
            for proof in proofs:
                sid=proof['source']; z=intersect(v['IPM'][sid],proof['IPM']);assert z
                v['IPM'][sid]=z; v['source_evidence'].append(proof)
                l,h=z; p=json.loads(con.execute('select evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(lex,sid)).fetchone()[0]);p['proofs'].append(proof)
                assert not p['sense_IPM_certified'] and l==h
                con.execute("update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,state='verified_point',evidence=? where lexeme_id=? and source_id=?",(l,h,l,canon(p),lex,sid))
            v['source_F'],v['categories']=recalc(src,v['IPM']);v['F']=v['source_F']
            for scope,iv in v['legacy_F_constraints']:
                v['F']=intersect(v['F'],iv)
                assert v['F']
            v['typed_frequency']=True
            con.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*v['F'],canon(v),lex))
            con.execute("update binding set F_lower=?,F_upper=?,typed_frequency=1 where membership_id in (select id from membership where lexeme_id=?)",(*v['F'],lex))
            results.append(dict(evidence=proofs,old_F=[lo,hi],F=v['F'],archive_gloss_locator=gloss,membership_changed=False))
    assert con.execute('pragma integrity_check').fetchall()==[('ok',)]
    assert not con.execute('pragma foreign_key_check').fetchall()
    con.close();old.close();b.close()
    rec=dict(index_input_sha256=digest(a.index),frequency_source_sha256=APPROVED_SHA,raw_sha256=RAW_SHA,global_certified=False,
             output_sha256=digest(a.out),methodology_changed=False,protected_changes=0,rows=results)
    a.out.with_suffix('.json').write_text(json.dumps(rec,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
    print(json.dumps(rec,ensure_ascii=False,sort_keys=True,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for x in ('index','base','raw','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--wiki',type=Path)
    run(p.parse_args())
