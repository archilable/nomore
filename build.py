#!/usr/bin/env python3
"""노모어 새 디자인. python3 build.py → dist/ (국문 /, 영문 /en/, 일문 /ja/), python3 build.py --preview → preview/ (세 언어를 한 장에)"""
import json,sys,shutil,re,hashlib
from html import escape as E
from pathlib import Path
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R/'data'))
import text as t
from plans import PLAN
O=json.loads((R/'data/site.json').read_text('utf8'));SZ=json.loads((R/'data/sizes.json').read_text())
WM=(R/'data/wordmark.path').read_text()
LK=O['links'];LANG=('ko','en','ja');PATH={'ko':'/','en':'/en/','ja':'/ja/'}
BK={'ko':'https://booking.stayfolio.com/ko/places/nomore/bookings/plugin','en':LK['stayfolio']['en'],'ja':LK['stayfolio']['ja']}
BKR={'ko':BK['ko']+'?type=room','en':BK['en'],'ja':BK['ja']}
NEW='target="_blank" rel="noopener"'
wm=lambda c='':f'<svg class="wm {c}" viewBox="0 0 368 44" aria-hidden="true"><path fill-rule="evenodd" d="{WM}"/></svg>'
class P:
    def __init__(s,l,img):s.l,s.i=l,img
    def __call__(s,v):return v if isinstance(v,str) else v[s.l]
    def pic(s,n,alt='',lazy=1,sizes=''):
        w,h=SZ[n];ss=''
        if n[0]=='f' and w==900:ss=''
        return f'<img src="{s.i}{n}.webp" width="{w}" height="{h}" alt="{E(s(alt),1)}"'+(' loading="lazy" decoding="async"' if lazy else ' fetchpriority="high"')+'>'
    def langs(s,c=''):
        n={'ko':'한국어','en':'English','ja':'日本語'};a={'ko':'KO','en':'EN','ja':'JA'}
        return f'<div class="lang {c}">'+''.join(f'<span aria-current="true" lang="{x}" aria-label="{n[x]}">{a[x]}</span>' if x==s.l else f'<a href="{PATH[x]}" data-lang="{x}" hreflang="{x}" lang="{x}" aria-label="{n[x]}">{a[x]}</a>' for x in LANG)+'</div>'
    def head(s):
        nav=''.join(f'<a href="#{i}">{s(x)}</a>' for i,x in t.NAV)
        mn=''.join(f'<a href="#{i}"><span>0{k}</span><b>{s(x)}</b>'+(f'<em lang="en">{t.NAVE[i]}</em>' if s.l!='en' else '')+'</a>' for k,(i,x) in enumerate(t.NAV,1))
        return f'''<a class="skip" href="#story">{s(t.SKIP)}</a>
<header class="top"><a class="home" href="#top" aria-label="nomore">{wm()}</a><nav class="pc">{nav}</nav><div class="r">{s.langs()}<a class="bk" href="{BK[s.l]}" {NEW}>{s(t.BOOK)}</a><button class="mb" type="button" aria-expanded="false" aria-controls="menu" aria-label="{s(t.MENU)}"><i></i><i></i></button></div></header>
<div class="menu" id="menu" hidden><nav>{mn}</nav><div class="mf"><a class="mbk" href="{BK[s.l]}" {NEW}>{s(t.BOOKL)}</a><p><a href="{LK['instagram']}" {NEW}>{LK['instagramHandle']}</a><a href="mailto:{LK['email']}">{LK['email']}</a><a href="{LK['phoneHref']}">{LK['phone']}</a></p></div></div>'''
    def hero(s):
        return f'''<section class="hero" id="top"><div class="frame"><div class="stage"><img class="d" src="{s.i}hero-day.webp" width="1600" height="1120" alt="{E(s(t.HERO_ALT),1)}" fetchpriority="high"><img class="n" src="{s.i}hero-night.webp" width="1600" height="1120" alt=""><a class="tag t2" href="#wander"><b>nomore wander</b>{s(t.F2)}</a><a class="tag t1" href="#nomore"><b>nomore</b>{s(t.F1)}</a></div></div>
<div class="say"><h1>{wm('big')}<span class="vh">nomore</span></h1><p class="key" lang="en">Nothing is More.</p><p>{s(t.HERO_P)}</p></div>
<div class="sw"><p>{s(t.LIT)}</p><div role="group"><button type="button" data-t="day" aria-pressed="false">{s(t.DAY)}</button><button type="button" data-t="night" aria-pressed="true">{s(t.NIGHT)}</button></div></div><a class="cue" href="#story" aria-label="{s(t.DOWN)}"></a></section>'''
    def story(s):
        rec=''.join(f'<figure>{s.pic(n,c)}<figcaption>{s(c)}</figcaption></figure>' for n,c in t.REC)
        return f'''<section class="story in" id="story"><div class="two"><h2>{s(t.ST_H)}</h2><div class="tx">{''.join(f'<p>{s(x)}</p>' for x in t.ST)}<p class="sm">{s(t.ST_D)}</p></div></div><div class="four rec">{rec}</div></section>'''
    def plan(s,k):
        p=PLAN[k];lb=lambda n,x,y:f'<text x="{x}" y="{y}">{s(t.SPOT[n])}</text>'
        sp=''.join(f'<a class="sp" href="#{f}" data-ph="{f}" role="button" aria-label="{E(s(t.CAP[f]),1)}"><circle class="hit" cx="{x}" cy="{y-7}" r="30"/><circle class="dot" cx="{x}" cy="{y-20}" r="5"/>{lb(n,x,y)}</a>' for n,x,y,f in p['spots'])
        return f'''<figure class="plan {k}"><svg viewBox="{p['box']}" role="group" aria-label="{s(t.PLAN)}"><g class="ln">{p['lines']}</g><path class="wl" d="{p['walls']}"/><g class="lb"><g class="pl">{''.join(lb(*q) for q in p['plain'])}</g>{sp}</g></svg><figcaption>{s(t.PLANHINT)}</figcaption></figure>'''
    def room(s,r):
        n=f"{r['rate']:,}";am=O['rooms'][0]['amenities'] if r['k']=='f1' else O['rooms'][1]['amenities'];am=s(am).replace('·',', ').replace('・','、').replace('Wi-Fi','Wi\u2011Fi')
        N=len(r['g'])+1;ph=lambda f,c='',m='':f'<a class="ph {c}" href="{s.i}{f}-l.webp" data-g="{r["k"]}" data-f="{f}">{s.pic(f,t.CAP[f])}{m}</a>'
        dl=''.join(f'<div><dt>{s(a)}</dt><dd>{s(b)}</dd></div>' for a,b in [(t.L['rate'],s(t.FROM).format(n)),(t.L['size'],f"{r['m']}㎡"),(t.L['guests'],t.V['guests']),(t.L['bed'],t.V['bed']),(t.L['has'],r['has']),(t.L['time'],t.V['time']),(t.L['am'],am)])
        return f'''<article class="room" id="{r['id']}" data-bar="{r['name']}|{E(s(t.FROM).format(n),1)}">{ph(r['lead'],'lead',f'<span class="more">{s(t.MORE).format(N)}</span>')}
<div class="rh"><h3>{r['name']}</h3><p>{s(r['floor'])}</p></div>
<div class="rb"><div><p class="ds">{s(r['d'])}</p>{s.plan(r['k'])}</div><div class="fx"><dl>{dl}</dl><a class="btn" href="{BKR[s.l]}" {NEW}>{s(t.BOOKR).format(r['name'])}</a><p class="sm">{s(t.RATE)}</p></div></div>
<div class="gal">{''.join(ph(f,'v' if SZ[f][1]>SZ[f][0] else 'h') for f in r['g'])}</div><div class="gp" aria-hidden="true"><i></i><p><b>{s(t.CAP[r['g'][0]])}</b><span>2 / {N}</span></p></div></article>'''
    def day(s):
        im=''.join(f'<div class="si{" on" if i==0 else ""}">{s.pic("h-"+h[:2],n)}</div>' for i,(h,w,n,x,g) in enumerate(t.HOURS))
        rl=''.join(f'<a href="#h{h[:2]}" aria-label="{h} {s(n)}"{" aria-current=true" if i==0 else ""}>{h}</a>' for i,(h,w,n,x,g) in enumerate(t.HOURS))
        wk={w['name']['ko']:w for w in O['walk']};sc=''
        for h,w,n,x,g in t.HOURS:
            li=''.join(f'<li><a href="{E(wk[k]["url"])}" {NEW}><b>{s(wk[k]["name"])}</b><span>{s(wk[k]["category"]).replace(" · ",", ").replace("・","、")}</span></a></li>' for k in g)
            sc+=f'<article class="sc" id="h{h[:2]}" data-bar="{h}|{E(s(n),1)}"><p class="tm">{f"<small>{s(t.NEXT)}</small>" if h=="08:00" else ""}<time datetime="{h}">{h}</time><span>{s(w)}</span></p><h3>{s(n)}</h3><p>{s(x)}</p>{f"<ul>{li}</ul>" if li else ""}</article>'
        return f'''<section class="day" id="day"><div class="in"><div class="dh"><h2>{s(t.DAY_H)}</h2><p>{s(t.DAY_P)}</p></div><div class="dg"><div class="st"><div class="sf">{im}</div><nav class="rl" aria-label="{s(t.TIMES)}">{rl}</nav></div><div class="scs">{sc}</div></div><p class="sm dn">{s(t.DAY_N)}</p></div></section>'''
    def voices(s):
        rv=[t.V_NEW]+O['reviews'][::-1]
        q=''.join(f'<blockquote><p>{E(s({k:r[k] for k in LANG})).replace(" — ",", ").replace(chr(10),"<br>")}</p><cite>{r["room"]}, {s(r["date"])}</cite></blockquote>' for r in rv)
        sc=''.join(f'<div><dt>{s(a)}</dt><dd>{b}</dd></div>' for a,b in t.SCORE[1])
        return f'''<section class="voices in" id="voices"><div class="two"><div><h2>{s(t.V_H)}</h2><p class="score">{t.SCORE[0]}<small> / 5</small></p><p class="sm">{s(t.V_S)}</p><dl>{sc}</dl></div><div class="qs">{q}<p class="sm">{s(t.V_N)}</p></div></div>
<div class="five"><p>{s(t.FIVE)}</p><span>{s(t.FIVE_S)}</span></div></section>'''
    def info(s):
        o=''
        for g in O['info']:
            it=s(g['items'])
            if g['id']=='contact':
                a=f'<li>{s(t.PHONE)} <a class="mo" href="{LK["phoneHref"]}">{LK["phone"]}</a><span class="pcx">{LK["phone"]}</span></li><li>{s(t.MAIL)} <a class="mo" href="mailto:{LK["email"]}">{LK["email"]}</a><span class="pcx">{LK["email"]}</span></li><li>{s(t.INSTA)} <a href="{LK["instagram"]}" {NEW}>{LK["instagramHandle"]}</a></li>'
            elif g['id']=='refund':
                a=f'<li>{it[0]}</li><li>{s(t.REF_H)}<ol class="ref">'+''.join(f'<li><span>{s(x)}</span><b>{s(v)}</b></li>' for x,v in zip(t.REF,t.REF_V))+f'</ol></li><li>{s(t.REF_N)}</li><li>{it[2]}</li>'
            else:a=''.join(f'<li>{x}</li>' for x in it)
            o+=f'<div class="ir"><h3>{s(g["title"])}</h3><ul>{a}</ul></div>'
        return f'<section class="info in" id="info"><div class="two"><h2>{s(t.I_H)}</h2><div class="tx"><p>{s(t.I_P)}</p></div></div>{o}</section>'
    def foot(s):
        rows=''.join(f'<a href="{BKR[s.l]}" {NEW}><b>{r["name"]}</b><span>{s(r["floor"])}, {r["m"]}㎡</span><em>{s(t.FROM).format(format(r["rate"],","))}</em><i>{s(t.BOOK)}</i></a>' for r in t.ROOMS)
        return f'''<figure class="hill">{s.pic('hill',t.HILL)}<figcaption>{s(t.HILL)}</figcaption></figure>
<section class="book" id="book"><div class="in"><div class="two"><h2>{s(t.B_H)}</h2><div class="tx"><p>{s(t.B_P)}</p></div></div><div class="br">{rows}</div></div></section>
<footer><div class="in"><div class="fl">{wm()}<p lang="en">Nothing is More.</p></div><div class="fc"><p>{s(t.LOC)}</p><p>{s(t.ST_D)}</p><p><a href="https://archilable.com" {NEW}>{s(t.CARE)}</a></p></div><div class="fk"><a href="{LK['instagram']}" {NEW}>{s(t.INSTA)}</a><a href="{LK['blog']}" {NEW}>{s(t.DT)}</a><a href="{LK['stayfolio']['ko']}" {NEW}>STAYFOLIO KR</a><a href="{LK['stayfolio']['en']}" {NEW}>STAYFOLIO EN</a><a href="{LK['stayfolio']['ja']}" {NEW}>STAYFOLIO JP</a></div><p class="cp">© 2026 nomore</p></div></footer>
<a class="bar" href="{BK[s.l]}" {NEW} aria-label="{s(t.BOOKL)}" data-bar="nomore|{s(t.LOC)}"><span class="bt"><b>nomore</b><em>{s(t.LOC)}</em></span><i>{s(t.BOOK)}</i></a>
<div class="lb0" id="lb" role="dialog" aria-modal="true" aria-label="{s(t.PLAN)}" hidden><button class="x" type="button" aria-label="{s(t.CLOSE)}"></button><button class="pv" type="button" tabindex="-1" aria-hidden="true"></button><button class="nx" type="button" tabindex="-1" aria-hidden="true"></button><img alt=""><p></p></div>'''
    def body(s):
        return s.head()+'<main>'+s.hero()+s.story()+'<section class="rooms in" id="rooms">'+''.join(s.room(r) for r in t.ROOMS)+'</section>'+s.day()+s.voices()+s.info()+'</main>'+s.foot()
