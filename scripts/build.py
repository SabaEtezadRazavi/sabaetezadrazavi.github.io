"""Build a dependency-free static website and its offline, three-design preview."""
import html
import base64
import mimetypes
import math
import argparse
import json
import re
import shutil
from pathlib import Path
from urllib.parse import urlsplit, quote
from datetime import datetime
from publication_tags import classify, UNCLASSIFIED

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '_site'
SET = json.loads((ROOT/'settings.json').read_text())
PROJECTS = json.loads((ROOT/'content/research.json').read_text())
DETAIL_PROJECTS = json.loads((ROOT/'content/research-projects.json').read_text())
PAPERS = json.loads((ROOT/'data/papers.json').read_text())
TAG_OVERRIDES = json.loads((ROOT/'content/publication-tag-overrides.json').read_text())
TAG_NAMES = {p['slug']:p['title'] for p in PROJECTS}
TAG_NAMES[UNCLASSIFIED] = 'Unclassified'
TALKS = json.loads((ROOT/'content/talks.json').read_text())
WRITINGS = json.loads((ROOT/'content/writings.json').read_text())
EXPERIENCE = json.loads((ROOT/'content/experience.json').read_text())
THEMES = {'observatory':'Observatory','editorial':'Field Notes','gallery':'Gallery'}
PAGES = {'home':('Home','/'), 'publications':('Publications','/publications/'),
         'research':('Research','/research/'), 'blog':('Blog','/blog/'), 'cv':('CV','/cv/')}
for p in PROJECTS:
    PAGES[p['slug']] = (p['title'],f"/research/{p['slug']}/")
for p in DETAIL_PROJECTS:
    PAGES[p['slug']] = (p['title'],f"/research/{p['category']}/{p['slug']}/")
STYLE = (ROOT/'assets/style.css').read_text()

def esc(s): return html.escape(str(s or ''),quote=True)
def safe(url):
    url = str(url or '')
    parsed = urlsplit(url)
    if parsed.scheme in ('http','https','mailto') or (not parsed.scheme and not parsed.netloc and not url.startswith('//')):
        return esc(url)
    return '#'

def asset(path):
    return '/' + path.lstrip('/')

def inline(s):
    # Small Markdown subset: links, images, bold, italic, inline code.
    tokens = []
    def stash(m):
        label, path = m.group(2),m.group(3)
        if m.group(1):
            val = f'<img src="{safe(path)}" alt="{esc(label)}" loading="lazy">'
        else:
            val = f'<a href="{safe(path)}">{esc(label)}</a>'
        tokens.append(val)
        return f'\x00{len(tokens)-1}\x00'
    s = re.sub(r'(!?)\[([^\]]*)\]\(([^)]+)\)',stash,s)
    s = esc(s)
    s = re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',s)
    s = re.sub(r'(?<!\*)\*([^*]+)\*',r'<em>\1</em>',s)
    return re.sub(r'\x00(\d+)\x00',lambda m:tokens[int(m.group(1))],s)

def markdown(src):
    src = re.sub(r'<!--.*?-->','',src,flags=re.S).strip()
    result=[]
    for b in re.split(r'\n\s*\n',src):
        if not b.strip(): continue
        lines=b.strip().splitlines()
        if all(l.startswith('- ') for l in lines):
            result.append('<ul>'+''.join('<li>'+inline(l[2:])+'</li>' for l in lines)+'</ul>')
        elif lines[0].startswith('#'):
            m=re.match(r'^(#{1,6})\s+(.+)$',lines[0])
            if m:
                lvl=max(2,len(m.group(1)))
                result.append(f'<h{lvl}>{inline(m.group(2))}</h{lvl}>')
                if len(lines)>1: result.append('<p>'+inline(' '.join(lines[1:]))+'</p>')
            else: result.append('<p>'+inline(' '.join(lines))+'</p>')
        else:
            result.append('<p>'+inline(' '.join(lines))+'</p>')
    return ''.join(result)
