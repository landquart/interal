"""Generate the actual license / publisher register by streaming the finished corpus. No document text appears in reports."""
import argparse,collections,json,subprocess
from pathlib import Path
def run(corpus,manifest,target):
 registry={};counts=collections.Counter()
 for f in json.loads(manifest.read_text())['files']:
  for source in f['accepted_sources']:registry[source]=(f['source_group'],' '.join(f['rights_evidence_urls']))
 with subprocess.Popen(['zstd','-qd','-c','--',str(corpus)],stdout=subprocess.PIPE) as p:
  for line in p.stdout:
   d=json.loads(line);k=(d['genre'],d['source'],d['license']); counts[(k,'docs')]+=1;counts[(k,'words')]+=d['words']
  if p.wait():raise ValueError('bad zstd stream')
 keys=sorted({k for k,m in counts});target.write_text('genre\tsource\tsource_family\tactual_document_license\tdocuments\twords\tlicensing_sources\n'+''.join('{}\t{}\t{}\t{}\t{}\t{}\t{}\n'.format(g,s,registry[s][0],l,counts[((g,s,l),'docs')],counts[((g,s,l),'words')],registry[s][1]) for g,s,l in keys))
 print('Actual source x license rows',len(keys),'words',sum(v for (k,m),v in counts.items() if m=='words'))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('corpus',type=Path);a.add_argument('manifest',type=Path);a.add_argument('out',type=Path);x=a.parse_args();run(x.corpus,x.manifest,x.out)