def page(l,body,css,js,meta,extra=''):
    return f'''<!DOCTYPE html>
<html lang="{l}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{meta[0]}</title>{meta[1]}
<link rel="stylesheet" href="{css}"></head><body>{body}{extra}<script src="{js}"></script></body></html>'''
def assets(out):
    shutil.rmtree(out,ignore_errors=True);(out).mkdir()
    shutil.copytree(R/'src/images',out/'images');shutil.copytree(R/'src/fonts',out/'fonts')
    for f in('styles.css','app.js'):shutil.copy(R/'src'/f,out/f)
if '--preview' in sys.argv:
    out=R/'preview';assets(out);b={l:P(l,'images/').body() for l in LANG}
    m=('노모어 새 디자인 시안','<meta name="claude:search" content="Website design draft for nomore, a two-room stay in a red-brick house. The first screen turns from day to night, then rooms with floor plans, photos, reviews and guest info. Korean, English and Japanese.">')
    tp=''.join(f'<template id="t-{l}">{b[l]}</template>' for l in LANG)
    (out/'index.html').write_text(page('ko','<div id="app">'+b['ko']+'</div>','styles.css','app.js',m,tp),'utf8')
else:
    U='https://nomore.archilable.com';out=R/'dist';assets(out);shutil.copytree(R/'src/static',out,dirs_exist_ok=True);(out/'assets').mkdir()
    for f in('styles.css','app.js'):(out/f).rename(out/'assets'/f)
    V=lambda f:hashlib.sha1(f.read_bytes()).hexdigest()[:8]
    # 사진과 글꼴은 1년 동안 저장되므로, 내용이 바뀌면 주소 뒤의 값도 바뀌게 한다
    ver=lambda h:re.sub(r'(?<=")/(images|fonts|assets)/([\w.-]+)(?=")',lambda m:f'/{m[1]}/{m[2]}?v={V(out/m[1]/m[2])}',h)
    c=out/'assets/styles.css';c.write_text(re.sub(r'url\((fonts/[\w.-]+)\)',lambda m:f'url(/{m[1]}?v={V(out/m[1])})',c.read_text('utf8')),'utf8')
    icon='<link rel="icon" href="/favicon.ico" sizes="32x32"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest"><meta name="color-scheme" content="light">'
    alt=''.join(f'<link rel="alternate" hreflang="{x}" href="{U}{PATH[x if x in PATH else "ko"]}">' for x in LANG+('x-default',))
    LOC={'ko':'ko_KR','en':'en_US','ja':'ja_JP'};OG=f'{U}/images/og/nomore-night.jpg'
    for l in LANG:
        T,D,u=t.TITLE[l],E(t.DESC[l],1),U+PATH[l];ld=json.loads((R/f'data/seo/ld-{l}.json').read_text('utf8'));ld['description']=t.DESC[l]
        m=f'''
<meta name="description" content="{D}"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="naver-site-verification" content="7c4d9ff3ce313d9b1c90fcc582481a7c0b4fe7de">
<link rel="canonical" href="{u}">{alt}
{icon}
<link rel="preload" as="image" href="/images/hero-day.webp" fetchpriority="high"><link rel="preload" as="font" type="font/woff2" href="/fonts/{'ptj' if l=='ja' else 'pt'}-400.woff2" crossorigin>
<meta property="og:type" content="website"><meta property="og:site_name" content="nomore"><meta property="og:title" content="{T}"><meta property="og:description" content="{D}"><meta property="og:url" content="{u}"><meta property="og:locale" content="{LOC[l]}">{''.join(f'<meta property="og:locale:alternate" content="{LOC[x]}">' for x in LANG if x!=l)}
<meta property="og:image" content="{OG}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{E(t.HERO_ALT[l],1)}"><meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld,ensure_ascii=False)}</script>'''
        d=out/PATH[l].strip('/');d.mkdir(exist_ok=True);(d/'index.html').write_text(ver(page(l,P(l,'/images/').body(),'/assets/styles.css','/assets/app.js',(T,m))),'utf8')
    nf=f'''<header class="top solid"><a class="home" href="/" aria-label="nomore">{wm()}</a></header><main class="nf"><h1>페이지를 찾을 수 없습니다.</h1><p>주소가 바뀌었거나 없는 페이지입니다.<br><span lang="en">This page has moved or does not exist.</span><br><span lang="ja">ページが移動したか、存在しません。</span></p><nav><a href="/">한국어</a><a href="/en/" lang="en">English</a><a href="/ja/" lang="ja">日本語</a></nav></main>'''
    (out/'404.html').write_text(ver(f'<!DOCTYPE html>\n<html lang="ko" class="solid"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>404 nomore</title><meta name="robots" content="noindex,follow">{icon}<link rel="stylesheet" href="/assets/styles.css"></head><body>{nf}</body></html>'),'utf8')
print(out)
