"""Builds the site from _src. Run: python3 _src/build.py [output folder]
With an output folder it makes a preview copy with relative links."""
import hashlib,json,re,sys,shutil,html
from pathlib import Path
from bs4 import BeautifulSoup as B
SRC=Path(__file__).parent;ROOT=SRC.parent;PREVIEW=len(sys.argv)>1;OUT=Path(sys.argv[1]) if PREVIEW else ROOT
SITE='https://alignedstudies.org';E=html.escape
STATUS={'finished':'Study','progress':'Study in progress','idea':'Idea'}
MONTHS='January February March April May June July August September October November December'.split()
groups=json.loads((SRC/'order.json').read_text())
def load(slug):
    t=(SRC/'pages'/f'{slug}.html').read_text();head,rest=t.split('-->\n',1);svg,body=rest.split('<!-- body -->\n',1)
    d=dict(l.split(': ',1) for l in head.splitlines()[1:] if l.strip());d.update(slug=slug,svg=svg.strip(),body=body.strip());m,y=d['date'].split();d['when']=(int(y),MONTHS.index(m));return d
P={s:load(s) for _,l in groups for s in l}
def composite():
    """Ranks the models that took all three tests: brain myths 25%, classroom scenarios 25%, teacher exams 50%."""
    r=lambda f:{x['model']:x for x in json.loads((ROOT/f'studies/benchmarking-ai-for-teaching/data/{f}_scores.json').read_text())['results']}
    n,s,p=r('neuromyths'),r('scenarios'),r('pedagogy');out=[]
    for m in set(n)&set(s)&set(p):
        a,b,c=100*n[m]['correct']/n[m]['total_items'],100*s[m]['raw_score']/s[m]['max_score'],p[m]['pedagogy_total_pct'];out.append((round(.25*a+.25*b+.5*c,1),m,a,b,c,n[m]['provider']))
    return sorted(out,key=lambda x:(-x[0],x[1]))
