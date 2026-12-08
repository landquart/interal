import sys,json,urllib.request,hashlib
from pathlib import Path
m=json.loads(Path(sys.argv[1]).read_text()); output={}
for key,s in m['inputs'].items():
    url='https://raw.githubusercontent.com/'+s['repo']+'/'+s['ref']+'/'+s['path']
    with urllib.request.urlopen(url,timeout=120) as r: raw=r.read()
    sha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    assert sha==s['sha'], (key,sha,s['sha'])
    lines=raw.decode('utf-8').split('\n'); content='\n'.join(lines[s['start']-1:s['end']]); output[key]={**s,'content':content}
    assert len(content.split('\n'))==s['returned_lines'],key
    assert len(content.encode('utf-16-le'))//2==s['characters'],key
Path(sys.argv[2]).write_text(json.dumps(output,ensure_ascii=False),encoding='utf-8')
