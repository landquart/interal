from more import *
from meta import meta
def chunks(i):
 m=meta(i);ng=m.num_row_groups
 count=max(1,round(sum(x['size'] for x in src[i//5*5:i//5*5+5])/4.846e9*4))
 for j in range((count+4)//5):
  k=min(5,count-j*5)
  a=j*ng//((count+4)//5);b=(j+1)*ng//((count+4)//5)
  pos=random.Random(30119+i*100+j).randint(a,b-k)
  first=m.row_group(pos).column(0);last=m.row_group(pos+k-1).column(10)
  yield (i,first.dictionary_page_offset or first.data_page_offset,(last.dictionary_page_offset or last.data_page_offset)+last.total_compressed_size,f'b{i}_{pos}_{k}')
if __name__=='__main__':
 with cf.ThreadPoolExecutor(14) as ex:
  running=[]
  for i in ids:
   while not Path(f'm{i}').exists():time.sleep(2)
   for x in chunks(i):running.append(ex.submit(get,*x))
  for f in running:f.result()
