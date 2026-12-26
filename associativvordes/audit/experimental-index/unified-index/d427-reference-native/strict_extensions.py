"""Materialize strict suffix extensions of a documented nonbare D423 model from reviewed readings; no A/Pe."""
import sqlite3,hashlib,json,sys,collections
from family_primary import digest,sid
Q={
'derivative_reading_r22':"select root,lang,child,child_reading,parent_membership from derivative_reading_r22",
'derivative_definition_reading_r23':"select root,lang,child,id,d423_parent_id from derivative_definition_reading_r23",
'derivative_reading_r24':"select family,language,child,id,parent_D423 from derivative_reading_r24",
'derivative_context_reading_r25':"select family,language,child,id,parent_D423 from derivative_context_reading_r25"}
def apply(db,morph):
 assert digest(morph)=='5920edacc1888b14464fc5cd96beea0a721221d56d1dc0e49de22f4c7c537c50'
 d=sqlite3.connect(db);d.row_factory=sqlite3.Row;d.execute('pragma foreign_keys=on');d.execute('begin')
 pending={};counts=collections.Counter()
 for role,sql in Q.items():
  for f,l,w,s,k in d.execute(sql):
   counts['examined']+=1
   pa=d.execute('select e.*,m.family,m.language from entry e join model m on m.id=e.model where e.id=? and m.family=? and m.language=?',(k,f,l)).fetchone()
   if not pa or not pa['chain'] or not pa['chain'].lstrip().startswith('[') or not pa['first_component']:continue
   ch=json.loads(pa['chain']);p=pa['word']
   if len(ch)<2 or ch[-1]!=p or not w.startswith(p) or p==w:continue
   counts['retained_complete_parent']+=1
   # Never silently duplicate a protected spelling which might already have this exact reading under another ID.
   if d.execute('select 1 from entry e join model m on e.model=m.id where m.family=? and m.language=? and e.word=?',(f,l,w)).fetchone():counts['existing_spelling_not_merged']+=1;continue
   rr,=d.execute('select * from rg_scope where family=? and l=? and w=? and sense=? and role=?',(f,l,w,s,role)).fetchall()
   if l=='en':pending.setdefault((p,w),[]).append((rr,pa,ch,role))
 def pos_norm(x):return {'J':'A','ADJ':'A','ADV':'R','NOUN':'N','VERB':'V'}.get(x.upper(),x.upper())
 checked=set()
 with open(morph,encoding='utf8') as src:
  for i,line in enumerate(src,1):
   v=line.rstrip('\n').split('\t')
   if len(v)!=6:continue
   p,w,pp,cp,af,side=v
   if (p,w) not in pending or side!='suffix' or p+af!=w:continue
   for r,pa,ch,role in pending[p,w]:
    if r['ref'] in checked or pos_norm(cp)!=pos_norm(r['pos']):continue
    # Parent is the specific verified reading in the historical source row and the independently documented POS.
    parent_pos=d.execute("select pos from rg_scope where role='D423' and ref=?",(pa['id'],)).fetchone()
    if not parent_pos or not parent_pos[0] or pos_norm(parent_pos[0])!=pos_norm(pp):continue
    mid='D427:binding:'+sid(r['family'],r['l'],r['ref']);lex='source-lexeme:'+sid(r['l'],w,r['sense'])
    d.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(mid,pa['model'],lex,r['sense'],w,None,r['ref'],pa['model'],pa['first_component'],json.dumps(ch+[w],ensure_ascii=False)))
    d.execute('insert into member_attestation values(?,?,?,?,?,?,?,?)',(mid,role,r['ref'],hashlib.sha256(line.encode()).hexdigest(),pa['id'],pa['sense'],r['pos'],'binding'));checked.add(r['ref']);counts['new_model_bindings']+=1
 assert counts['examined']==428 and not d.execute('pragma foreign_key_check').fetchall()
 d.commit();print(dict(counts),digest(db))
if __name__=='__main__':apply(*sys.argv[1:])