CS=composite()
MK={'Anthropic':'a','OpenAI':'s','Google':'b'}
RANKING='<p class="key">'+''.join(f'<span><i style="background:var(--c{n})"></i>{k}</span>' for n,k in((2,'OpenAI'),(1,'Anthropic'),(3,'Google')))+'</p><ol class="rk">'+''.join(f'<li title="Statements about the brain {a:.0f}%, classroom scenarios {b:.0f}%, teacher exams {c:.0f}%"><span>{1+sum(x[0]>t for x in CS)}</span><div><p class="{MK[k]}" style="width:{t}%"><b>{m.replace("(Thinking)","(thinking)")}</b><strong>{t}</strong></p></div></li>' for t,m,a,b,c,k in CS)+'</ol>'
BARS='<svg viewBox="0 0 290 140" aria-hidden="true" preserveAspectRatio="xMinYMid meet">'+''.join(f'<rect x="{10+j*11.8:.1f}" y="{135-t*1.25:.1f}" width="7" height="{t*1.25:.1f}" fill="#1f3fd6"/>' for j,(t,*_) in enumerate(CS))+'</svg>'
b=P['science-of-learning-benchmark'];b['svg']=BARS;b['body']=b['body'].replace('<!-- ranking -->',RANKING)
# Figures for the study of Claude use, drawn from its data files
AD=ROOT/'studies/ai-education-usage/data';aj=lambda f:json.loads((AD/f'{f}.json').read_text())['results']
pc=lambda v:f'{v:.1f}%'
def bar(v,cls,top,label='',full=None):return f'<p class="hb"><i class="{cls}" style="width:{78*v/top:.1f}%"></i><span>{label}<b>{pc(v)}</b></span></p>'
def key(*ks):return '<p class="key">'+''.join(f'<span><i class="{c}"></i>{t}</span>' for c,t in ks)+'</p>'
def stack(vals):return '<div class="sk">'+''.join(f'<span class="{c}{" s" if v<11 else ""}" style="width:{v}%" title="{t}: {pc(v)}">{pc(v) if v>=7 else ""}</span>' for c,t,v in vals)+'</div>'
PAT=(('Directive','k1','The person hands over a whole task, with little back and forth.','Write ten quiz questions on photosynthesis.'),
('Task iteration','k2','The person and Claude work on something over several turns, and the person keeps refining what Claude writes.','Make question 3 harder and add an answer key.'),
('Learning','k3','The person wants to understand something, more than to get a task done.','Explain why plants look green.'),
('Validation','k4','The person asks Claude to check their own work.','Is my answer to question 3 right?'),
('Feedback loop','k5','The person mainly tells Claude what happened when they tried its answer.','I put your formula in my gradebook and it shows an error.'))
GROUPS=(('K-12 Teachers','School teaching'),('Postsecondary','University and college teaching'),('Other Teachers','Other teaching, such as tutoring'),('Edu Support','Education support'),('Library','Libraries, museums and archives'))
def figures():
    u={r['use_case']:r for r in aj('use_case_split')};c={r['pattern'].lower():r for r in aj('collaboration_patterns')};g={r['subsector']:r for r in aj('subsector_patterns')};s={r['subsector']:r['success_rate'] for r in aj('success_rates')};a={r['pattern'].lower():r for r in aj('consumer_vs_api')}
    PU=(('Coursework','k1'),('Work','k2'),('Personal','k3'));F={}
    F['purpose']='<figure class="fg"><figcaption class="ct">What people used Claude for</figcaption>'+key(*((k,t) for t,k in PU))+''.join(f'<p class="sl">{l}</p>'+stack([(k,t,round(u[t][f],1)) for t,k in PU]) for l,f in(('Education conversations','education'),('All conversations in the sample','all_tasks')))+'</figure>'
    F['patterns']='<figure class="fg"><figcaption class="ct">How people worked with Claude</figcaption>'+key(('k1','Education conversations'),('k0','All conversations in the sample'))+'<div class="pt">'+''.join(f'<div><div><h4>{t}</h4><p>{d}</p><p class="eg">“{e}”</p></div><div>{bar(c[t.lower()]["education"],"k1",35)}{bar(c[t.lower()]["all_tasks"],"k0",35)}</div></div>' for t,k,d,e in PAT)+'</div></figure>'
    F['groups']='<figure class="fg"><figcaption class="ct">Patterns for each group of education tasks</figcaption>'+key(*((k,t) for t,k,_,_ in PAT))+''.join(f'<p class="sl">{l}</p>'+stack([(k,t,g[n][t.lower().replace(" ","_")]) for t,k,_,_ in PAT]) for n,l in GROUPS)+'<details><summary>All the percentages in a table</summary><div class="tw"><table><thead><tr><th>Group of tasks</th>'+''.join(f'<th>{t}</th>' for t,*_ in PAT)+'</tr></thead><tbody>'+''.join(f'<tr><td>{l}</td>'+''.join(f'<td>{pc(g[n][t.lower().replace(" ","_")])}</td>' for t,*_ in PAT)+'</tr>' for n,l in GROUPS)+'</tbody></table></div></details></figure>'
    row=lambda l,v,cls,top,x='':f'<div class="rw"><span>{l}{x}</span>{bar(v,cls,top)}</div>'
    F['success']='<figure class="fg"><figcaption class="ct">Share of conversations in which Claude judged the task completed</figcaption>'+row('All conversations in the sample',66.9,'k0',100)+row('Education conversations',76.0,'k1',100)+''.join(row(l,s[n],'k4',100) for n,l in sorted(GROUPS,key=lambda x:-s[x[0]]))+'</figure>'
    F['countries']='<figure class="fg cn"><figcaption class="ct">Share of each country’s conversations matched to education tasks</figcaption>'+''.join(row(r['country'],r['edu_pct'],'k1',38,f'<small>{r["conversations"]:,} conversations</small>') for r in aj('geographic'))+'</figure>'
    F['api']='<figure class="fg"><figcaption class="ct">Patterns in the Claude app and through the API, for education only</figcaption>'+key(('k1','Claude app'),('k2','Other software, through the API'))+''.join(f'<div class="rw"><span>{t}</span><div>{bar(a[t.lower()]["claude_ai"],"k1",68)}{bar(a[t.lower()]["api"],"k2",68)}</div></div>' for t,*_ in PAT)+'</figure>'
    T=aj('top_tasks');F['tasks']='<div class="tw"><table><thead><tr><th>Task</th><th>Share of education conversations</th><th>For coursework</th><th>Judged completed</th></tr></thead><tbody>'+''.join(f'<tr><td>{r["task"]}<br><small>{r["group"]}</small></td><td>{pc(r["share_of_education_pct"])}</td><td>{pc(r["coursework_pct"])}</td><td>{pc(r["success_rate"])}</td></tr>' for r in T)+'</tbody></table></div>'
    return F
