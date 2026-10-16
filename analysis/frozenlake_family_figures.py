"""Render catalog maps from the actual family generators, without running planners."""
import argparse
import hashlib
import json
import os
from pathlib import Path

os.environ.setdefault('MPLCONFIGDIR', '/tmp/boand-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
import numpy as np

from experiment_support.benchmark_generators.frozenlake_family import build
from experiment_support.benchmark_generators.frozenlake import render

ROOT = Path(__file__).resolve().parents[1]
PANELS = {
    'corner': [('corner',dict(height=h),f'3×{h} corner') for h in (4,6)],
    'recovery': [('recovery',dict(height=6,tail=t),f'Height 6 · {t} tail') for t in ('cyclic','pit')],
    'staircase': [('staircase',dict(stages=k,size=6),f'Size 6 · {k} stage(s) · {k+1} Pareto points') for k in (1,3)],
    'open-rooms': [('open-rooms',dict(width=3,height=4,stages=k),f'3×4 open rooms · {k} stage(s)') for k in (1,2)],
    'width-five': [('open-rooms',dict(width=5,height=h,stages=1),f'Width 5 · height {h} · same local front') for h in (5,7)],
    'mixed-rooms': [('mixed-rooms',dict(rooms='AB'),'Mixed AB · 3×4 and 5×4 rooms')],
    'corner-bypass': [('corner-bypass',dict(height=6,stages=k),f'Height 6 · {k} stage(s) · outside bypass') for k in (1,2)],
    'top-entry': [('top-entry',dict(height=h),f'Top entry · height {h} · singleton front') for h in (4,6)],
    'controls': [(f,dict(width=5,height=6,**({'seed':0} if f=='random' else {})),f.title()+(' · seed 0' if f=='random' else '')) for f in ('open','staggered','random','barrier')],
}


def generate(output):
    output.mkdir(parents=True,exist_ok=True)
    evidence = {}
    for name, specs in PANELS.items():
        records = [(build(family,**parameters)[0],family,parameters,title) for family,parameters,title in specs]
        rows = 2 if name in ('staircase','corner-bypass','open-rooms') else 1
        cols = (len(records)+rows-1)//rows
        wide = max(r['width'] for r,*_ in records) > 20
        figsize = (13,7) if rows==2 else (13,4) if cols==4 else (9,4.7) if cols==2 else (11,4)
        fig, axes = plt.subplots(rows,cols,figsize=figsize,squeeze=False)
        for ax,(record,family,parameters,title) in zip(axes.flat,records):
            values={'wall':0,'ice':1,'pit':2}
            matrix=np.zeros((record['height'],record['width']),dtype=int)
            for x,y,kind in record['cells']:
                matrix[y,x]=values[kind]
            ax.imshow(matrix,origin='lower',cmap=ListedColormap(['#b6bfc8','#e1f2fa','#b04e49']),vmin=0,vmax=2)
            for point,label,color in ((record['start'],'S','#18613d'),(record['goal'],'G','#9a272d')):
                ax.text(*point,label,color=color,ha='center',va='center',weight='bold',fontsize=11,
                        bbox=dict(boxstyle='circle,pad=.12',facecolor='white',edgecolor=color,linewidth=.8))
            ax.set_xticks(np.arange(-.5,record['width'],1),minor=True)
            ax.set_yticks(np.arange(-.5,record['height'],1),minor=True)
            ax.grid(which='minor',color='#ffffff',lw=.5)
            ax.set_xticks([]);ax.set_yticks([]);ax.tick_params(which='both',length=0)
            ax.set_title(title,fontsize=12)
        fig.legend(handles=[Patch(facecolor=c,label=l) for c,l in (('#e1f2fa','Ice'),('#b6bfc8','Wall'),('#b04e49','Pit'))],
                   loc='lower center',ncol=3,frameon=False)
        fig.tight_layout(rect=(0,.07,1,1))
        target=output/(name+'.png');fig.savefig(target,dpi=170);plt.close(fig)
        evidence[name]={'figure_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
                        'examples':[{'family':f,'parameters':p,'geometry':r,
                                     'pddl_sha256':hashlib.sha256(render(r).encode()).hexdigest()}
                                    for r,f,p,t in records]}
    sources=[Path(__file__),*ROOT.joinpath('experiment_support/benchmark_generators').glob('frozenlake*.py')]
    metadata={'purpose':'Geometry illustrations only; no policies or planner runs',
              'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
              'figures':evidence}
    (output/'figures.json').write_text(json.dumps(metadata,indent=2)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args=parser.parse_args();generate(args.output)


if __name__=='__main__':main()
