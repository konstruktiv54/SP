import pymupdf, re, sys, os
import numpy as np
SRC=r"D:/_Библиотека/СНиП/СП260 оригинал/SP-260.pdf"
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True)
d=pymupdf.open(SRC)
DPI=600
def render(pn,clip,masks=(),dpi=DPI):
    p=d[pn-1]
    pix=p.get_pixmap(dpi=dpi,clip=pymupdf.Rect(clip),colorspace=pymupdf.csGRAY)
    a=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width).copy()
    k=dpi/72; cx,cy=clip[0],clip[1]
    for m in masks:
        x0,y0,x1,y1=[int(round(v)) for v in ((m[0]-cx)*k,(m[1]-cy)*k,(m[2]-cx)*k,(m[3]-cy)*k)]
        a[max(0,y0):max(0,y1),max(0,x0):max(0,x1)]=255
    return a
def trim(a,pad=16):
    ys,xs=np.where(a<200)
    if len(xs)==0: return a
    y0,y1,x0,x1=max(0,ys.min()-pad),min(a.shape[0],ys.max()+pad+1),max(0,xs.min()-pad),min(a.shape[1],xs.max()+pad+1)
    return a[y0:y1,x0:x1]
def stack(parts,gap=60):
    w=max(p.shape[1] for p in parts)
    rows=[]
    for i,p in enumerate(parts):
        q=np.full((p.shape[0],w),255,np.uint8); q[:, :p.shape[1]]=p; rows.append(q)
        if i<len(parts)-1: rows.append(np.full((gap,w),255,np.uint8))
    return np.vstack(rows)
def save(a,name):
    pix=pymupdf.Pixmap(pymupdf.csGRAY,a.shape[1],a.shape[0],a.tobytes(),False)
    pix.set_dpi(DPI,DPI); pix.save(os.path.join(OUT,name+'.png'))
    print(name,a.shape[1],'x',a.shape[0])
# ---- figures, auto
def lines(p):
    out=[]
    for b in p.get_text("dict")["blocks"]:
        for l in b.get("lines",[]):
            t=''.join(x['text'] for x in l['spans'])
            if t.strip(): out.append((pymupdf.Rect(l['bbox']),max(x['size'] for x in l['spans']),t))
    return out
def spans(p): return [(pymupdf.Rect(s['bbox']),s['size'],s['text']) for b in p.get_text("dict")["blocks"] for l in b.get("lines",[]) for s in l["spans"] if s['text'].strip()]
LEG=re.compile(r'(^|[\s;,])([а-яa-zA-ZХРN]|\d)\s*–\s')
def caption(pn,num,sheet=None):
    for b in d[pn-1].get_text("blocks"):
        m=re.match(r'Рисунок\s+(\d+\.\d+)(,\s*лист\s*(\d))?',b[4].strip())
        if m and m.group(1)==num and (sheet is None or m.group(3)==str(sheet)): return pymupdf.Rect(b[:4])
    raise SystemExit(f'no caption {num} p{pn}')
def auto(pn,num,sheet=None,ytop=None,ybot=None,extra_masks=()):
    p=d[pn-1]; cr=caption(pn,num,sheet)
    if ytop is None:
        ytop=55
        for r,sz,t in lines(p):
            if sz>=13 and r.y1<=cr.y0 and len(re.sub(r'\s+',' ',t.strip()))>20: ytop=max(ytop,r.y1+1)
        for b in p.get_text("blocks"):
            if re.match(r'Рисунок',b[4].strip()) and b[3]<cr.y0: ytop=max(ytop,b[3]+1)
    ybot=ybot or cr.y0-1
    masks=list(extra_masks)
    last=None
    for r,sz,t in sorted(lines(p),key=lambda z:z[0].y0):
        if not (r.y0>=ytop and r.y1<=ybot+1): continue
        if (LEG.search(t) and r.width>100) or (last is not None and 0<r.y0-last<12 and r.width>60 and sz<13):
            masks.append((r.x0-1,r.y0-1,r.x1+1,r.y1+1)); last=r.y1
    return trim(render(pn,(45,ytop,555,ybot),masks))
def textline(pn,startswith):
    for r,sz,t in lines(d[pn-1]):
        if startswith in t: return r
    raise SystemExit(f'no line {startswith} p{pn}')
only=sys.argv[2].split('|') if len(sys.argv)>2 else None
def want(n): return only is None or n in only
simple={'5.1':29,'5.2':30,'5.3':30,'5.4':31,'7.1':38,'7.2':38,'7.5':44,'7.9':58,'7.10':61,'7.12':67,'7.13':70,
        '8.2':81,'8.3':84,'8.4':85,'8.5':86,'8.7':96,'8.8':100,'8.9':103,'8.10':104,'8.11':109,'8.12':111,'9.1':114}
