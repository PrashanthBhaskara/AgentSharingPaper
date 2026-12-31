"""Draw a close view of the two planned comparisons from the published summary on a fresh path."""
import json
import math
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

REPORT=Path(__file__).resolve().parents[2]/'research/reports/2026-12-31/transfer_v6'


def figure(data):
    z=2
    im=Image.new('RGB',(1230*z,804*z),'white')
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
    a=data['compared_with']['always']
    b=data['compared_with']['frozen']
    label(42,37,'TEST SET     /     168 TASKS     /     42 CLASS PAIRS',15,green,True)
    label(42,83,'What changed when the router withheld a report?',35,ink,True)
    label(42,124,'Each square represents one task, sorted by outcome. Lower Brier loss means better probability forecasts.',18,soft)
    groups=[(168-a['disagree'],'Both reports delivered','#dce5ec'),
            (a['disagree']-a['task_wins']-a['task_losses'],'One withheld, same loss','#8ba0b2'),
            (a['task_wins'],'One withheld, lower loss',green),
            (a['task_losses'],'One withheld, higher loss','#c35730')]
    i=0
    for k,(n,t,c) in enumerate(groups):
        for _ in range(n):
            rect(44+(i%28)*24,168+(i//28)*24,20,20,c)
            i+=1
        y=179+k*39
        rect(793,y-9,18,18,c)
        label(880,y,str(n),21,ink,True,'rm')
        label(900,y,t,18,soft)
    rule(42,346,1188,346,line)
    label(42,389,'Change in Brier loss versus each benchmark',25,ink,True)
    label(42,424,'Positive values favor the router. Each row has its own scale and a two-sided 95% interval.',17,soft)
    def signed(v):
        return f'{v:+.6f}'.replace('-','−')
    for i,(title,row,scale) in enumerate([('Always share',a,.0003),('Prior statistical rule',b,.006)]):
        yy=500+i*136
        label(42,yy-8,title,20,ink,True)
        label(42,yy+21,'One-sided p = '+f"{row['one_sided_p']:.3f}",16,soft)
        axis=lambda x:580+x*274/scale
        rule(306,yy,854,yy,line,2)
        for t in (-scale,0,scale):
            x=axis(t)
            rule(x,yy-18,x,yy+18,'#657d8c' if t==0 else line,1)
            label(x,yy+39,'0' if t==0 else f'{t:+g}'.replace('-','−'),15,soft,False,'mm')
        rule(axis(row['lo']),yy,axis(row['hi']),yy,blue,3)
        for x in (axis(row['lo']),axis(row['hi'])):
            rule(x,yy-9,x,yy+9,blue,2)
        x=axis(row['gain'])
        draw.ellipse([xy(x-8,yy-8),xy(x+8,yy+8)],fill=blue,outline='white',width=z)
        label(1186,yy-10,signed(row['gain']),22,ink,True,'rm')
        label(1186,yy+21,signed(row['lo'])+' to '+signed(row['hi']),17,soft,False,'rm')
    rule(42,708,1188,708,line)
    label(42,738,'Neither comparison established superiority. The first test had to pass before the second could support a claim.',17,ink,True)
    label(42,773,'The second p-value is descriptive. The protocol and full results include the fixed testing order and uncertainty checks.',16,soft)
    return im


if __name__=='__main__':
    img=figure(json.loads((REPORT/'analysis/test_summary.json').read_text()))
    with Path(sys.argv[1]).open('xb') as f:
        img.save(f,format='PNG')