def read_md(path): return markdown((ROOT/'content'/path).read_text())

def href(key,preview): return '#'+key if preview else PAGES[key][1]
def link(key,label,preview,cls=''): return f'<a class="{cls}" href="{href(key,preview)}">{esc(label)}</a>'
def external(url,label): return f'<a href="{safe(url)}">{esc(label)}</a>'
def links(arr):
    return '<div class="links">'+''.join(external(url,label) for label,url in arr if url)+'</div>' if arr else ''

def art_nodes(points, edges):
    # Original decorative network glyph. Coordinates live in a normalized square.
    lines=[]
    for a,b in edges:
        x,y=points[a]; xx,yy=points[b]
        length=math.hypot(xx-x,yy-y)
        angle=math.degrees(math.atan2(yy-y,xx-x))
        lines.append(f'<i class="art-line" style="--x:{x}%;--y:{y}%;--length:{length:.3f}%;--angle:{angle:.3f}deg"></i>')
    dots=[f'<i class="art-node" style="--x:{x}%;--y:{y}%;--node-size:{7 if i in (2,5,8) else 4}px"></i>' for i,(x,y) in enumerate(points)]
    return ''.join(lines+dots)

def art_logo(kind):
    if kind=='structure':
        points=[(7,57),(21,26),(28,52),(38,15),(45,38),(54,65),(70,38),(81,17),(85,58),(93,80),(29,85),(47,91),(66,83),(75,69),(9,88)]
        edges=[(0,1),(0,2),(0,14),(1,2),(1,3),(2,3),(2,4),(2,5),(2,10),(3,4),(4,5),(4,6),(4,7),(5,6),(5,10),(5,11),(5,12),(5,13),(6,7),(6,8),(6,13),(7,8),(8,9),(8,13),(9,13),(10,11),(10,14),(11,12),(12,13),(12,9)]
        glyph=art_nodes(points,edges)
    elif kind=='entangle':
        glyph='<i class="entangle-ring ring-a"></i><i class="entangle-ring ring-b"></i><i class="entangle-ring ring-interference"></i><i class="qubit q-a"></i><i class="qubit q-b"></i><i class="correlation"></i>'
    else:
        glyph=''.join(f'<i class="wavefront" style="--wave:{i}"></i>' for i in range(5))+'<i class="wave-axis"></i><i class="field-point"></i>'
    return f'<span class="art-logo {esc(kind)}" aria-hidden="true">{glyph}</span>'

def project_art(p,preview=False):
    src=project_source(p,preview) if p.get('image') else ''
    if src:
        art=f'<img src="{esc(src)}" alt="{esc(p["title"])}" loading="lazy">'
    else:
        art=art_logo(p.get('art','cosmo'))
    return f'<div class="project-art">{art}</div>'

def project_cards(preview):
    return '<div class="home-grid">'+''.join(f'<a class="project-card" href="{href(p["slug"],preview)}">{project_art(p,preview)}<div class="project-copy"><div><h3>{esc(p["title"])}</h3><p class="project-subtitle">{esc(p["subtitle"])}</p></div><span class="arrow" aria-hidden="true">↗</span></div></a>' for p in PROJECTS)+'</div>'

