"""Render a forest plot from the public metrics. A new PNG path is mandatory."""
import json
from pathlib import Path
import math
import sys

from PIL import Image, ImageDraw, ImageFont

OUT=Path('research/reports/2026-12-30/novelty_v4')


def figure(data):
    c=data['primary']['comparisons']
    means=data['primary']['arms']
    rows=[('New vs. repeat',c['new_vs_repeat']),('New vs. silence',c['new_vs_silent']),
          ('Repeat vs. silence',c['repeat_vs_silent'])]
    for model,name in [('gpt-6-luna','Luna'),('gpt-6.3-astra','Astra')]:
        for effort in ['low','high']:
            rows.append((name+'   ·   '+effort.capitalize(),
                         data['settings'][model+'/'+effort]['comparisons']['new_vs_repeat']))
    z=2
    im=Image.new('RGB',(1220*z,880*z),'white')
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
    label(44,34,'AGENT SHARING     /     64 TASKS     /     512 MATCHED COMPARISONS',15,green,True)
    label(44,79,'How much did a new finding help?',36,ink,True)
    label(44,120,'Positive gain means the first policy reduced error. Whiskers show marginal 95% intervals across tasks.',18,soft)
    for k,(arm,name) in enumerate([('silent','SILENCE'),('repeat','REPEATED REPORT'),('new','NEW REPORT')]):
        x=40+k*384
        rect(x,152,365,70,'#e9f5f2' if k==2 else '#eff4f7')
        label(x+14,187,name,15,green if k==2 else soft,True)
        label(x+344,187,f'{means[arm]:.5f}',26,ink,True,'rm')
    label(44,246,'Mean test MSE against the known signal, after validation. Lower is better.',16,soft)
    for y,title in [(279,'POLICY COMPARISONS'),(488,'NEW VS. REPEAT')]:
        rect(36,y,1146,37,'#eff4f7')
        label(49,y+19,title,14,soft,True)
        label(526,y+19,'REDUCTION IN ERROR',14,soft,True,'mm')
        label(894,y+19,'GAIN',14,soft,True,'rm')
        label(1114,y+19,'95% INTERVAL',14,soft,True,'rm')
    lo=min([0.]+[row['lo'] for _,row in rows])
    hi=max([0.]+[row['hi'] for _,row in rows])
    delta=max(.001,hi-lo)
    lo-=.06*delta
    hi+=.06*delta
    scale=lambda v:277+480*(v-lo)/(hi-lo)
    step=10**math.floor(math.log10((hi-lo)/4))
    while (hi-lo)/step>6:
        step*=2
    for k in range(math.ceil(lo/step),math.floor(hi/step)+1):
        val=k*step
        xpos=scale(val)
        for y1,y2 in [(316,475),(525,739)]:
            rule(xpos,y1,xpos,y2,'#75909e' if k==0 else line,2 if k==0 else 1)
        label(xpos,762,'0' if k==0 else f'{val:+.3f}'.replace('-','−'),14,soft,False,'mm')
    for i,(name,row) in enumerate(rows):
        y=343+i*53 if i<3 else 552+(i-3)*53
        color=green if i<3 else blue
        label(49,y,name,18,ink,True)
        a,b=scale(row['lo']),scale(row['hi'])
        x=scale(row['gain'])
        rule(a,y,b,y,color,3)
        for v in (a,b):
            rule(v,y-7,v,y+7,color,2)
        draw.ellipse([xy(x-7,y-7),xy(x+7,y+7)],fill=color,outline='white',width=z)
        label(894,y,signed(row['gain']),19,color,True,'rm')
        label(1165,y,signed(row['lo'])+' to '+signed(row['hi']),17,ink,False,'rm')
    rule(40,790,1179,790,line)
    label(44,815,'Every report was new at one checkpoint and repeated at the other. All three arms shared the same fitting data.',16,ink,True)
    label(44,847,'Task seeds are the independent units. The model and effort breakdown is exploratory. See the report for adjusted tests.',16,soft)
    return im


if __name__=='__main__':
    metrics=json.loads((OUT/'metrics.json').read_text())
    image=figure(metrics)
    with Path(sys.argv[1]).open('xb') as f:
        image.save(f,format='PNG')