if want('Рисунок 7.14'): save(auto(70,'7.14',ytop=566),'Рисунок 7.14')
over={'7.4':(42,575),'7.6':(45,'рисунке 7.6'),'8.1':(75,'рисунок 8.1)'),'8.6':(91,'8.6).')}
for num,(pn,y) in over.items():
    if want('Рисунок '+num): save(auto(pn,num,ytop=y if isinstance(y,(int,float)) else textline(pn,y).y1+1),'Рисунок '+num)
for num,pn in simple.items():
    if want('Рисунок '+num): save(auto(pn,num),'Рисунок '+num)
if want('Рисунок 7.3'):
    c1=caption(41,'7.3',1); c2=caption(41,'7.3',2)
    leg=textline(41,'средняя точка')  # first legend line
    a1=auto(41,'7.3',1)
    a2=trim(render(41,(45,textline(41,'примыкающего к углу').y1+1,555,c2.y0-1),[(leg.x0-12,leg.y0-3,555,c2.y0)]))
    save(stack([a1,a2]),'Рисунок 7.3')
if want('Рисунок 7.7'):
    sa=textline(52,'а) Фактическая'); sb=textline(52,'б) Эквивалентная')
    save(trim(render(52,(45,55,555,sa.y0-1))),'Рисунок 7.7 лист 1')
    save(trim(render(52,(45,sa.y1+1,555,sb.y0-1))),'Рисунок 7.7 лист 2')
if False:
    c=caption(52,'7.7'); ra=d[51].get_image_rects(d[51].get_images()[0][0])[0]; rb=d[52].get_image_rects(d[52].get_images()[0][0])[0]
    save(stack([trim(render(52,(ra.x0,ra.y0,ra.x1,ra.y1))),trim(render(53,(rb.x0,rb.y0,rb.x1,rb.y1)))]),'Рисунок 7.8')
if False:
    r=d[63].get_image_rects(d[63].get_images()[0][0])[0]
    a=trim(render(64,(r.x0,r.y0,r.x1,r.y1))); save(np.ascontiguousarray(np.rot90(a,-1)),'Рисунок 7.11')
if want('Рисунок 7.15'):
    c=caption(72,'7.15'); sa=textline(72,'а) Пластина'); sb=textline(72,'б) Пластина')
    save(trim(render(72,(45,60,555,sa.y0-1))),'Рисунок 7.15 а')
    save(trim(render(72,(45,sa.y1+1,555,sb.y0-1))),'Рисунок 7.15 б')
# ---- tables
def cells(pn,ti=0): return d[pn-1].find_tables().tables[ti].rows
def cell(pn,ti,r,c,name,mask_text=None):
    if not want(name): return
    x0,y0,x1,y1=cells(pn,ti)[r].cells[c]
    m=[]
    if mask_text:
        t=textline(pn,mask_text)
        sp=[(r,tx) for r,sz,tx in spans(d[pn-1]) if r.intersects(t)]
        keep=[r for r,tx in sp if len(tx.strip())<=2]
        for r,tx in sp:
            if len(tx.strip())<=2: continue
            ys=max([k.y1 for k in keep if k.intersects(r)]+[r.y0])
            m.append((r.x0-0.5,ys+0.2,r.x1+0.5,r.y1+0.5))
            xs=[r.x0-0.5]+sum([[k.x0-0.3,k.x1+0.3] for k in sorted(keep,key=lambda k:k.x0) if k.intersects(r)],[])+[r.x1+0.5]
            for a,b in zip(xs[::2],xs[1::2]): m.append((a,r.y0-0.5,b,ys+0.2))
    save(trim(render(pn,(x0+2.5,y0+2.5,x1-2.5,y1-2.5),m)),name)
for i,r in enumerate((1,2,3)): cell(36,0,r,0,f'Таблица 7.1 схема {i+1}')
for i,r in enumerate((0,1)): cell(37,0,r,0,f'Таблица 7.1 схема {i+4}')
for i,r in enumerate((1,2,3)): cell(49,0,r,0,f'Таблица 7.2 схема {i+1}')
for i,r in enumerate((1,2,5,6)): cell(50,0,r,0,f'Таблица 7.3 схема {i+1}')
for i,(r,c) in enumerate(((1,1),(1,2),(2,1),(2,2))): cell(60,0,r,c,f'Таблица 7.4 схема {i+1}')
for i,r in enumerate((1,2,3,4)): cell(80,0,r,0,f'Таблица 8.3 сечение {i+1}',mask_text='или другое' if r==4 else None)
for i,r in enumerate((1,2)): cell(93,1,r,0,f'Таблица 8.5 эпюра {i+1}')
for i,r in enumerate(range(6)): cell(94,0,r,0,f'Таблица 8.5 эпюра {i+3}')