def paper_row(p, show_tags=False):
    title=esc(p['title']); pid=int(p['id'])
    url=f'https://inspirehep.net/literature/{pid}'
    authors=', '.join(f'<strong>{esc(a)}</strong>' if a.replace('-',' ').lower()=='saba etezad razavi' else esc(a) for a in p['authors'])
    row_links=[('arXiv',f'https://arxiv.org/abs/{quote(p["arxiv"],safe="/.")}') if p.get('arxiv') else None,
               ('Journal',f'https://doi.org/{quote(p["doi"],safe="/.")}') if p.get('doi') else None,('INSPIRE',url)]
    date=p.get('date') or ''
    display_date=date[:4] or 'Undated'
    tags=classify(p,TAG_OVERRIDES) if show_tags else []
    tag_attr=f' data-paper-tags="{esc(" ".join(tags))}"' if tags else ''
    tag_html='<div class="paper-tags">'+''.join(f'<span class="research-tag" data-area="{esc(t)}">{esc(TAG_NAMES[t])}</span>' for t in tags)+'</div>' if tags else ''
    return f'''<li class="paper" data-paper{tag_attr}><div class="paper-meta"><span class="paper-date">{esc(display_date)}</span><span class="status">{esc(p.get('status','Record'))}</span>{esc(p.get('category',''))}</div><div><h3><a href="{url}">{title}</a></h3><p>{authors}</p><p>{esc(p.get('journal') or ('arXiv:'+p['arxiv'] if p.get('arxiv') else ''))}</p>{tag_html}{links([x for x in row_links if x])}</div></li>'''

def entries_rows(entries):
    return '<ul class="entries">'+''.join(f'''<li class="entry"><time>{esc(e.get('date'))}</time><div><h3>{esc(e['title'])}</h3>{'<p>'+esc(e['venue'])+'</p>' if e.get('venue') else ''}{'<p>'+esc(e['note'])+'</p>' if e.get('note') else ''}{links(e.get('links',[]))}</div></li>''' for e in entries)+'</ul>'

def intro(title,desc='',back=''):
    return f'<header class="page-intro">{back}<h1>{esc(title)}</h1>{f"<p>{esc(desc)}</p>" if desc else ""}</header>'

def home(preview):
    portrait=project_source({'image':SET['portrait']},preview) if SET.get('portrait') else ''
    if portrait:
        hero_art=f'<div class="hero-art hero-photo"><img src="{esc(portrait)}" alt="Saba Etezad-Razavi outside an observatory on a winter day"></div>'
    else:
        hero_art='<div class="hero-art" aria-hidden="true"><div class="orbit o1"></div><div class="orbit o2"></div><div class="orbit o3"></div><div class="orbit o4"></div><div class="orbit o5"></div><div class="core"></div></div>'
    return f'''<div class="hero"><div><p class="eyebrow">{esc(SET["affiliation"])}</p><h1><span>Saba</span><span>Etezad-Razavi</span></h1><div class="lede">{read_md('home.md')}</div><div class="hero-links">{external('mailto:'+SET['email'],'Email')}{external(SET['inspire_profile'],'INSPIRE')}{external(SET['orcid'],'ORCID')}</div></div>{hero_art}</div>
    <div class="section-rule"><h2>Research</h2>{link('research','Explore research ↗',preview)}</div>{project_cards(preview)}
    <div class="section-rule"><h2>Latest publications</h2>{link('publications','All publications ↗',preview)}</div><ul class="paper-list">{''.join(paper_row(p) for p in PAPERS['papers'][:2])}</ul>
    '''

def publications(preview):
    tags_used={tag for p in PAPERS['papers'] for tag in classify(p,TAG_OVERRIDES)}
    choices=[('all','All publications')]+[(p['slug'],p['title']) for p in PROJECTS]
    if UNCLASSIFIED in tags_used: choices.append((UNCLASSIFIED,TAG_NAMES[UNCLASSIFIED]))
    buttons=''.join(f'<button type="button" class="publication-filter" data-tag-filter="{esc(k)}" aria-pressed="{str(k=="all").lower()}">{esc(v)}</button>' for k,v in choices)
    return intro('Publications','Papers and preprints from my INSPIRE-HEP publication record.')+f'''<section class="publication-index" data-publication-index><div class="pub-tools"><p class="source-line">INSPIRE data as of: {esc(PAPERS['updated'])} · {external(SET['inspire_profile'],'INSPIRE profile ↗')}</p><input type="search" aria-label="Search publications" placeholder="Search publications" data-paper-search></div><div class="publication-filters" role="group" aria-label="Filter by research area">{buttons}</div><ul class="paper-list">{''.join(paper_row(p,True) for p in PAPERS['papers'])}</ul><p class="empty" data-paper-empty hidden aria-live="polite">No matching papers.</p></section>'''

