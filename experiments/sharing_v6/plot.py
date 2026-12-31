"""Draw the held-out policy contrasts from the published summary on a fresh path."""
import json
import math
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

REPORT=Path(__file__).resolve().parents[2]/'research/reports/2026-12-31/transfer_v6'


def figure(data):
    z=2
    im=Image.new('RGB',(1290*z,1040*z),'white')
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
    entries=[('Always share','always'),('Prior statistical rule','frozen'),('Never share','never'),
             ('Deduplicate only','dedup'),('Retuned statistical rule','retuned'),
             ('Require matching population','matched'),('No uncertainty penalty','mean_only')]
    shifts=[('Both peers matched','00'),('Only C shifted','10'),
            ('Only D shifted','01'),('Both peers shifted','11')]
    policy=data['policies']
    rows=[(name,policy[k]['sent'],data['compared_with'][k]) for name,k in entries]
    groups=data['subgroups']
    parts=[(name,groups[k]['policies']['uncertain']['sent'],groups[k]['comparisons']['always'])
           for name,k in shifts]
    all_stats=[s for _,_,s in rows+parts]
    lo=min(0.,min(s['lo'] for s in all_stats))
    hi=max(0.,max(s['hi'] for s in all_stats))
    span=max(.0001,hi-lo)
    lo-=.07*span
    hi+=.07*span
    def point(v):
        return 448+(v-lo)*457/(hi-lo)
    label(43,32,'AGENT SHARING      /      TWO HELD-OUT DATASETS      /      42 CLASS PAIRS',15,green,True)
    label(43,79,'Does uncertainty-aware sharing reduce error?',35,ink,True)
    label(43,118,'Positive values favor the router. Each point shows a reduction in Brier loss, multiplied by 1,000 for readability.',18,soft)
    for i,(title,n) in enumerate([('TASKS','168'),('ROUTER SENDS',str(policy['uncertain']['sent'])+' / 336'),
                  ('ROUTER LOSS',f"{policy['uncertain']['brier']:.5f}"),('BROADCAST LOSS',f"{policy['always']['brier']:.5f}")]):
        x=42+304*i
        rect(x,144,293,65,'#eaf5f2' if i in (1,2) else '#f1f5f8')
        label(x+11,177,title,14,green if i in (1,2) else soft,True)
        label(x+280,177,n,23,ink,True,'rm')
    def panel(title,xs,y,base,color):
        label(44,y,title,23,ink,True)
        rect(40,y+24,1207,37,'#edf3f6')
        for x,txt,anchor in [(53,'COMPARATOR' if base else 'PEER POPULATION','lm'),
                   (404,'RULE SENDS' if base else 'ROUTER SENDS','rm'),
                   (675,'REDUCTION IN LOSS  ×  1,000','mm'),(1018,'ESTIMATE','rm'),(1227,'95% INTERVAL','rm')]:
            label(x,y+43,txt,14,soft,True,anchor)
        bot=y+61+43*len(xs)
        size=10**math.floor(math.log10((hi-lo)/4))
        while (hi-lo)/size>6:
            size*=2
        for k in range(math.ceil(lo/size),math.floor(hi/size)+1):
            x=point(k*size)
            rule(x,y+61,x,bot,'#647f8e' if k==0 else line,2 if k==0 else 1)
            label(x,bot+14,'0' if k==0 else f'{k*size*1000:+g}'.replace('-','−'),14,soft,False,'mm')
        for i,(name,n,s) in enumerate(xs):
            yy=y+83+43*i
            label(53,yy,name,17,ink,True)
            label(404,yy,str(n),17,soft,False,'rm')
            a,b=point(s['lo']),point(s['hi'])
            rule(a,yy,b,yy,color,3)
            for x in (a,b):
                rule(x,yy-6,x,yy+6,color,2)
            dot(point(s['gain']),yy,color)
            label(1018,yy,fmt(s['gain']),18,color,True,'rm')
            label(1227,yy,fmt(s['lo'])+' to '+fmt(s['hi']),17,ink,False,'rm')
    panel('Router compared with each rule',rows,250,True,green)
    panel('Router compared with always sharing, by peer population',parts,681,False,blue)
    rule(42,960,1244,960,line)
    label(44,985,'Whiskers show marginal two-sided 95% intervals. The report gives the two prespecified one-sided superiority tests.',16,ink,True)
    label(44,1013,'A shifted peer learned from a different negative class. Each population row covers 42 tasks with 84 possible reports.',16,soft)
    return im


if __name__=='__main__':
    img=figure(json.loads((REPORT/'analysis/test_summary.json').read_text()))
    with Path(sys.argv[1]).open('xb') as f:
        img.save(f,format='PNG')