FIG=figures();figs=lambda t:re.sub(r'<!-- fig:(\w+) -->',lambda m:FIG[m.group(1)],t)
P['how-people-use-claude-for-education']['body']=figs(P['how-people-use-claude-for-education']['body'])
REPORTS={'benchmarking-ai-for-teaching':('science-of-learning-benchmark','February 2026'),'ai-education-usage':('how-people-use-claude-for-education','March 2026'),'assessing-complex-competencies':('ai-essay-scoring','March 2026'),'worked-example-fading':('worked-examples-written-by-ai','March 2026')}
css=(SRC/'site.css').read_text();rcss=(SRC/'report.css').read_text()
V='' if PREVIEW else '?v='+hashlib.md5((css+rcss).encode()).hexdigest()[:8]  # a new version makes browsers load new styles with a new page
made=[]
def write(path,text):
    """path is a folder path such as 'list/' or a file path such as '404.html'."""
    f=OUT/(path+'index.html' if path=='' or path.endswith('/') else path)
    if PREVIEW:
        up='../'*path.count('/') or './'
        def rel(m):
            u=m.group(2)
            if u.startswith('//'):return m.group(0)
            b,h=(u.split('#')+[''])[:2];b=b[1:]
            if b=='' or b.endswith('/'):b+='index.html'
            return f'{m.group(1)}="{up}{b}{"#"+h if h else ""}"'
        text=re.sub(r'\b(href|src)="(/[^"]*)"',rel,text)
        if path=='':  # lets a link such as <preview>#about open that page; a move inside the preview never triggers it
            text=text.replace('</body>','<script>{const go=()=>{const h=location.hash.slice(1);if(/^[a-z0-9]+(-[a-z0-9]+)*$/.test(h)&&!document.getElementById(h))location.replace(h==="ai-assessment-report"?"ai-assessment-of-student-work/report/index.html":h+"/index.html")};if(!document.referrer.startsWith(location.origin+"/"))go();addEventListener("hashchange",go)}</script></body>')
    f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text);made.append(path)
def top(cur):
    c=lambda k:' aria-current="page"' if k==cur else ''
    name='<strong>AlignED Studies</strong><span class="by"> by Timothy Gallagher</span>' if cur not in('covers','list') else 'Timothy Gallagher'
    return f'<div class="w top"><a href="/">{name}</a><nav aria-label="Main"><a href="/"{c("covers")}>Home</a><a href="/list/"{c("list")}>List</a><a href="/tools/"{c("tools")}>Tools</a><a href="/about/"{c("about")}>About</a></nav></div>'
def shell(path,title,desc,cur,main,img='home',extra='',body='',scripts=''):
    full='AlignED Studies' if title is None else f'{title} | AlignED Studies';url=f'{SITE}/{path}'
    meta=f'<link rel="canonical" href="{url}"><meta property="og:type" content="website"><meta property="og:site_name" content="AlignED Studies"><meta property="og:title" content="{E(title or "AlignED Studies")}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/assets/share/{img}.png"><meta name="twitter:card" content="summary_large_image">'
    font='<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@75..125,400..900&display=swap" rel="stylesheet">' if PREVIEW else '<link rel="preload" href="/assets/archivo.woff2" as="font" type="font/woff2" crossorigin>'
    write(path,f'<!DOCTYPE html>\n<html lang="en-GB">\n<head>\n<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>{E(full)}</title>\n{'<meta name="claude:search" content="Private preview of a research website about AI, education and alignment. Illustrated covers open a short page for each study or idea, and some have a full report with a PDF.">' if PREVIEW else ''}<meta name="description" content="{E(desc)}">\n{"" if PREVIEW else meta}\n<link rel="icon" href="/assets/icon.svg" type="image/svg+xml">{font}<link rel="stylesheet" href="/assets/site.css{V}">{extra}\n</head>\n<body{body}>\n{top(cur)}\n<main>\n{main}\n</main>\n<footer class="w fine">Timothy Gallagher, AlignED Studies</footer>\n{scripts}</body>\n</html>\n')
