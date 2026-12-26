"""Bound candidate parents to explicit common named, non-proto donors. Filter polyetymous POS at article level; a collocation or translated concept is not enough."""
import json,sqlite3,zlib,collections,functools,time,sys,pathlib,unicodedata
def norm(lang,w):
 v=unicodedata.normalize('NFC',w.strip());return unicodedata.normalize('NFC',''.join(x for x in unicodedata.normalize('NFD',v) if x!='\u0304')) if lang=='la' else v
def run(db,source):
 d=sqlite3.connect(pathlib.Path(db).resolve().as_uri()+'?mode=ro&immutable=1',uri=True);d.row_factory=sqlite3.Row;src=json.load(open(source));start=time.perf_counter()
 @functools.lru_cache(maxsize=128)
 def block(l,b):return json.loads(zlib.decompress(d.execute('select b from rg_block_'+l+' where id=?',(b,)).fetchone()[0]))
 @functools.lru_cache(None)
 def donors(l,w,pos):
  art=list(d.execute('select line,blk,idx from rg_article_'+l+' where w=? and pos=?',(w,{'n':'noun','v':'verb'}[pos])))
  allr=[]
  for line,b,i in art:
   ss,tt,tx=block(l,b)[i];ds={}
   for ti,t,a in tt:
    fl,dl,p=a.get('1'),a.get('2'),a.get('3')
    if t in ('inh','inh+','bor','bor+','lbor','slbor','der','der+','uder') and fl==l and dl and p and not ('-pro' in dl or p.startswith(('*','-')) or p.endswith('-') or '<' in p):
     ds[(dl,norm(dl,p))]=[line,ti]
   allr.append(ds)
  if len(allr)!=1:return {} # Never assign a source for one homonym to all readings, even within one POS.
  return allr[0]
 cnt=collections.Counter();out=[]
 for cs,ps,ew,ep,kind,nat in src:
  by=collections.defaultdict(lambda:collections.defaultdict(list))
  for l,rs in nat.items():
   for p,w,pp,cp,aff,side,i in rs:
    for (dl,dw),loc in donors(l,p,pp).items():by[dl,dw][l].append([p,w,pp,cp,aff,side,i,*loc])
  for (dl,dw),lang in by.items():
   if len(lang)<2:continue
   if dl in nat and dl not in lang:
    for p,w,pp,cp,aff,side,i in nat[dl]:
     if p==dw and len(d.execute('select line from rg_article_'+dl+' where w=? and pos=?',(p,'noun' if pp=='n' else 'verb')).fetchall())==1:
      line=d.execute('select line from rg_article_'+dl+' where w=? and pos=?',(p,'noun' if pp=='n' else 'verb')).fetchone()[0];lang[dl].append([p,w,pp,cp,aff,side,i,line,None])
   if len(lang)>=3:out.append([dl,dw,ps,cs,ew,ep,kind,dict(lang)])
 print('input',len(src),'resolved_source_targets',len({(dl,w,s) for dl,w,s,*_ in out}),'scoped_comparisons',len(out),'queried_parent_rows',donors.cache_info().currsize,'seconds',round(time.perf_counter()-start,3))
 return out
if __name__=='__main__':json.dump(run(*sys.argv[1:3]),open(sys.argv[3],'x'),ensure_ascii=False)
