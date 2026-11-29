"""Validate entity schemas and scientific-status separation; no dependencies."""
import json, re
from pathlib import Path
SCHEMA=Path(__file__).with_name('schema.json')
def validate(value,schema,root,where):
    if '$ref' in schema: return validate(value,root['$defs'][schema['$ref'].split('/')[-1]],root,where)
    t=schema.get('type'); t=[t] if isinstance(t,str) else t
    types={'string':str,'object':dict,'array':list,'integer':int,'number':(int,float),'null':type(None),'boolean':bool}
    if t and not any(isinstance(value,types[x]) and (x not in ('integer','number') or not isinstance(value,bool)) for x in t):raise ValueError((where,'type',t,type(value)))
    if 'enum' in schema and value not in schema['enum']:raise ValueError((where,'enum',value))
    if isinstance(value,str) and 'pattern' in schema and not re.search(schema['pattern'],value):raise ValueError((where,'pattern',value))
    if isinstance(value,dict):
        missing=set(schema.get('required',[]))-set(value)
        if missing:raise ValueError((where,'missing',missing))
        for k,v in schema.get('properties',{}).items():
            if k in value:validate(value[k],v,root,where+'.'+k)
    if isinstance(value,list) and 'items' in schema:
        for i,v in enumerate(value):validate(v,schema['items'],root,where+f'[{i}]')
def validate_all(directory):
    root=json.loads(SCHEMA.read_text()); n=0
    for name in root['x-files']:
        path=directory/(name+'.jsonl')
        with path.open(encoding='utf-8') as f:
            for i,line in enumerate(f,1):validate(json.loads(line),root['$defs'][name],root,f'{name}:{i}');n+=1
    return n