def research(preview):
    return intro('Research')+f'<div class="inset research-writing">{read_md("research-intro.md")}</div>'+project_cards(preview)

def blog(preview):
    channels = [
        ('Book reviews','Goodreads','goodreads'),
        ('Personal writings and reflections on the chaotic world','Substack','substack')
    ]
    cards=[]
    for label,platform,field in channels:
        url=SET.get(field,'')
        destination=external(url,platform+' ↗') if url else f'<span class="channel-unlinked">{esc(platform)}</span>'
        cards.append(f'<article class="writing-channel"><h2>{esc(label)}</h2>{destination}</article>')
    sections=[]
    for source,label in [('Non-physics articles','Non-physics articles'),('Articles in Persian','Articles in Farsi')]:
        sections.append(f'<h2 class="entry-section">{label}</h2>'+entries_rows([x for x in WRITINGS if x['section']==source]))
    return intro('Blog')+f'<div class="blog-lede">{read_md("blog.md")}</div><div class="writing-channels">{"".join(cards)}</div>'+''.join(sections)

def cv(preview):
    download = links([('Download CV (PDF)',SET['cv_pdf'])]) if SET.get('cv_pdf') else ''
    return (intro('Curriculum Vitae')+download+
            '<h2 class="entry-section">Education</h2><div class="background cv-education">'+read_md('background.md')+'</div>'+
            '<h2 class="entry-section">Research experience</h2>'+entries_rows(EXPERIENCE)+
            '<h2 class="entry-section">Publications</h2><p class="source-line">'+link('publications','Complete publication list ↗',preview)+'</p>'+
            '<h2 class="entry-section">Theses</h2>'+entries_rows([x for x in WRITINGS if x['section']=='Theses'])+
            '<h2 class="entry-section">Talks and conferences</h2>'+entries_rows(TALKS))

def project_source(p, preview):
    """Embed bundled images in the standalone preview, keep site paths on GitHub."""
    image=p.get('image','')
    if not image: return ''
    local=ROOT/image
    legacy=ROOT/p['legacy_image'] if p.get('legacy_image') else None
    original=local if local.is_file() else legacy if legacy and legacy.is_file() else None
    if original:
        if preview:
            mime=mimetypes.guess_type(str(original))[0] or 'image/png'
            return 'data:'+mime+';base64,'+base64.b64encode(original.read_bytes()).decode('ascii')
        return asset(image)
    return p.get('original_image_url','')

def project_figure(p,preview,thumbnail=False):
    src=project_source(p,preview)
    if not src:return ''
    alt=esc(p.get('image_alt') or p['title'])
    cls='detail-thumbnail' if thumbnail else 'detail-figure'
    # The existing IGM image remains linked and can be copied from the original
    # repository. Show a textual fallback if the source cannot be loaded.
    fallback='Original figure unavailable' if thumbnail else 'Original figure unavailable. The image can be restored when its source file is available.'
    return f'<div class="{cls}"><img src="{esc(src)}" alt="{alt}" loading="lazy" onerror="this.hidden=true;this.nextElementSibling.hidden=false"><p class="image-fallback" hidden>{esc(fallback)}</p></div>'

def detail_project_cards(category,preview):
    entries=[p for p in DETAIL_PROJECTS if p['category']==category]
    parent=next(p for p in PROJECTS if p['slug']==category)
    return '<div class="detail-project-grid">'+''.join(f'<a class="detail-project-card" href="{href(p["slug"],preview)}">{project_figure(p,preview,True) or project_art(parent,preview)}<div class="detail-project-copy"><h3>{esc(p["title"])}</h3><span class="arrow" aria-hidden="true">↗</span></div></a>' for p in entries)+'</div>'