H=lambda t:t.replace('self-efficacy','<span style="white-space:nowrap">self-efficacy</span>')
meta=lambda i:f'{STATUS[i["status"]]}, {i["date"]}'
var=lambda i:f'style="--b:{i["background"]};--f:{i["text"]}"'
def card(i,art=True,big=False):
    return f'<a class="cv {"big " if big else ""}{i["status"]}" {var(i)} href="/{i["slug"]}/">{i["svg"] if art else ""}<span><b>{H(i["title"])}</b>{"<em>"+i["line"]+"</em>" if art else ""}<small>{meta(i)}</small></span></a>'
HOME='<h1>AlignED Studies</h1><p class="lead">Research and ideas on AI and education, including AI alignment and educational alignment.</p>'
DESC='Research and ideas on AI and education, including AI alignment and educational alignment, by Timothy Gallagher.'
shell('',None,DESC,'covers','<div class="w home">'+HOME+''.join(f'<section><h2 class="gh">{t}</h2><div class="wall g{g}">'+''.join(card(P[s],True,g==0 and n<2) for n,s in enumerate(l))+'</div></section>' for g,(t,l) in enumerate(groups))+'</div>')
rows=sorted(P.values(),key=lambda i:i['when'],reverse=True)
shell('list/','All studies and ideas',DESC,'list','<div class="w home">'+HOME+'<ul class="ls">'+''.join(f'<li class="{i["status"]}"><a href="/{i["slug"]}/"><i style="--b:{i["background"]}"></i><span><b>{i["title"]}</b><em>{i["line"]}</em></span><small>{STATUS[i["status"]]}</small><small>{i["date"]}</small></a></li>' for i in rows)+'</ul></div>')
for _,l in groups:
    for n,s in enumerate(l):
        i=P[s];nx=[P[l[(n+j)%len(l)]] for j in(1,2)]
        shell(s+'/',i['title'],i['line'],'',f'<article {var(i)}><div class="hd {i["status"]}"><div class="w"><div><p class="tag">{meta(i)}</p><h1>{H(i["title"])}</h1><p class="sub">{i["line"]}</p></div>{i["svg"]}</div></div><div class="w"><div class="body">{i["body"]}</div><div class="nx">{"".join(card(x,False) for x in nx)}</div></div></article>',s)
for s,t,d in(('tools','Tools','Tools built for research and teaching.'),('about','About','Independent research on AI and education, including AI alignment and educational alignment, by Timothy Gallagher.')):
    shell(s+'/',t,d,s,(SRC/f'{s}.html').read_text())
def report(path,slug,title_line,date,parts,pdf,scripts='',data=False,note=''):
    """parts: list of (id, heading, BeautifulSoup contents). Writes one long page with a contents list."""
    i=P[slug];toc='';out=''
    for pid,head,inner in parts:
        subs=[(h.get('id') or h.parent.get('id'),h.get_text(' ',strip=True)) for h in inner.find_all('h3')]
        subs=[(a,b) for a,b in subs if a]
        toc+=f'<li><a href="#{pid}"><b>{head}</b></a>'+(''.join(f'<span><a href="#{a}">{E(b)}</a></span>' for a,b in subs))+'</li>'
        out+=f'<section id="{pid}"><h2>{head}</h2>{inner.decode_contents() if hasattr(inner,"decode_contents") else inner}</section>'
    acts=f'<p class="acts"><a href="/{path}{pdf}">PDF version</a><a href="/{slug}/">Short version</a></p>'
    main=f'<article {var(i)}><div class="hd"><div class="w"><div><p class="tag">Full report, {date}</p><h1>{H(i["title"])}</h1><p class="sub">{title_line}</p>{acts}</div>{i["svg"]}</div></div><div class="w"><div class="rep"><ul class="toc" style="list-style:none;padding-left:0">{toc}</ul>{note}{out}</div></div></article>'
    shell(path,f'{i["title"]}: full report',i['line'],'',main,slug,f'<link rel="stylesheet" href="/assets/report.css{V}">',' data-page="results"' if data else '',scripts)
