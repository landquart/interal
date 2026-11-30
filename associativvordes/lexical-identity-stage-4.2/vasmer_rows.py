import csv,json,sys
with open(sys.argv[1],encoding="utf-8",newline="") as stream:
    reader=csv.DictReader(stream,delimiter="\t")
    if not {"word","forms","general","origin","trubachev","editorial","pages"} <= set(reader.fieldnames or []):
        raise ValueError("unrecognized Vasmer columns")
    for number,row in enumerate(reader,2):
        if None in row or any(v is None for v in row.values()):
            raise ValueError("malformed article")
        print(json.dumps({"number":number,"lineEnd":reader.line_num,"row":row},ensure_ascii=False,separators=(",",":")))
