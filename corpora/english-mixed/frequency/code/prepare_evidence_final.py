import argparse,collections,hashlib,json
from pathlib import Path
def main():
 a=argparse.ArgumentParser();a.add_argument('out',type=Path);a.add_argument('receipt',type=Path);a.add_argument('sources',nargs='+',type=Path);q=a.parse_args()
 rows={}; sources={}; conflicts=[]
 for p in q.sources:
  with p.open() as f:
   sources[p.name]=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
   for l in f:
    if not l.strip() or l.startswith('#') or l.startswith('lemma\t'):continue
    a=l.rstrip('\n').split('\t')
    if len(a)!=4 or 'en.wiktionary.org/' not in a[2] or not a[3].isdigit():raise ValueError((p.name,'unexpected output schema'))
    k=tuple(a[:2]);prev=rows.get(k)
    if prev is not None and prev!=a:conflicts.append(k);continue
    rows[k]=a
 for k in conflicts:rows.pop(k,None)
 q.out.write_text('lemma\tupos\turl\trevid\n'+''.join('\t'.join(rows[k])+'\n' for k in sorted(rows)))
 q.receipt.write_text(json.dumps({'actual_positive_distinct_lemma_pos':len(rows),'archive_revisions_sha256':sources,'conflicting_evidence_held':len(set(conflicts)),'license':'Wiktionary CC BY-SA 4.0, exact revision URL and source ID retained; definitions/quotes not copied'},sort_keys=True,indent=2)+'\n')
 print('Wiktionary confirmed pairs in final supplemental cache:',len(rows))
if __name__=='__main__':main()
