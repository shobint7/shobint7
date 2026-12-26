"""Draws stats and the commit graph from the GitHub API. Standard library only; run daily by the workflow."""
import base64, datetime as dt, json, os, sys, urllib.request
from pathlib import Path
SC=Path(__file__).resolve().parent; OUT=Path(sys.argv[1] if len(sys.argv)>1 else SC.parent/"dist"); OUT.mkdir(parents=True,exist_ok=True)
USER="shobint7"
q='query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}'
req=urllib.request.Request("https://api.github.com/graphql",json.dumps({"query":q,"variables":{"u":USER}}).encode(),{"Authorization":"bearer "+os.environ["GITHUB_TOKEN"],"User-Agent":"profile-readme"})
res=json.load(urllib.request.urlopen(req))
if res.get("errors"): sys.exit(str(res["errors"]))
cal=res["data"]["user"]["contributionsCollection"]["contributionCalendar"]; weeks=[w["contributionDays"] for w in cal["weeks"]]
days=[d for w in weeks for d in w]
L={"NONE":0,"FIRST_QUARTILE":1,"SECOND_QUARTILE":2,"THIRD_QUARTILE":3,"FOURTH_QUARTILE":4}

def streaks():
    best=run=0
    for d in days: run=run+1 if d["contributionCount"] else 0; best=max(best,run)
    cur=0; ds=days[:]
    if ds and not ds[-1]["contributionCount"]: ds=ds[:-1]      # today may still be empty
    for d in reversed(ds):
        if not d["contributionCount"]: break
        cur+=1
    return cur,best
cur,best=streaks(); active=sum(1 for d in days if d["contributionCount"])
font=base64.b64encode((SC/"geist-Medium.woff2").read_bytes()).decode()
CSS=f"@font-face{{font-family:G;src:url(data:font/woff2;base64,{font})}}text{{font-family:G,system-ui,sans-serif}}"
THEME={"dark":dict(bg="#1c1f24",fg="#fbfbfa",mu="#a3a6ab",line="#33373d",lv=["#1c1f24","#5a2c0c","#9a4710","#dd6512","#ff8a2b"],snake="#fbfbfa"),
       "light":dict(bg="#f1f1ef",fg="#141312",mu="#62625f",line="#dcdcd8",lv=["#ebebe8","#ffd3ae","#ffa761","#f27a1c","#c4540a"],snake="#141312")}

def stats(name,t):
    W,H=846,150; items=[(f"{cal['totalContributions']:,}","contributions in a year"),(str(active),"active days"),(str(cur),"day streak now"),(str(best),"longest streak")]
    o=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{"; ".join(a+" "+b for a,b in items)}"><style>{CSS}</style><rect width="{W}" height="{H}" rx="20" fill="{t["bg"]}"/>'
    c=W/4
    for i,(a,b) in enumerate(items):
        x=c*i+c/2
        if i: o+=f'<path d="M{c*i} 38V112" stroke="{t["line"]}"/>'
        o+=f'<text x="{x}" y="82" font-size="46" letter-spacing="-1.4" text-anchor="middle" fill="{t["fg"]}">{a}</text><text x="{x}" y="110" font-size="15" text-anchor="middle" fill="{t["mu"]}">{b}</text>'
    (OUT/f"stats-{name}.svg").write_text(o+"</svg>")

