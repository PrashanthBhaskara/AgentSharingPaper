"""Draw the held-out policy contrasts from the published summary on a fresh path."""
import json
import math
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

REPORT=Path(__file__).resolve().parents[2]/'research/reports/2026-12-31/competition_v7'


def figure(data,extra):
    z=2
    im=Image.new('RGB',(1290*z,980*z),'white')
    draw=ImageDraw.Draw(im)
    ink='#112b41'
    soft='#496377'
    line='#dae4ea'
    green='#007268'
    blue='#1d5f9e'
    def xy(x,y):
        return round(x*z),round(y*z)
    def rect(x,y,w,h,fill):
        draw.rectangle([xy(x,y),xy(x+w,y+h)],fill=fill)
    def rule(x,y,x1,y1,fill,w=1):
        draw.line([xy(x,y),xy(x1,y1)],fill=fill,width=w*z)
    def label(x,y,t,size=17,color=ink,b=False,anchor='lm'):
        path=Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if b else 'Arial.ttf')
        face=ImageFont.truetype(str(path) if path.exists() else
                                ('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf'),size*z)
        draw.text(xy(x,y),t,font=face,anchor=anchor,fill=color)
    def fmt(x):
        return f"{1000*x:+.2f}".replace('-','−')
    def dot(x,y,color):
        draw.ellipse([xy(x-6,y-6),xy(x+6,y+6)],fill=color,outline='white',width=z)
    entries=[('Always share','always'),('Prior statistical rule','frozen'),('Retuned cutoff','retuned'),
             ('Never share','never'),('Remove copies','dedup'),('Best probe score','probe'),
             ('Match population','matched'),('Direct regression','direct'),
             ('Assume adoption','certain_adoption'),('Uncertainty penalty','uncertain')]
    policy=data['policies']
    rows=[(name,policy[k],data['compared_with'][k]) for name,k in entries]
    lo=min(0.,min(s['lo'] for _,_,s in rows))
    hi=max(0.,max(s['hi'] for _,_,s in rows))
    span=max(.0001,hi-lo)
    lo-=.06*span
    hi+=.06*span
    def point(v):
        return 456+(v-lo)*449/(hi-lo)
    label(43,32,'AGENT SHARING      /      168 HELD-OUT TASKS      /      84 CLASS PAIRS',15,green,True)
    label(43,79,'Does predicting adoption reduce classification error?',34,ink,True)
    label(43,119,'A positive difference favors the two-stage router. Intervals reflect variation across class pairs within each dataset.',18,soft)
    ours=policy['two_stage']
    for i,(title,n) in enumerate([('REPORTS SENT',str(ours['sent'])+' / 504'),
                  ('SWITCHES',str(ours['switches'])+' / 168'),('ROUTER LOSS',f"{ours['brier']:.5f}"),
                  ('ALWAYS LOSS',f"{policy['always']['brier']:.5f}")]):
        x=42+304*i
        rect(x,144,293,65,'#eaf5f2' if i in (0,2) else '#f1f5f8')
        label(x+11,177,title,14,green if i in (0,2) else soft,True)
        label(x+280,177,n,23,ink,True,'rm')
    rect(40,237,1207,37,'#edf3f6')
    for x,txt,anchor in [(53,'COMPARATOR','lm'),(319,'SENT','rm'),(429,'LOSS','rm'),
               (682,'REDUCTION IN BRIER LOSS  ×  1,000','mm'),(1018,'ESTIMATE','rm'),(1227,'95% INTERVAL','rm')]:
        label(x,256,txt,14,soft,True,anchor)
    bot=274+41*len(rows)
    size=10**math.floor(math.log10((hi-lo)/4))
    while (hi-lo)/size>6:
        size*=2
    for k in range(math.ceil(lo/size),math.floor(hi/size)+1):
        x=point(k*size)
        rule(x,274,x,bot,'#647f8e' if k==0 else line,2 if k==0 else 1)
        label(x,bot+14,'0' if k==0 else f'{k*size*1000:+g}'.replace('-','−'),14,soft,False,'mm')
    for i,(name,stats,s) in enumerate(rows):
        yy=295+41*i
        color=green if i<2 else blue
        label(53,yy,name,17,ink,i<2)
        label(319,yy,str(stats['sent']),17,soft,False,'rm')
        label(429,yy,f"{stats['brier']:.5f}",17,soft,False,'rm')
        a,b=point(s['lo']),point(s['hi'])
        rule(a,yy,b,yy,color,3)
        for x in (a,b):
            rule(x,yy-5,x,yy+5,color,2)
        dot(point(s['gain']),yy,color)
        label(1018,yy,fmt(s['gain']),18,color,True,'rm')
        label(1227,yy,fmt(s['lo'])+' to '+fmt(s['hi']),17,ink,False,'rm')
    rule(42,356,1244,356,line)
    label(44,754,'What changed relative to sending all three reports?',23,ink,True)
    counts=extra['changes']
    flow=[('Same classifier','same'),('Stayed local instead','prevented'),
          ('Switched from local','induced'),('Used another peer','substituted')]
    for i,(name,k) in enumerate(flow):
        x=42+i*304
        rect(x,784,293,81,'#f1f5f8')
        label(x+12,805,name,17,ink,True)
        label(x+12,840,str(counts[k]['tasks'])+(' task' if counts[k]['tasks']==1 else ' tasks'),18,green,True)
        wins,losses=counts[k]['win'],counts[k]['loss']
        label(x+281,840,f'{wins} better / {losses} worse',15,soft,False,'rm')
    rule(42,896,1244,896,line)
    label(44,920,'The first two comparisons follow a fixed testing order. All whiskers are marginal two-sided 95% intervals.',16,ink,True)
    label(44,947,'Each policy had the same 48 or 96 peer bytes for a given task. Loss is mean squared error on held-out binary labels.',16,soft)
    return im


if __name__=='__main__':
    data=[json.loads((REPORT/'analysis'/file).read_text()) for file in ('test_summary.json','mechanisms.json')]
    img=figure(*data)
    with Path(sys.argv[1]).open('xb') as f:
        img.save(f,format='PNG')
