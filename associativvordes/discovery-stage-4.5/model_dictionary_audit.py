"""Check every frozen proposal against the locked raw dictionary and morphology inventory.
Written-form evidence is not membership; dictionary examples are dependent source evidence.
"""
import hashlib,json,sqlite3,sys,unicodedata
from pathlib import Path

def stable(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def nfc(s):return unicodedata.normalize('NFC',s)
def run(dbpath,pathdb,planpath,initial,extra,outpath):
    db=sqlite3.connect('file:'+str(Path(dbpath).resolve())+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
    paths=sqlite3.connect('file:'+str(Path(pathdb).resolve())+'?mode=ro',uri=True)
    receipt=json.loads(db.execute("SELECT value FROM metadata WHERE key='receipt'").fetchone()[0]);assert receipt['schema']=='interal-stage45-external-source-db/1'
    assert receipt['productionChanged'] is False and receipt['independentTestUsed'] is False
    source=receipt.copy();fp=source.pop('fingerprint');assert sha(stable(source).encode())==fp
    rawp=json.loads(paths.execute("SELECT value FROM metadata WHERE key='receipt'").fetchone()[0]);assert rawp['sourceFingerprint']==fp
    planbytes=Path(planpath).read_bytes();assert sha(planbytes)==rawp['planSHA256']
    plans={p['form']:p['elementId'] for p in json.loads(planbytes)['plans']};pins={p['definitionLanguage']:p['sha256'] for p in receipt['inventory'] if p.get('definitionLanguage')}
    i1,i2=Path(initial).read_bytes(),Path(extra).read_bytes()
    queries=json.loads(i1)
    for line in i2.decode('utf8').splitlines():
        form,lang,words=line.split('\t');queries.append([plans[form],lang,words.split('|')])
    rows=[];seen=set()
    for element,lang,words in queries:
        assert (element,lang) not in seen;seen.add((element,lang))
        for lemma in words:
            lemma=nfc(lemma);ww=list(db.execute('SELECT id,lemma FROM words INDEXED BY word_search WHERE language=? AND search_key=? ORDER BY lemma',(lang,lemma.lower())))
            lex=[];examples=[];morph=[];channels=set()
            for w in ww:
                wid,spelling=w['id'],w['lemma'];channels.update(r[0] for r in paths.execute('SELECT DISTINCT channel FROM paths WHERE element=? AND word_id=?',(element,wid)))
                for row in db.execute('SELECT edition,physical,raw_sha,payload FROM wiki WHERE word_id=? ORDER BY edition,physical',(wid,)):
                    p=json.loads(row['payload']);base={'edition':row['edition'],'artifactSha256':pins[row['edition']],'line':row['physical'],'rawSHA256':row['raw_sha'],'spelling':spelling,'pos':p['pos']}
                    ss=[s for s in p['readings'] if not s['formOf'] and 'form-of' not in s['tags'] and s['definition']]
                    lex.append({**base,'lexicalSenseSlots':[s['slot'] for s in ss],'allSenseSlots':len(p['readings']),'hasEtymology':bool(p['etymologyText'] or p['etymologyTemplates'] or p['etymologyLinks'])})
                    slots={s['slot'] for s in ss}
                    for e in p['examples']:
                        if e['slot'] in slots:examples.append({**base,'senseSlot':e['slot'],'exampleSlot':e['example'],'reference':e['source'],'textSHA256':sha(e['text'].encode())})
                for side in ('left','right'):
                    for r in db.execute(f'SELECT artifact,physical,raw_sha FROM glemm WHERE {side}_id=? ORDER BY artifact,physical',(wid,)):
                        morph.append({'artifact':r['artifact'],'line':r['physical'],'rawSHA256':r['raw_sha'],'role':side,'spelling':spelling})
            rows.append(dict(elementId=element,language=lang,lemma=lemma,dictionary=lex,corpusExamples=examples,morphology=morph,existingFormalChannels=sorted(channels),lexicalDictionaryAttested=any(x['lexicalSenseSlots'] for x in lex),exactLexicalDictionaryAttested=any(x['lexicalSenseSlots'] and x['spelling']==lemma for x in lex),usageExampleAttested=bool(examples),establishesMembership=False))
    assert len(seen)==24*6 and len(rows)==728 and len({(r['elementId'],r['language'],r['lemma']) for r in rows})==728
    counts={'proposals':len(rows),'lexicalDictionaryAttested':sum(r['lexicalDictionaryAttested'] for r in rows),'exactLexicalDictionaryAttested':sum(r['exactLexicalDictionaryAttested'] for r in rows),'usageExampleAttested':sum(r['usageExampleAttested'] for r in rows),'bothDictionaryAndExample':sum(r['lexicalDictionaryAttested'] and r['usageExampleAttested'] for r in rows),'formalNovel':sum(not r['existingFormalChannels'] for r in rows),'formalNovelLexicallyAttested':sum(not r['existingFormalChannels'] and r['lexicalDictionaryAttested'] for r in rows),'morphologyAttested':sum(bool(r['morphology']) for r in rows)}
    perLang={l:{'proposals':sum(r['language']==l for r in rows),'dictionary':sum(r['language']==l and r['lexicalDictionaryAttested'] for r in rows),'examples':sum(r['language']==l and r['usageExampleAttested'] for r in rows)} for l in ['en','de','fr','es','it','ru']}
    result={'schema':'interal-stage45-model-dictionary-audit/1','sourceFingerprint':fp,'formalPlanSHA256':rawp['planSHA256'],'inputs':[{'file':Path(initial).name,'sha256':sha(i1)},{'file':Path(extra).name,'sha256':sha(i2)}],'counts':counts,'byLanguage':perLang,'rows':rows,'productionChanged':False,'independentTestUsed':False,'automaticallyPromoted':0}
    out=Path(outpath);raw=(stable(result)+'\n').encode();tmp=Path(str(out)+'.partial');assert not out.exists();tmp.write_bytes(raw);tmp.rename(out);print(stable({'counts':counts,'byLanguage':perLang,'sha256':sha(raw),'bytes':len(raw),'inputs':result['inputs']}))
if __name__=='__main__':run(*sys.argv[1:])
