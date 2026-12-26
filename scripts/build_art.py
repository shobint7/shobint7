"""Local, one-off art: banner, portrait, project covers, stack and link buttons. Needs Pillow + ffmpeg."""
import base64, re, subprocess, tempfile, math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
R=Path(__file__).resolve().parent.parent; A=R/"assets"; SC=R/"scripts"
PF=R.parent/"shobin-portfolio"
FONT=str(PF/"src/fonts/Geist-Medium.otf")
MARK=re.search(r'<path d="([^"]+)"',(PF/"src/components/site/mark.tsx").read_text()).group(1)
PAPER=(251,251,250); INK=(20,19,18)

def banner():
    W,H,fps=1600,560,12
    shots=[(0.1,2.3),(6.1,1.35),(15.05,0.9),(19.1,2.6)]   # eye, lens, eclipse, horizon
    vw=1130; vh=vw*9//16
    top=[-60,-75,-75,-95]
    fade=Image.new("L",(vw,H),255); px=fade.load()
    for x in range(vw):
        d=min(x,vw-1-x)/300; v=int(255*(0 if d<=0 else 1 if d>=1 else d*d*(3-2*d)))
        for y in range(H): px[x,y]=v
    txt=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(txt)
    f=ImageFont.truetype(str(PF/"src/fonts/GeistSerif-Regular.ttf"),60); role=ImageFont.truetype(str(PF/"src/fonts/Geist-Regular.otf"),36)
    base=H//2+16; x=70
    for i,c in enumerate("Shobin Thomas"):      # -2% tracking, as on shobin.art
        d.text((x+f.getlength("Shobin Thomas"[:i])-i*1.2,base),c,font=f,fill=PAPER,anchor="ls")
    d.text((W-70,base),"Concept Designer",font=role,fill=PAPER,anchor="rs")
    seqs=[]
    for (t,l),ty in zip(shots,top):
        with tempfile.TemporaryDirectory() as td:
            subprocess.run(["ffmpeg","-v","error","-ss",str(t),"-t",str(l),"-i",str(PF/"public/film/intro.mp4"),"-vf",f"fps={fps},scale={vw}:{vh}",td+"/%03d.png"],check=True)
            s=[]
            for p in sorted(Path(td).glob("*.png")):
                im=Image.new("RGB",(vw,H)); im.paste(Image.open(p).convert("RGB"),(0,ty))
                c=Image.new("RGB",(W,H)); c.paste(im,((W-vw)//2,0),fade); s.append(c)
            seqs.append(s)
    n=4; out=[]
    for i,s in enumerate(seqs):          # short dissolves, looping back to the first shot
        nx=seqs[(i+1)%len(seqs)]
        out+=s[n if True else 0:len(s)-n]
        out+=[Image.blend(s[len(s)-n+k],nx[k],(k+1)/(n+1)) for k in range(n)]
    out=[Image.alpha_composite(o.convert("RGBA"),txt).convert("RGB") for o in out]
    out[0].save(A/"banner.webp",save_all=True,append_images=out[1:],duration=1000//fps,loop=0,quality=93,method=4)
    out[6].save(A/"banner-still.webp",quality=90,method=6)

def portrait():
    """Silhouette against a dithered glow that breathes; pixels only, transparent elsewhere."""
    w,h=110,136; cell=4
    im=Image.open(SC/"portrait.png").convert("L").crop((40,60,1500,1865)).resize((w,h),Image.LANCZOS)
    B=[[0,32,8,40,2,34,10,42],[48,16,56,24,50,18,58,26],[12,44,4,36,14,46,6,38],[60,28,52,20,62,30,54,22],[3,35,11,43,1,33,9,41],[51,19,59,27,49,17,57,25],[15,47,7,39,13,45,5,37],[63,31,55,23,61,29,53,21]]
    p=im.load(); N=24
    for theme,col in (("dark",PAPER),("light",INK)):
        fr=[]
        for k in range(N):
            a=math.sin(2*math.pi*k/N); f=Image.new("RGBA",(w,h),(0,0,0,0)); q=f.load()
            for y in range(h):
                for x in range(w):
                    sil=1-min(1,p[x,y]/200)
                    r=math.hypot((x-50)/56,(y-50)/62)
                    g=min(1,max(0,(1.0+0.07*a-r)*(2.6 if theme=='dark' else 1.1)))
                    # paper mode prints the figure itself, dark mode prints the light behind it
                    v=g*(1-sil) if theme=="dark" else max(sil*min(1,(h+6-y)/42), g*0.42*(1-sil))
                    if v>(B[y%8][x%8]+.5)/64: q[x,y]=col+(255,)
            fr.append(f.resize((w*cell,h*cell),Image.NEAREST))
        fr[0].save(A/f"portrait-{theme}.webp",save_all=True,append_images=fr[1:],duration=110,loop=0,lossless=True,method=6)
        fr[0].save(A/f"portrait-{theme}-still.webp",lossless=True)

def covers():
    for n,src,fx,fy in (("blurp","blurp/home",.5,.6),("nil","nil/home",.45,.5),("burgrix","burgrix-kitchen/home",.4,.6),("herzens","herzens/home",.5,0),("resilio","resilio/cover",.4,.5)):
        im=Image.open(PF/f"public/projects/{src}.webp").convert("RGB"); w,h=im.size; r=4/5
        cw,ch=(int(h*r),h) if w/h>r else (w,int(w/r))
        x=int((w-cw)*fx); y=int((h-ch)*fy)
        im.crop((x,y,x+cw,y+ch)).resize((560,700),Image.LANCZOS).save(A/f"work-{n}.webp",quality=84,method=6)

def fontcss():
    b=lambda w:base64.b64encode((SC/f"geist-{w}.woff2").read_bytes()).decode()
    return f"<style>@font-face{{font-family:G;src:url(data:font/woff2;base64,{b('Medium')})}}text{{font-family:G,system-ui,sans-serif}}</style>"

def stack():
    names=["figma-original","photoshop-original","illustrator-plain","aftereffects-original","blender-original","webflow-original","html5-original","css3-original","tailwindcss-original",
           "typescript-original","react-original","nextjs-original","threejs-original","nodejs-original","vercel-original","python-original","rust-original","swift-original"]
    T,G,C=76,14,9; W=C*T+(C-1)*G; H=2*T+G
    for theme,tile in (("dark","#1c1f24"),("light","#f1f1ef")):
        o=f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Figma, Photoshop, Illustrator, After Effects, Blender, Webflow, HTML, CSS, Tailwind, TypeScript, React, Next.js, Three.js, Node.js, Vercel, Python, Rust, Swift">'
        for i,n in enumerate(names):
            s=(SC/f"icons/{n}.svg").read_text(); s=re.sub(r"<\?xml.*?\?>|<!DOCTYPE.*?>","",s)
            k=f"i{i}_"; s=re.sub(r'\bid="',f'id="{k}',s); s=s.replace("url(#",f"url(#{k}").replace('href="#',f'href="#{k}')
            if n=="nextjs-original" and theme=="dark": s=s.replace("#fff","#141312").replace("white","#141312")
            if n=="illustrator-plain": s=s.replace("#330000","#ff9a00")
            x,y=(i%C)*(T+G),(i//C)*(T+G)
            fill="#fbfbfa" if theme=="dark" else "#141312"
            s=re.sub(r"<svg([^>]*)>",lambda m:f'<svg x="{x+18}" y="{y+18}" width="40" height="40" viewBox="0 0 128 128" fill="{fill}">',s,count=1)
            o+=f'<rect x="{x}" y="{y}" width="{T}" height="{T}" rx="18" fill="{tile}"/>{s}'
        (A/f"stack-{theme}.svg").write_text(o+"</svg>")

def buttons():
    f=ImageFont.truetype(FONT,16)
    for t in ("Portfolio","Behance","LinkedIn","Instagram","Email"):
        for theme in ("dark","light"):
            main=t=="Portfolio"; bg,fg={"dark":("#fbfbfa","#141312") if main else ("#1c1f24","#fbfbfa"),"light":("#141312","#fbfbfa") if main else ("#f1f1ef","#141312")}[theme]
            w=round(f.getlength(t))+44
            (A/f"link-{t.lower()}-{theme}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="42" viewBox="0 0 {w} 42" role="img" aria-label="{t}">{fontcss()}<rect width="{w}" height="42" rx="12" fill="{bg}"/><text x="{w/2}" y="26.6" font-size="16" text-anchor="middle" fill="{fg}">{t}</text></svg>')

for fn in (sys.argv[1:] or ["banner","portrait","covers","stack","buttons"]): globals()[fn]()
