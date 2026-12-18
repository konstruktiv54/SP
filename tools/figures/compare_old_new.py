import pymupdf,os,sys
V=r"D:/CloudDisk/Документы/ObsidianVault/Нормативы/СП 260.1325800.2023 (издание 2023)/images/"
N=sys.argv[1]; names=sorted(os.listdir(N)) if len(sys.argv)<4 else sys.argv[3].split('|')
per=int(sys.argv[2]) if len(sys.argv)>2 else 3
for n in range(0,len(names),per):
    doc=pymupdf.open(); H=330; pg=doc.new_page(width=1400,height=H*per)
    for k,f in enumerate(names[n:n+per]):
        f=f if f.endswith('.png') else f+'.png'
        y=k*H; pg.insert_text((5,y+12),f[:-4],fontsize=11,fontname="helv")
        pg.draw_line((0,y),(1400,y),color=(0.6,0.6,0.6))
        pg.draw_line((700,y),(700,y+H),color=(0.6,0.6,0.6))
        if os.path.exists(V+f): pg.insert_image(pymupdf.Rect(5,y+16,695,y+H-4),filename=V+f)
        pg.insert_image(pymupdf.Rect(705,y+16,1395,y+H-4),filename=os.path.join(N,f))
    pg.get_pixmap(dpi=90).save(f"cmp_{n//per:02d}.png")
