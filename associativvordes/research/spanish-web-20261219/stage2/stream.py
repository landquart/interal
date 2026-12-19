from common import *
def sources(mode):
 return ['pilot1','pilot2'] if mode=='pilot' else [f'full{i}_{j}' for i in [1,2] for j in range(3)]
if __name__=='__main__':
 token=re.compile(r'[^\W_]+')
 for src in sources(sys.argv[1]):
  for r in read(src+'.clean.zst'):
   s=' '.join(token.findall(r['text'].lower()))
   print(hashlib.sha256(s.encode()).hexdigest(),s)
