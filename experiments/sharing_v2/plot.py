"""Render paired block effects and measured resource weights into a fresh PNG."""
from pathlib import Path
import sys, json, math
from PIL import Image, ImageDraw, ImageFont

NAMES={'gpt-6-luna/low':'Luna  ·  Low','gpt-6-luna/high':'Luna  ·  High',
       'gpt-6.3-astra/low':'Astra  ·  Low','gpt-6.3-astra/high':'Astra  ·  High'}
MODES={'fresh':'Fresh sample','repeated':'Same evidence','subgroup':'Subgroup sample'}


def draw(folder):
    table=json.loads((folder/"metrics.json").read_text())
    atlas=[]
    for k,name in NAMES.items():
        x=table['cells'][k]
        u=table["usage"][k]
        atlas.append((name,x,x["silent"]["risk"],x["share"]["risk"],u["rate_units"]/(u['calls']*6)))
    for k,name in MODES.items():
        x=table["regimes"][k]
        atlas.append((name,x,x["silent"],x["share"],None))
    allrow=table["primary"]
    atlas.append(("All conditions",allrow,table["arms"]["risk"]["silent"],table["arms"]["risk"]["share"],None))
    w,h,S=1190,866,2
    image=Image.new("RGB",(S*w,S*h),"white")
    p=ImageDraw.Draw(image)
    def xy(x,y):
        return round(x*S),round(y*S)
    def line(x,y,a,b,col,size=1):
        p.line([xy(x,y),xy(a,b)],fill=col,width=S*size)
    ink="#132d40"
    blue="#165d94"
    green="#007863"
    soft="#506575"
    muted="#e1e7ed"
    def label(x,y,s,pt=16,color=ink,bold=False,anchor='lm'):
        path=Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if bold else 'Arial.ttf')
        fnt=ImageFont.truetype(str(path) if path.exists() else ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'),pt*S)
        p.text(xy(x,y),s,fill=color,font=fnt,anchor=anchor)
    def nums(v):return f"{v:+.4f}".replace("-","−")
    label(38,34,"SHARING EXPERIMENT     /     288 CASES     /     48 INDEPENDENT BLOCKS",15,green,True)
    label(38,82,"How much did a peer report change prediction error?",34,ink,True)
    label(38,126,"Gain is the reduction in error after validation. Positive values favor sharing.",19,soft)
    lo=min(0.,min(v[1]["lo"] for v in atlas))
    hi=max(0.,max(v[1]["hi"] for v in atlas))
    span=max(.005,hi-lo)
    lo,hi=lo-.08*span,hi+.08*span
    def scale(v):return 500+385*(v-lo)/(hi-lo)
    for y,name in [(165,'RECEIVER  /  EFFORT'),(436,'PEER EVIDENCE')]:
        p.rectangle([xy(27,y),xy(w-28,y+38)],fill='#edf3f6')
        label(39,y+20,name,14,soft,True)
        label(310,y+20,"SILENT",14,soft,True,"rm")
        label(430,y+20,"SHARED",14,soft,True,"rm")
        label(692,y+20,"GAIN WITH 95% INTERVAL",14,soft,True,"mm")
        label(1002,y+20,"GAIN",14,soft,True,"rm")
        if y==165:label(1142,y+20,"UNITS / CASE",14,soft,True,"rm")
    lowtick=math.floor((lo+.03*span)*1000)/1000
    hightick=math.ceil((hi-.03*span)*1000)/1000
    ticks=[t for t in (lowtick,0.,hightick) if t==0 or abs(t)>.1*span]
    for tick in ticks:
        x=scale(tick)
        for a,b in [(204,393),(475,672)]:
            line(x,a,x,b,'#7792a2' if tick==0 else muted,2 if tick==0 else 1)
            label(x,b+17,('0' if tick==0 else f'{tick:+.3f}'.replace('-','−')),14,soft,False,'mm')
    for i,(name,r,solo,shared,units) in enumerate(atlas):
        y=228+47*i if i<4 else 500+48*(i-4)
        if i==7:line(28,y-22,w-28,y-22,'#b4c4ce')
        col=blue if i<4 else green
        if i==7:col=ink
        label(39,y,name,18,ink,True)
        label(310,y,f'{solo:.4f}',18,ink,False,'rm')
        label(430,y,f'{shared:.4f}',18,ink,False,'rm')
        a,b=scale(r["lo"]),scale(r["hi"])
        x=scale(r["mean"])
        line(a,y,b,y,col,3)
        line(a,y-6,a,y+6,col,2)
        line(b,y-6,b,y+6,col,2)
        p.ellipse([xy(x-6,y-6),xy(x+6,y+6)],fill=col,outline=col)
        label(1002,y,nums(r["mean"]),18,col,True,'rm')
        if units is not None:
            label(1142,y,f"{units:.4f}",18,soft,False,'rm')
    line(28,721,w-28,721,muted,2)
    label(39,751,"Each setting used the same six-case blocks and the same frozen donor recommendations.",17,ink)
    label(39,783,"Intervals use paired block means. They are marginal intervals and do not test differences between settings.",16,soft)
    label(39,814,"Units apply Standard credit weights to receiver tokens. They exclude sender use and are not a bill.",16,soft)
    with (folder/"sharing_effects.png").open("xb") as f:
        image.save(f,format="PNG")


if __name__=="__main__":
    draw(Path(sys.argv[1]))