def topic(p,preview):
    related=[paper for paper in PAPERS['papers'] if p['slug'] in classify(paper,TAG_OVERRIDES)]
    related_html=('<ul class="paper-list">'+''.join(paper_row(paper) for paper in related)+'</ul>') if related else '<p class="empty">No publications in this area yet.</p>'
    body=read_md(f'research/{p["slug"]}.md')
    art=project_art(p,preview) if p.get('image') else ''
    return (intro(p['title'],p['subtitle'],back=link('research','← All research',preview,'breadcrumb'))+
            '<section aria-label="Related publications"><h2 class="entry-section">Related publications</h2>'+related_html+'</section>'+
            '<section aria-label="Projects"><h2 class="entry-section">Projects</h2>'+detail_project_cards(p['slug'],preview)+'</section>'+
            (f'<article class="inset research-writing">{art}{body}</article>' if art or body else ''))

def detail_project(p,preview):
    parent=next(x for x in PROJECTS if x['slug']==p['category'])
    body=read_md(f'projects/{p["slug"]}.md')
    figure=project_figure(p,preview)
    resources=links(p.get('links',[]))
    return (intro(p['title'],back=link(parent['slug'],'← '+parent['title'],preview,'breadcrumb'))+
            f'<article class="inset research-writing">{body}{figure}{resources}</article>')

def content(key,preview):
    mapping={'home':home,'publications':publications,'research':research,'blog':blog,'cv':cv}
    if key in mapping:return mapping[key](preview)
    for p in PROJECTS:
        if p['slug']==key:return topic(p,preview)
    return detail_project(next(p for p in DETAIL_PROJECTS if p['slug']==key),preview)

def header(key,preview):
    nav=''.join(f'<a href="{href(k,preview)}" data-nav="{k}"'+(' aria-current="page"' if key==k or (k=='research' and key not in list(PAGES)[:5]) else '')+f'>{PAGES[k][0]}</a>' for k in list(PAGES)[:5])
    return f'<header class="site-header"><div class="header-inner page-width"><a href="{href("home",preview)}" class="brand"><span class="brand-mark" aria-hidden="true">SE</span>{esc(SET["name"])}</a><nav aria-label="Main navigation" class="site-nav">{nav}</nav></div></header>'

def footer():
    return f'<footer class="site-footer"><div class="page-width footer-inner"><span>{esc(SET["name"])}</span><div class="footer-links">{external("mailto:"+SET["email"],"Email")}{external(SET["github"],"GitHub")}{external(SET["linkedin"],"LinkedIn")}{external(SET["inspire_profile"],"INSPIRE")}{external(SET["orcid"],"ORCID")}</div></div></footer>'

