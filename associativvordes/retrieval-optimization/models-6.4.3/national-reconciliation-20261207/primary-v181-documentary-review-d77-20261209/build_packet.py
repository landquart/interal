import glob,sqlite3,json,hashlib
import validator as v
q={tuple(r['slot']['source'][1:3]):r for r in v.load('remaining.jsonl.gz') if r['slot']['source'][1] in (99620,262802,88286,31013,9402983)}
def row(k,**kw):
 x=q[k]
 return dict(canonical_changes=False,reference=x['reference'],language=x['language'],family=x['family'],census_key=x['census_key'],source=x['slot']['source'],**kw)
def save(p,rows):
 open(p,'w').writelines(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for x in rows)
c=sqlite3.connect(glob.glob('/workspace/scratch/61b362d85208/interal643-recovery-input/rank-corpes-luminiscencia.*/index.sqlite')[0])
m='stage643:model:ven:de:prefix:before:prae'
p,=c.execute('select payload from model where id=?',(m,)).fetchone()
anchors=[j for j in json.loads(p)['candidates'] if j['word']=='präventiv']
assert len(anchors)==1 and len(anchors[0]['scopes'])==1
save('d77-proof-extension.jsonl',[row((99620,0),model_reference=m,anchor_reference='präventiv',anchor_membership=anchors[0]['scopes'][0],anchor_payload_sha256=hashlib.sha256(p.encode()).hexdigest(),route='Duden attests the exact preemptive sense of the German compound and links it in the productive präventiv series. The lexical analysis präventiv + Schlag preserves the whole first constituent. Duden traces präventiv to French préventif; TLFi traces that to Latin praeventum, supine of praevenire, retaining the registered earlier prae- in VEN. Documentary evidence only.',source_urls=['https://www.duden.de/rechtschreibung/Praeventivschlag','https://www.duden.de/rechtschreibung/praeventiv','https://www.cnrtl.fr/etymologie/pr%C3%A9ventif'])])
save('held77.jsonl',[
 row((262802,0),status='johnson_exact_origin_no_model_anchor',reason='Johnson explicitly separates coercive coactive via coact; Bramhall quotation in the 1679 work independently shows exact coercive scope. The French donor entry and medieval Latin counterpart cannot prove borrowing into English. Neither supports co- + active in the registered activus model; the legacy AG registry has no verified coercive coact model. Next step is authoritative registry evidence, not another meaning search.',source_urls=['https://darwin-online.org.uk/converted/pdf/1820_JohnsonsDictionary_DlibD_A3221.pdf#page=171','https://upload.wikimedia.org/wikipedia/commons/d/d4/A_treatise_of_the_oath_of_supremacy._..._1679_%28IA_bim_early-english-books-1641-1700_a-treatise_of_the_oath-o_1679%29.pdf#page=27','https://www.dictionnaire-academie.fr/article/A9C2690']),
 row((88286,1),status='technical_gloss_not_equivalent_to_instability_of_equilibrium',reason='Mathematical sources document instability of an equilibrium, not the archived first disjunct that absence of equilibrium itself defines a countable instability; an unstable equilibrium is still an equilibrium and an orbit outside equilibrium can approach it. They do not require irreversibility. Do not repair the archived gloss or inherit the other scope automatically.',source_urls=['https://www.scholarpedia.org/article/Stability_of_equilibria','https://www.scholarpedia.org/article/Stability']),
 row((31013,4),status='additional_historical_bellrope_attestation_does_not_resolve_etymology',reason='Bell News 1893 attests exact woollen grip and historical variant solly; the ringer describes the form and use, not a derivation. The handbook still marks origin as uncertain. Keep movement-to-grip connection as a hypothesis, not a model link.',source_urls=['https://cccbr.org.uk/wp-content/uploads/2018/03/bn12_93.pdf#page=87','https://www.jrnorris.co.uk/PDF/MANUAL.PDF#page=19'])
])
