"""Small, transparent SVG and tabular E17 diagnostics from the checkpoint logs."""
from pathlib import Path
import csv
import json
from .control import ROOT, start
from .recipe_data import ARMS, PHASE, STEPS

REPORT=Path('reports/track_d/training')
COLORS={'T':'#556070','B':'#ab4a12','C':'#006e71'}
SIZES={'pilot':'11.33M','large':'38.24M'}
LABELS={'T':'Tactic imitation','B':'Mixed proof supervision','C':'Formal pretraining'}


def rows():
    for size in SIZES:
        for arm in ARMS:
            meta=json.loads((ROOT/f'recipe-{size}-{arm}/summary.json').read_text())
            if meta['contended'] or meta['step']!=STEPS or meta['objective']!=arm:
                raise ValueError('training incomplete')
            for r in meta['records']:
                if r['step']%400:
                    raise ValueError('partial logging window')
                yield dict(size=SIZES[size],arm=arm,**r,clip_rate=r['clipped']/r['updates'])


def probes():
    for size,label in SIZES.items():
        for arm in ARMS:
            meta=json.loads((ROOT/f'recipe-{size}-{arm}/summary.json').read_text())
            for sample in meta['probes']:
                depth=meta['config']['depth']
                for i in (0,depth//2,depth-1):
                    prefix=str(i)+'.'
                    yield dict(size=label,arm=arm,step=sample['step'],lr=sample['lr'],
                               norm=sample['norm'],block=i,
                               **{k.removeprefix(prefix):v for k,v in sample.items()
                                  if k.startswith((prefix,'embed.'))})


def svg(data):
    body=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="620" viewBox="0 0 1000 620">',
          '<title>Action calibration loss and gradient clipping by training curriculum</title>',
          '<desc>Matched padded positions with optimizer reset after 1600 steps. Seed 17.</desc>',
          '<rect width="1000" height="620" fill="white"/>',
          '<g font-family="DejaVu Sans, sans-serif" font-size="14" fill="#202a39">']
    def label(x,y,s,anchor='start',**style):
        props=' '.join(f'{k.replace("_","-")}="{v}"' for k,v in style.items())
        body.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" {props}>{s}</text>')
    def line(x1,y1,x2,y2,color='#dce1e8',width=1,dash='none'):
        body.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>')
    label(28,35,'What transfers to tactic prediction?',font_weight='bold',font_size=23)
    label(28,61,'Seed 17   ·   32 × 512 positions per update   ·   All arms switch to identical action batches after step 1,600')
    for a,left in zip(ARMS,(32,292,630)):
        line(left,90,left+25,90,COLORS[a],4)
        label(left+36,95,LABELS[a],fill=COLORS[a])
    for size,left in zip(SIZES.values(),(78,569)):
        width=390
        label(left,134,size+' parameters',font_weight='bold',font_size=18)
        label(left,161,'Calibration NLL per action token',fill='#445264')
        label(left,423,'Updates clipped in the previous 400 steps',fill='#445264')
        def x(i):
            return left+width*i/STEPS
        for field,top,height,lo,hi,ticks in [
            ('cal',182,200,.5,2.0,[.5,1,1.5,2]),
            ('clip_rate',442,95,0,1,[0,.5,1])]:
            def y(v):
                return top+height*(hi-v)/(hi-lo)
            body.append(f'<rect x="{left}" y="{top}" width="{x(PHASE)-left}" height="{height}" fill="#f3f5f8"/>')
            for tick in ticks:
                line(left,y(tick),left+width,y(tick))
                label(left-10,y(tick)+5,f'{tick:.1f}' if field=='cal' else f'{tick:.0%}','end')
            line(x(PHASE),top,x(PHASE),top+height,'#718096',1.6,'5 4')
            for arm in ARMS:
                series=[v for v in data if v['arm']==arm and v['size']==size]
                if len(series)!=12 or not all(lo<=r[field]<=hi for r in series):
                    raise ValueError('adjust plot bounds or check records')
                pts=' '.join(f"{x(r['step']):.1f},{y(r[field]):.1f}" for r in series)
                body.append(f'<polyline points="{pts}" fill="none" stroke="{COLORS[arm]}" stroke-width="2.6"/>')
                for r in series:
                    body.append(f"""<circle cx="{x(r['step']):.1f}" cy="{y(r[field]):.1f}" r="3" fill="{COLORS[arm]}"><title>{arm} step {r['step']} · {r[field]:.4f}</title></circle>""")
        for i in range(0,4801,800):
            label(x(i),562,f'{i:,}','middle',font_size=13)
    label(28,600,'Shading marks the first stage. AdamW resets at the dashed line. Measurements start at step 400.',fill='#445264')
    return '\n'.join(body+['</g>','</svg>',''])


if __name__=='__main__':
    start()
    data=list(rows())
    content=svg(data)
    (REPORT/'recipe_curves.svg').write_text(content)
    for name,values in [('curves',data),('probes',list(probes()))]:
        with (REPORT/f'recipe_{name}.tsv').open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(values[0]),delimiter='\t',lineterminator='\n')
            writer.writeheader()
            writer.writerows(values)
