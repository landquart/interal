import csv,json,sys
# Exact parser used in source_census.py at stage 2.2. TSV uses QUOTE_NONE.
with open(sys.argv[1],encoding="utf-8",newline="") as stream:
    reader=csv.reader(stream,delimiter="\t",quoting=csv.QUOTE_NONE)
    for ordinal,row in enumerate(reader,1):
        print(json.dumps({"ordinal":ordinal,"lineEnd":reader.line_num,"row":row},ensure_ascii=False,separators=(",",":")))
