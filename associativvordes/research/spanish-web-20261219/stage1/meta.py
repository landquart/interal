from get import *
import pyarrow.parquet as pq,io
def meta(i):
 d=Path(f'm{i}').read_bytes()
 return pq.ParquetFile(io.BytesIO(d)).metadata
if __name__=='__main__':
 for p in Path('.').glob('m[0-9]*'):
  m=meta(int(p.name[1:]));print(m);print([(m.row_group(0).column(j).path_in_schema,m.row_group(0).column(j).data_page_offset,m.row_group(0).column(j).total_compressed_size) for j in range(m.num_columns)]);break
