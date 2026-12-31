"""Post hoc E14 sensitivity. Try the follow-up without a learned or symbolic opener."""
from concurrent.futures import ThreadPoolExecutor
import json
from .capacity_panel import PANEL,cold,roots,unbalanced
from .cleanup import POST
from .control import start,atomic,blocked
from .data import sha


def run():
    start()
    rows=roots()
    sites=json.loads((PANEL/'sites.json').read_text())
    folder=PANEL/'finisher'
    folder.mkdir(exist_ok=True)
    def work(i):
        if blocked():
            raise SystemExit('paused')
        row,prefix=rows[i]
        if sites[i]!=dict(file=row['file'],line=row['decl_line'],digest=sha(prefix.encode())):
            raise ValueError('panel drift')
        dest=folder/f'{i}.json'
        key=sha(json.dumps([row,prefix,'skip',POST]).encode())
        if not dest.exists():
            obj=(dict(verified=False,seconds=0.,invalid_header=True) if unbalanced(row)
                 else cold(prefix,row['decl'],'skip',True))
            atomic(dest,json.dumps(dict(obj,key=key)))
        obj=json.loads(dest.read_text())
        if obj['key']!=key:
            raise ValueError('finisher drift')
        return obj
    with ThreadPoolExecutor(max_workers=4) as pool:
        records=list(pool.map(work,range(len(rows))))
    summary=dict(n=len(rows),solved=[i for i,a in enumerate(records) if a['verified']],
                 check_s=sum(a['seconds'] for a in records))
    atomic(folder/'summary.json',json.dumps(summary))
    print(len(summary['solved']),summary['check_s'])


if __name__=='__main__':
    run()
