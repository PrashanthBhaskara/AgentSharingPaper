"""Draw the two held-out questions from public results. Requires a new output path."""
import json
from pathlib import Path
import math
import sys

from PIL import Image, ImageDraw, ImageFont

OUT=Path(__file__).resolve().parents[2]/'research/reports/2026-12-31/gain_v5/analysis'


def figure(data):
    policies=data['policies']
    model=policies['ridge']
    order=[('never','Never share'),('always','Always share'),('exact','Exact deduplication'),
           ('statistical','Statistical rule'),('content','Content deduplication'),
           ('filtered','Content + threshold')]
    arms=[('exact','Exact copy'),('rewrite','Reordered copy'),('peer','New scout choice'),
          ('alternate','New alternative')]
    z=2
    im=Image.new('RGB',(1240*z,1020*z),'white')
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
    def signed(v):
        return f'{v:+.4f}'.replace('-','−')
    label(42,35,'EXPECTED GAIN     /     HELD-OUT TEST     /     96 TASKS',15,green,True)
    label(42,80,'When did sharing lower prediction error?',35,ink,True)
    label(42,118,'For each candidate, the router chooses between delivering that report and a fresh continuation with no report.',18,soft)
    for k,(title,num) in enumerate([('OFFERS','384'),('ROUTER SENDS',str(model['sends'])),
             ('SEND RATE',f"{model['rate']:.1%}"),('ROUTER MSE',f"{model['risk']:.5f}")]):
        x=40+k*293
        rect(x,148,280,65,'#eaf5f2' if k==3 else '#f1f5f8')
        label(x+15,181,title,14,soft,True)
        label(x+262,181,num,24,green if k==3 else ink,True,'rm')

    def panel(y,title,subtitle,count,entries,color,space):
        label(42,y,title,23,ink,True)
        label(42,y+33,subtitle,17,soft)
        rect(40,y+58,1160,37,'#edf3f6')
        for x,t,align in [(52,'COMPARISON' if y<400 else 'CANDIDATE','lm'),(364,count,'rm'),
                          (603,'MSE REDUCTION','mm'),(922,'ESTIMATE','rm'),(1177,'95% INTERVAL','rm')]:
            label(x,y+77,t,14,soft,True,align)
        lo=min([0.]+[row['lo'] for _,_,row in entries])
        hi=max([0.]+[row['hi'] for _,_,row in entries])
        span=max(hi-lo,.001)
        lo-=.06*span
        hi+=.06*span
        scale=lambda x:407+(x-lo)*400/(hi-lo)
        step=10**math.floor(math.log10((hi-lo)/4))
        while (hi-lo)/step>5:
            step*=2
        bottom=y+95+space*len(entries)
        for k in range(math.ceil(lo/step),math.floor(hi/step)+1):
            val=k*step
            xpos=scale(val)
            rule(xpos,y+95,xpos,bottom,'#78939e' if k==0 else line,2 if k==0 else 1)
            label(xpos,bottom+13,'0' if k==0 else f'{val:+.3f}'.replace('-','−'),14,soft,False,'mm')
        for i,(name,n,row) in enumerate(entries):
            yy=y+95+space*(i+.5)
            label(52,yy,name,17,ink,True)
            label(364,yy,str(n),17,soft,False,'rm')
            a,b=scale(row['lo']),scale(row['hi'])
            x=scale(row['gain'])
            rule(a,yy,b,yy,color,3)
            for v in (a,b):
                rule(v,yy-6,v,yy+6,color,2)
            draw.ellipse([xy(x-7,yy-7),xy(x+7,yy+7)],fill=color,outline='white',width=z)
            label(922,yy,signed(row['gain']),18,color,True,'rm')
            label(1177,yy,signed(row['lo'])+' to '+signed(row['hi']),17,ink,False,'rm')

    panel(256,'Did the router outperform simpler rules?',
          'Positive estimates favor the router. The count gives the number of messages each comparison rule would send.',
          'RULE SENDS',[(name,policies[k]['sends'],data['versus'][k]) for k,name in order],green,40)
    panel(655,'Which messages were useful on average?',
          'Each estimate compares delivery with silence across all 96 offers of that kind. The count shows the router’s choices.',
          'ROUTER SENDS',[(name,data['arms'][k]['policies']['ridge']['sends'],data['arms'][k]['offer'])
                         for k,name in arms],blue,40)
    rule(40,954,1200,954,line)
    label(42,981,'Panels use different scales. Intervals are marginal and account for task pairing. The report lists multiplicity-adjusted tests.',16,soft)
    return im


if __name__=='__main__':
    metrics=json.loads((OUT/'test_summary.json').read_text())
    image=figure(metrics)
    with Path(sys.argv[1]).open('xb') as f:
        image.save(f,format='PNG')