FILTER_JS = """document.querySelectorAll('[data-publication-index]').forEach(wrap=>{
 const input=wrap.querySelector('[data-paper-search]');
 const buttons=[...wrap.querySelectorAll('[data-tag-filter]')];
 const papers=[...wrap.querySelectorAll('[data-paper]')];
 let selected='all';
 function filterPapers(){
  const term=input.value.toLowerCase().trim();
  let n=0;
  papers.forEach(p=>{
   const tags=(p.dataset.paperTags||'').split(' ');
   const match=(selected==='all'||tags.includes(selected))&&p.textContent.toLowerCase().includes(term);
   p.hidden=!match;
   if(match)n++;
  });
  wrap.querySelector('[data-paper-empty]').hidden=n!==0;
 }
 input.addEventListener('input',filterPapers);
 buttons.forEach(button=>button.addEventListener('click',()=>{
  selected=button.dataset.tagFilter;
  buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
  filterPapers();
 }));
});"""
PREVIEW_JS = """
const allSections=[...document.querySelectorAll('.preview-section')];
const projectKeys=Array.from(document.querySelectorAll('[data-topic]')).map(x=>x.id);
function changePage(){
 let key=location.hash.slice(1)||'home';
 if(!allSections.some(x=>x.id===key))key='home';
 allSections.forEach(s=>s.hidden=s.id!==key);
 document.querySelectorAll('[data-nav]').forEach(a=>{
 const current=a.dataset.nav===key||a.dataset.nav==='research'&&projectKeys.includes(key);
 if(current)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');
 });
 document.title=document.getElementById(key).dataset.title+' · Website preview';
 window.scrollTo(0,0);
}
window.addEventListener('hashchange',changePage);changePage();
document.querySelectorAll('[data-preview-theme]').forEach(b=>b.addEventListener('click',()=>{
 document.body.dataset.theme=b.dataset.previewTheme;
 document.querySelectorAll('[data-preview-theme]').forEach(btn=>btn.setAttribute('aria-pressed',String(btn===b)));
}));
"""
# Hide with explicit CSS because .paper is display:grid.
STYLE += '\n[hidden]{display:none!important}\n'
def document(key,preview=False):
    theme=SET['theme']
    toolbar=''
    if preview:
        toolbar='<div class="preview-toolbar"><strong>Design preview</strong><div class="preview-buttons">'+''.join(f'<button type="button" data-preview-theme="{k}" aria-pressed="{str(theme==k).lower()}">{v}</button>' for k,v in THEMES.items())+'</div><span>Choose a look · all pages are clickable</span></div>'
        contents=''.join(f'<section class="preview-section" id="{k}" data-title="{esc(title)}"'+(' data-topic' if k not in list(PAGES)[:5] else '')+(' hidden' if k!='home' else '')+'>'+content(k,True)+'</section>' for k,(title,path) in PAGES.items())
    else: contents=content(key,False)
    title=SET['name'] if key=='home' else PAGES[key][0]+' · '+SET['name']
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="Saba Etezad-Razavi — theoretical physics, cosmology and quantum gravity."><title>{esc(title)}</title>'''+('<style>'+STYLE+'</style>' if preview else '<link rel="stylesheet" href="/assets/style.css"><style>[hidden]{display:none!important}</style>')+f'''</head><body data-theme="{esc(theme)}">{toolbar}{header(key,preview)}<main class="page-width">{contents}</main>{footer()}<script>{FILTER_JS}{PREVIEW_JS if preview else ""}</script></body></html>'''

def build(make_preview=True):
    if SET['theme'] not in THEMES: raise ValueError('Unknown theme')
    if OUT.exists():shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT/'assets',OUT/'assets')
    # Preserve the original IGM image from the old repository when available.
    for project in DETAIL_PROJECTS:
        if project.get('legacy_image') and project.get('image') and not (ROOT/project['image']).is_file():
            original=ROOT/project['legacy_image']
            if original.is_file():
                dest=OUT/project['image']; dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(original,dest)
    for k,(title,path) in PAGES.items():
        d=OUT/path.strip('/')
        d.mkdir(parents=True,exist_ok=True)
        (d/'index.html').write_text(document(k),encoding='utf-8')
    for old,new in {
        'Publications':'/publications/','Research':'/research/','OutsideWork':'/','Blog':'/blog/',
        'projects':'/research/','outside-physics':'/','talks-and-writings':'/cv/',
        'projects/quantum-cosmology':'/research/quantum-fields-gravity-cosmology/',
        'projects/large-scale-structure':'/research/observational-cosmology/',
        'projects/gravity-mediated-entanglement':'/research/quantum-information-gravity/',
        'research/quantum-foundations-gravity':'/research/quantum-information-gravity/'
    }.items():
        d=OUT/old;d.mkdir(parents=True,exist_ok=True)
        (d/'index.html').write_text(f'<!doctype html><html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={new}"><link rel="canonical" href="{new}"><title>Page moved</title><a href="{new}">Continue to the new page</a></html>')
    (OUT/'.nojekyll').write_text('')
    if make_preview:
        (ROOT/'preview.html').write_text(document('home',True),encoding='utf-8')
    print('Built',len(PAGES),'pages, legacy redirects'+(', and preview.html' if make_preview else ''))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site-only',action='store_true',help='Skip generating the self-contained local preview')
    build(make_preview=not parser.parse_args().site_only)
