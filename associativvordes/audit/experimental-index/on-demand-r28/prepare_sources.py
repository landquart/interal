"""Local pre-index; requires original inputs, no network. Re-run to update only changed partitions."""
import argparse,json
from engine import Engine,LANG
from prepared import Prepared
def main():
 p=argparse.ArgumentParser()
 for k in ('r28','d423','v5','prepared','kaikki','glemm','ruwordnet','morphynet'):p.add_argument('--'+k,required=k in ('r28','d423','v5','prepared'))
 p.add_argument('--languages',nargs='+',choices=sorted(LANG),required=True);p.add_argument('--sources',nargs='+',choices=['v5','kaikki','glemm','ruwordnet','morphynet'])
 a=p.parse_args();res={k:getattr(a,k) for k in ('kaikki','glemm','ruwordnet','morphynet') if getattr(a,k)};e=Engine(a.r28,a.d423,a.v5,resources=res);prep=Prepared(e,a.prepared,True)
 for l in dict.fromkeys(a.languages):
  for k in dict.fromkeys(a.sources or ['v5',*res]):
   if k=='ruwordnet' and l!='ru':continue
   print(json.dumps(prep.build(k,l)),flush=True)
if __name__=='__main__':main()
