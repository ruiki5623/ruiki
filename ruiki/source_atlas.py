"""Offline static source atlas. No execution/import of scanned modules."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import stat

MAX_FILES=128
MAX_FILE_BYTES=512*1024
MAX_TOTAL_BYTES=8*1024*1024
MAX_NODES=3500
MAX_EDGES=7000
ROOT=Path(__file__).resolve().parents[1]
GROUPS={
 'control':{'__main__','chat','conductor_r27','product','product_runtime','product_bridge','product_plan','product_reflection'},
 'knowledge':{'memory','store','retrieval','personal','workspace','session_knowledge_r27','knowledge_links_r27','context_r27','snapshot_r27'},
 'evidence':{'core','verified','oracle','result_check','epistemic_d05','goal_review_r27','session_goals_r27'},
 'learning':{'learning','abstraction','composition','skills_r27','evolution_r27','distill_d01','distill_d02','distill_live_d01','feedback_d06','skill_validation_r27'},
 'security':{'cipher_probe_r27','encrypted_backup','recovery_key','session_checkpoint_r27','native_handoff'},
 'runtime':{'runtime','adapter','pipeline','planner_budget','preflight_r27','product_health'},
 'execution':{'workflow','kernel','recovery','providers'},
 'interface':{'desktop','personal_ui','workflow_ui','product_desktop','source_atlas'},
}
ORDER=tuple(GROUPS)+('other',)

def group_for(module):
    part=module.removeprefix('ruiki.').split('.')[0]
    return next((g for g,items in GROUPS.items() if part in items),'other')

def _regular(path):
    info=path.lstat()
    return stat.S_ISREG(info.st_mode) and not getattr(info,'st_file_attributes',0)&1024

def _module(path,root):
    parts=list(path.relative_to(root).with_suffix('').parts)
    if parts[-1]=='__init__':
        parts.pop()
    return '.'.join(parts)

def _target(name,known):
    while name:
        if name in known:
            return name
        name=name.rpartition('.')[0]
    return None

def _imports(tree,module,is_package,known):
    package=module.split('.') if is_package else module.split('.')[:-1]
    out=set()
    for item in ast.walk(tree):
        if isinstance(item,ast.Import):
            names=[x.name for x in item.names]
        elif isinstance(item,ast.ImportFrom):
            if item.level:
                up=item.level-1
                if up>=len(package):
                    continue
                prefix='.'.join(package[:len(package)-up])
                name='.'.join(x for x in (prefix,item.module) if x)
            else:
                name=item.module or ''
            names=[name]
            names.extend(name+'.'+x.name for x in item.names if x.name!='*')
        else:
            continue
        for name in names:
            if name=='ruiki' or name.startswith('ruiki.'):
                dest=_target(name,known)
                if dest and dest!=module:
                    out.add(dest)
    return sorted(out)

def build(root=ROOT):
    root=Path(root).resolve(strict=True)
    package=root/'ruiki'
    # Only inspect checkout source, not arbitrary recursive user directories.
    if not package.is_dir() or package.is_symlink():
        raise ValueError('SOURCE_PACKAGE')
    paths=sorted(package.glob('*.py'))+sorted((package/'providers').glob('*.py'))
    if not 1<=len(paths)<=MAX_FILES:
        raise ValueError('SOURCE_FILE_LIMIT')
    records={}
    total=0
    digest=hashlib.sha256()
    for path in paths:
        if not _regular(path) or not path.resolve(strict=True).is_relative_to(package.resolve()):
            raise ValueError('SOURCE_PATH')
        with path.open('rb') as f:
            raw=f.read(MAX_FILE_BYTES+1)
        total+=len(raw)
        if len(raw)>MAX_FILE_BYTES or total>MAX_TOTAL_BYTES:
            raise ValueError('SOURCE_BYTE_LIMIT')
        module=_module(path,root)
        if module in records:
            raise ValueError('SOURCE_DUPLICATE')
        rel=path.relative_to(root).as_posix()
        digest.update(rel.encode('utf-8')+b'\0'+hashlib.sha256(raw).digest())
        records[module]=(ast.parse(raw,filename=rel),rel,len(raw),path.name=='__init__.py')
    nodes=[]
    edges=[]
    for module,(tree,rel,size,is_package) in sorted(records.items()):
        g=group_for(module)
        nodes.append({'id':module,'label':module.removeprefix('ruiki.'),'kind':'module','group':g,'path':rel,'line':1,'bytes':size})
        def declarations(body,owner):
            # Top-level defs/classes and direct class methods only.
            for item in body:
                if not isinstance(item,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                    continue
                kind='class' if isinstance(item,ast.ClassDef) else 'function'
                key=f'{owner}:{item.name}@{item.lineno}'
                nodes.append({'id':key,'label':item.name,'kind':kind,'group':g,'path':rel,'line':item.lineno})
                edges.append({'from':owner,'to':key,'kind':'declares'})
                if kind=='class':
                    declarations(item.body,key)
        declarations(tree.body,module)
        for dest in _imports(tree,module,is_package,records):
            edges.append({'from':module,'to':dest,'kind':'imports'})
        if len(nodes)>MAX_NODES or len(edges)>MAX_EDGES:
            raise ValueError('SCENE_LIMIT')
    return {'schema':1,'scope':'STATIC_SOURCE_ONLY','fingerprint':digest.hexdigest(),
            'groups':[{'id':g,'label':g.upper()} for g in ORDER],
            'nodes':nodes,'edges':edges,'source_bytes':total,
            'limitations':'AST imports and declarations only. Group assignment is a design classification. No call graph, live execution, semantic evidence or resource measurement.'}

def render(scene,template=None):
    template=Path(template or ROOT/'ruiki'/'visualization'/'atlas.html').read_text(encoding='utf-8')
    marker='__RUIKI_SCENE__'
    if template.count(marker)!=1:
        raise ValueError('TEMPLATE_MARKER')
    # No script end-tag injection from source names or paths.
    payload=json.dumps(scene,ensure_ascii=True,allow_nan=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    return template.replace(marker,payload)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    scene=build()
    html=render(scene)
    with args.output.open('x',encoding='utf-8') as f:
        f.write(html)
    print(json.dumps({'nodes':len(scene['nodes']),'edges':len(scene['edges']),'fingerprint':scene['fingerprint'],'scope':scene['scope']}))
    return 0

if __name__=='__main__':
    raise SystemExit(main())