def moved(base,tab,orig):
    write(f'{base}{tab}.html',f'<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>{orig}</title><link rel="canonical" href="{SITE}/{base}"><meta http-equiv="refresh" content="1;url=./{"index.html" if PREVIEW else ""}#{tab}"><script>location.replace("./{"index.html" if PREVIEW else ""}#{tab}"+(location.hash?"-"+location.hash.slice(1):""))</script></head><body><a href="./{"index.html" if PREVIEW else ""}#{tab}">This page has moved</a></body></html>\n')
TABS=['index','introduction','methods','results','discussion','appendices']
NAMES={'index':'Abstract','introduction':'Introduction','methods':'Methods','results':'Results','discussion':'Discussion','appendices':'Appendices'};IDS=dict(NAMES,index='abstract')
IDS={k:('abstract' if k=='index' else k) for k in TABS}
LIB='https://cdn.jsdelivr.net/npm/'
for rep,(slug,date) in REPORTS.items():
    parts=[];lib=[];orig='';base=f'studies/{rep}/'
    one=SRC/'reports'/rep/'body.html'
    if one.exists():   # written as one page, with its figures drawn here
        s=B(figs(one.read_text()),'html.parser');parts=[(x['id'],x['data-title'],x) for x in s.find_all('section',recursive=False)];orig=json.loads((one.parent/'meta.json').read_text())['first_title']
        if not PREVIEW:
            for tab in TABS[1:]:moved(base,tab,orig)
    for tab in TABS if not one.exists() else []:
        s=B((SRC/'reports'/rep/f'{tab}.html').read_text(),'html.parser')
        for x in s.find_all('script'):
            if x.get('src','').startswith('http') and 'mermaid' not in x['src']:lib.append(x['src'])
        for x in s.find_all(['script','header','footer','noscript','nav']):x.decompose()
        b=s.body
        for x in b.find_all(True,recursive=False):
            if x.name=='div' and 'font-family:Inter' in x.get('style',''):x.decompose()   # old top strip
        for x in b.select('.skip-link,.jump-links,.reading-guide,.nav-cards'):x.decompose()
        if tab=='index':
            orig=b.h1.get_text(' ',strip=True);b.select_one('.cover-title').decompose()
            for h in b.select('.abstract h2'):h.decompose()
            for x in b.find_all('div',style=re.compile('border:1px solid #E8E4DF')):x['class']=['facts'];del x['style']
        else:
            h=b.select_one('.page-header');(h or b.h1).decompose()
        for x in b.find_all(style=True):
            st='; '.join(p.strip() for p in x['style'].split(';') if p.strip() and re.match(r'\s*(left|width|height|background: #(?!FEF3C7)|grid-template)',p))
            if 'FEF3C7' in x['style']:st='background: #fff0c2'
            st=st.replace('#3B6B9A','#1f3fd6').replace('#B67D5C','#f0432b')
            if st:x['style']=st
            else:del x['style']
        canv={c['id'] for c in b.find_all('canvas',id=True)}
        for x in b.find_all(id=True):
            if x['id'] not in canv:x['id']=f'{tab}-{x["id"]}'
        for a in b.find_all('a',href=True):
            u=a['href'];m=re.fullmatch(r'(?:(\w+)\.html)?(?:#(.+))?',u)
            if m and(m.group(1) or m.group(2)):
                t=m.group(1) or tab;a['href']=f'#{t}-{m.group(2)}' if m.group(2) else '#'+IDS[t]
            a.attrs.pop('target',None)
        for lvl in(5,4,3,2):
            for h in b.find_all(f'h{lvl}'):h.name=f'h{lvl+1}'
        for h in b.find_all('h3'):
            t=h.find(string=True)
            if t and re.match(r'\s*(\d(\.\d)?|[A-G])\.?\s+',t) and not t.strip().startswith('A '):t.replace_with(re.sub(r'^\s*(\d(\.\d)?|[A-G])\.?\s+','',t))
            if not h.get('id') and not(h.parent.get('id')):h['id']=f'{tab}-'+re.sub(r'\W+','-',h.get_text().lower()).strip('-')
        for t in b.find_all('table'):t.wrap(s.new_tag('div',attrs={'class':'tw'}))
        for x in list(b.find_all(['main','section'])):
            c=[k for k in x.get('class',[]) if k!='content-section']
            if c or x.get('id'):x.name='div';x['class']=c
            else:x.unwrap()
        for x in list(b.select('.container,.container-wide,.prose')):x.unwrap()
        parts.append((IDS[tab],NAMES[tab],b))
        if tab!='index' and not PREVIEW:
            moved(base,tab,orig)
    charts=any(p[2].find('canvas') for p in parts);mer=any(p[2].select_one('.mermaid') for p in parts)
    lib=list(dict.fromkeys(lib));sc=''.join(f'<script src="{x}"></script>' for x in lib)+('<script>Chart.defaults.layout.padding={left:30,right:14};Chart.defaults.animation=false</script><script src="js/charts.js"></script>' if charts else '')
    if mer:sc+=f'<script src="{LIB}mermaid@11/dist/mermaid.min.js"></script><script>mermaid.initialize({{startOnLoad:true,theme:"neutral"}})</script>'
    report(base,slug,f'First published as “{E(orig)}”.',date,parts,rep+'.pdf',sc+'\n',charts)
    if PREVIEW:
        for sub in('js','data'):
            if (ROOT/base/sub).exists():shutil.copytree(ROOT/base/sub,OUT/base/sub,dirs_exist_ok=True)
        if (ROOT/base/(rep+'.pdf')).exists():shutil.copy(ROOT/base/(rep+'.pdf'),OUT/base)
