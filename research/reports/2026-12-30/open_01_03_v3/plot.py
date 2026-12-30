"""Plot task-level and average sharing effects from metrics.json. Use a new PNG path."""
import json
import math
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = Path('research/reports/2026-12-30/open_01_03_v3')
NAMES = {'gpt-6-luna/low':'Luna   ·   Low', 'gpt-6-luna/high':'Luna   ·   High',
         'gpt-6.3-astra/low':'Astra   ·   Low', 'gpt-6.3-astra/high':'Astra   ·   High'}


def figure(d):
    rows = [(v,d['settings'][k]) for k,v in NAMES.items()]+[('All receivers',d['primary'])]
    tasks = ('dev_01','dev_02','dev_03')
    width,height,z = 1200,740,2
    canvas = Image.new('RGB',(width*z,height*z),'white')
    g = ImageDraw.Draw(canvas)
    ink,soft,grid = '#112e44','#4e6677','#d8e4ea'
    good,bad = '#007568','#af421e'
    def xy(x,y):
        return round(x*z),round(y*z)
    def rect(x,y,a,b,c):
        g.rectangle((xy(x,y),xy(a,b)),fill=c)
    def text(x,y,s,pt=17,c=ink,bold=False,align='lm'):
        p = Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if bold else 'Arial.ttf')
        f = ImageFont.truetype(str(p) if p.exists() else ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'),pt*z)
        g.text(xy(x,y),s,font=f,fill=c,anchor=align)
    def signed(v):
        return ('0.0000' if abs(v)<.00005 else f'{v:+.4f}').replace('-','−')
    def color(v):
        return good if v>0 else bad if v<0 else soft
    text(40,35,'FIVE-AGENT EXPERIMENT     /     OPEN-ENDED REGRESSION     /     THREE TASKS',14,good,True)
    text(40,83,'Did sharing help the next agent?',36,ink,True)
    text(40,127,'Each task starts from five frozen models. A recipient gets one peer report or continues in silence.',19,soft)
    rect(40,159,54,173,bad)
    text(65,166,'Higher error with a message',16,ink)
    rect(331,159,345,173,good)
    text(356,166,'Lower error with a message',16,ink)
    text(1158,166,'Bars share one scale and start at zero.',16,soft,False,'rm')
    rect(29,200,1171,240,'#ebf2f5')
    text(42,220,'RECEIVER  /  EFFORT',14,soft,True)
    mids = [307,472,637]
    for x,t in zip(mids,tasks):
        text(x,220,t.upper(),14,soft,True,'mm')
    for x,s in [(861,'SILENT'),(995,'SHARED'),(1153,'MEAN GAIN')]:
        text(x,220,s,14,soft,True,'rm')
    extent = max(abs(r['task_gain'][t]) for _,r in rows for t in tasks) or 1
    for i,(label,r) in enumerate(rows):
        y = 280+76*i
        if i==4:
            rect(29,y-37,1171,y+38,'#f0f5f7')
        if i:
            rect(29,y-38,1171,y-38,grid)
        text(42,y,label,19,ink,True)
        for x,t in zip(mids,tasks):
            v = r['task_gain'][t]
            text(x,y-11,signed(v),18,color(v),True,'mm')
            rect(x-67,y+14,x+67,y+14,grid)
            pos = x+64*v/extent
            rect(min(x,pos),y+10,max(x,pos),y+18,color(v))
            rect(x-0.5,y+6,x+.5,y+22,ink)
        rect(727,y-24,727,y+24,grid)
        for x,k in [(861,'silent_risk'),(995,'shared_risk')]:
            text(x,y,f'{r[k]:.4f}',20,ink,i==4,'rm')
        text(1153,y,signed(r['gain']),21,color(r['gain']),True,'rm')
    text(41,650,'Gain = silent error − shared error. The last three columns average the three tasks equally.',18,ink,True)
    text(41,685,'Error is test MSE against the true signal after validation. Each condition was sampled twice.',16,soft)
    text(41,711,'The 192 paired comparisons share controls and checkpoints. Only three independent task seeds were tested.',16,soft)
    return canvas


if __name__=='__main__':
    data = json.loads((HERE/'metrics.json').read_text())
    image = figure(data)
    with Path(sys.argv[1]).open('xb') as output:
        image.save(output,format='PNG')