def route():
    """Walk to the nearest uneaten day each time, avoiding the snake's own body."""
    left={(x,y) for x,w in enumerate(weeks) for y,d in enumerate(w) if d["contributionCount"]}
    # calendar's first week can start mid-week; index by weekday instead
    left=set(); 
    for x,w in enumerate(weeks):
        for d in w:
            if d["contributionCount"]: left.add((x,(dt.date.fromisoformat(d["date"]).weekday()+1)%7))
    p=(0,3); path=[(-1,3),p]; eaten={}
    if p in left: left.discard(p); eaten[p]=1
    n=len(weeks)
    while left:
        t=min(left,key=lambda c:(abs(c[0]-p[0])+abs(c[1]-p[1])+c[0]*.35,c))
        body=set(path[-6:]); opts=[(p[0]+a,p[1]+b) for a,b in ((1,0),(0,1),(0,-1),(-1,0))]
        opts=[c for c in opts if 0<=c[0]<n and 0<=c[1]<7]; free=[c for c in opts if c not in body] or opts
        p=min(free,key=lambda c:abs(c[0]-t[0])+abs(c[1]-t[1])); path.append(p)
        if p in left: left.discard(p); eaten[p]=len(path)-1
        if len(path)>4000: break
    while p[0]<n: p=(p[0]+1,p[1]); path.append(p)
    for _ in range(7): p=(p[0]+1,p[1]); path.append(p)
    return path,eaten

def graph(name,t):
    S,G=12.2,3.6; P=S+G; n=len(weeks); W=846; ox=(W-(n*P-G))/2; oy=30; H=oy+7*P+6
    path,eaten=route(); step=.075; dur=(len(path)-1)*step; tot=len(path)-1
    o=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H:.0f}" viewBox="0 0 {W} {H:.0f}" role="img" aria-label="Commit graph: {cal["totalContributions"]} contributions in the last year"><style>{CSS}.c{{animation-duration:{dur:.2f}s;animation-iteration-count:infinite;animation-timing-function:linear}}'
    cells=""; seen=None
    for x,w in enumerate(weeks):
        m=dt.date.fromisoformat(w[0]["date"])
        if m.month!=seen:
            if seen is not None and x<n-2: cells+=f'<text x="{ox+x*P:.1f}" y="16" font-size="12" fill="{t["mu"]}">{m.strftime("%b")}</text>'
            seen=m.month
        for d in w:
            y=(dt.date.fromisoformat(d["date"]).weekday()+1)%7; col=t["lv"][L[d["contributionLevel"]]]; k=eaten.get((x,y)); cl=""
            if k:
                a=100*k/tot; b=min(a+.15,99); cl=f' class="c" style="animation-name:e{k}"'
                o+=f'@keyframes e{k}{{0%,{a:.2f}%{{fill:{col}}}{b:.2f}%,99%{{fill:{t["lv"][0]}}}100%{{fill:{col}}}}}'
            cells+=f'<rect x="{ox+x*P:.1f}" y="{oy+y*P:.1f}" width="{S}" height="{S}" rx="3.4" fill="{col}"{cl}/>'
    o+="@media(prefers-reduced-motion:reduce){.c{animation:none}.s{display:none}}</style>"+cells
    sx,sy=path[0]; d="M0 0"; last=None
    for a,b in zip(path,path[1:]):
        v=(b[0]-a[0],b[1]-a[1])
        if v==last: run+=1
        else:
            if last: d+=f"l{last[0]*run*P:.1f} {last[1]*run*P:.1f}"
            last,run=v,1
    d+=f"l{last[0]*run*P:.1f} {last[1]*run*P:.1f}"
    o+=f'<g class="s" transform="translate({ox+sx*P+S/2-60:.1f} {oy+sy*P+S/2:.1f})">'
    d=d.replace("M0 0","M0 0l60 0",1) if False else d
    for i in range(6,-1,-1):
        r=S/2+1.2-i*.55
        o+=f'<rect x="{-r:.2f}" y="{-r:.2f}" width="{2*r:.2f}" height="{2*r:.2f}" rx="{r*.62:.2f}" fill="{t["snake"]}" transform="translate(-400 0)"><animateMotion dur="{dur:.2f}s" begin="{i*step:.3f}s" repeatCount="indefinite" path="{d.replace("M0 0","M460 0",1)}"/></rect>'
    (OUT/f"graph-{name}.svg").write_text(o+"</g></svg>")

for n,t in THEME.items(): stats(n,t); graph(n,t)
print(cal["totalContributions"],active,cur,best,len(route()[0]))