def redirect(path,to,label):
    t=to if not PREVIEW else '../'*path.count('/')+to.lstrip('/')+'index.html'
    write(path,f'<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>{label}</title><link rel="canonical" href="{SITE}{to}"><meta http-equiv="refresh" content="0;url={t}"></head><body><a href="{t}">This page has moved</a></body></html>\n')
if not PREVIEW:redirect('studies/','/list/','All studies and ideas');redirect('thesis/','/about/','About');redirect('ai-on-brain-myths-and-teacher-exams/','/science-of-learning-benchmark/',P['science-of-learning-benchmark']['title'])
a=SRC/'reports'/'ai-assessment'
if (a/'body.html').exists():
    s=B((a/'body.html').read_text(),'html.parser');parts=[(x['id'],x['data-title'],x) for x in s.find_all('section',recursive=False)]
    report('ai-assessment-of-student-work/report/','ai-assessment-of-student-work',json.loads((a/'meta.json').read_text())['line'],'January 2027',parts,'ai-assessment-of-student-work.pdf','<script src="responses.js"></script>\n')
    for x in('responses.json','responses.csv','responses.js'):shutil.copy(a/x,OUT/'ai-assessment-of-student-work/report/')
    p=ROOT/'ai-assessment-of-student-work/report/ai-assessment-of-student-work.pdf'
    if PREVIEW and p.exists():shutil.copy(p,OUT/'ai-assessment-of-student-work/report/')
if not PREVIEW:
    shell('404.html','Page not found','This page does not exist.','','<div class="w"><div class="body"><h1 style="font-size:60px">Page not found</h1><p style="margin-top:20px">The <a href="/list/">list of studies and ideas</a> has everything on the site.</p></div></div>')
    (OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{SITE}/{p}</loc></url>' for p in made if (p=='' or p.endswith('/')) and p not in('studies/','thesis/','ai-on-brain-myths-and-teacher-exams/'))+'</urlset>\n')
A=OUT/'assets';A.mkdir(exist_ok=True)
(A/'site.css').write_text(re.sub(r'^@font-face.*\n','',css) if PREVIEW else css);(A/'report.css').write_text(rcss)
(A/'icon.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><path fill="#f0432b" d="M0 0h32v32H0z"/><path fill="#151515" d="M6 6h8v8H6zM18 6h8v8h-8zM6 18h8v8H6z"/><path fill="#fff" d="M18 18h8v8h-8z"/></svg>\n')
print(len(made),'pages written to',OUT)
