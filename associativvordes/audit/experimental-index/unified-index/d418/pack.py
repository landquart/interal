import json, zipfile, sys
from pathlib import Path
from extract import sha


def pack(root):
    db = root/'interal.sqlite'
    if json.loads((root/'receipt.json').read_text())['sha256'] != sha(db):
        raise ValueError('receipt')
    with zipfile.ZipFile(root/'interal.zip','x') as out:
        item = zipfile.ZipInfo('interal.sqlite',(2026,12,13,0,0,0))
        item.create_system = 3
        item.external_attr = 0o100644 << 16
        out.writestr(item,db.read_bytes(),zipfile.ZIP_DEFLATED,9)


if __name__=='__main__':
    pack(Path(sys.argv[1]))
