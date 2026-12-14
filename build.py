"""Build the preserved public website and append validated editorial JSON pages."""
from pathlib import Path
import datetime as dt, html, json, os, re, shutil, zipfile
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'dist'
if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir()
with zipfile.ZipFile(ROOT/'site-baseline.zip') as z:
    for f in z.namelist():
        if Path(f).is_absolute() or '..' in Path(f).parts: raise ValueError('Unsafe archive path')
    z.extractall(OUT)
esc=lambda s: html.escape(str(s),quote=True)
BASE='https://saveplanet.com.au/'
template=(OUT/'blog-10-kwh-vs-20-kwh-vs-30-kwh-home-battery.html').read_text()
index=OUT/'blog.html'
sitemap=OUT/'sitemap.xml'
ns='http://www.sitemaps.org/schemas/sitemap/0.9'
ET.register_namespace('',ns)
tree=ET.parse(sitemap)
cards=[]
categories={'Batteries':'banner-battery.webp','Solar panels':'banner-solar.webp','Hot water':'banner-hot-water.webp','Air conditioning':'banner-air-conditioning.webp','Rebates':'rebates-home-consultation.webp','EV charging':'banner-battery.webp'}
for file in sorted((ROOT/'posts').glob('*.json'),reverse=True):
    d=json.loads(file.read_text())
    title,slug,description,category,date=(d[k] for k in ('title','slug','description','category','date'))
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',slug): raise ValueError('Invalid slug')
    if category not in categories: raise ValueError('Invalid category')
    date=dt.date.fromisoformat(date)
    # New editorial material may not mention the VEU scheme or accreditation status, even indirectly.
    if re.search(r'\b(?:VEU|VEECs?|Victorian Energy Upgrades|accredit(?:ed|ation|ing)?|accredited provider)\b',json.dumps(d),re.I): raise ValueError('Restricted accreditation wording: '+slug)
    if len(title)>110 or len(description)>240 or len(d['sections'])<3: raise ValueError('Article needs concise metadata and substantive sections')
    path='blog-'+slug+'.html'
    if (OUT/path).exists(): raise ValueError('Duplicate slug: '+slug)
    image='assets/'+categories[category]
    if not (OUT/image).exists(): image='assets/banner-battery.webp'
    display=date.strftime('%d %B %Y').lstrip('0')
    body=''.join('<h2>'+esc(x['heading'])+'</h2>'+''.join('<p>'+esc(t)+'</p>' for t in x['paragraphs']) for x in d['sections'])
    links=''
    for source in d.get('sources',[]):
        u=urlsplit(source['url'])
        if u.scheme!='https' or not u.netloc: raise ValueError('Invalid source')
        links+='<li><a href="'+esc(source['url'])+'">'+esc(source['label'])+'</a></li>'
    if links: links='<aside class="article-references"><h2>Further reading</h2><ul>'+links+'</ul></aside>'
    main='<main id="main"><section class="page-hero photo-page-banner editorial-hero"><img class="page-banner-image" src="'+image+'" alt=""><div class="wrap"><a class="breadcrumbs" href="blog.html">Back to blog</a><p class="editorial-category">'+esc(category)+' · '+display+'</p><h1>'+esc(title)+'</h1></div></section><section class="section"><article class="wrap blog-article"><p class="editorial-lead">'+esc(description)+'</p>'+body+'<div class="article-actions"><a class="btn" href="contact.html">Request a quote</a><a class="btn secondary" href="catalogue.html">Browse products</a></div>'+links+'<div class="article-related"><a href="blog.html">Browse more Save Planet guides</a></div></article></section></main>'
    page=re.sub(r'<main\b.*?</main>',lambda _:main,template,count=1,flags=re.S)
    page=re.sub(r'<title>.*?</title>',lambda _:'<title>'+esc(title)+' | Save Planet</title>',page,count=1,flags=re.S)
    page=re.sub(r'<meta name="description" content="[^"]*">',lambda _:'<meta name="description" content="'+esc(description)+'">',page,count=1)
    schema={'@context':'https://schema.org','@type':'BlogPosting','headline':title,'description':description,'datePublished':str(date),'author':{'@type':'Organization','name':'Save Planet Pty Ltd'},'publisher':{'@type':'Organization','name':'Save Planet Pty Ltd'},'image':BASE+image,'mainEntityOfPage':BASE+path}
    page=re.sub(r'<script type="application/ld\+json">.*?</script>',lambda _:'<script type="application/ld+json">'+json.dumps(schema).replace('<','\\u003c')+'</script><link rel="canonical" href="'+BASE+path+'">',page,count=1,flags=re.S)
    (OUT/path).write_text(page)
    search=' '.join([title,description]+d.get('keywords',[])).lower()
    cards.append('<article class="blog-card editorial-card" data-category="'+esc(category)+'" data-search="'+esc(search)+'"><a href="'+path+'"><img src="'+image+'" alt="" loading="lazy"></a><div><p class="blog-category">'+esc(category)+'</p><h2><a href="'+path+'">'+esc(title)+'</a></h2><p>'+esc(description)+'</p><a class="editorial-read" href="'+path+'">Read article</a></div></article>')
    node=ET.SubElement(tree.getroot(),'{'+ns+'}url')
    ET.SubElement(node,'{'+ns+'}loc').text=BASE+path
    ET.SubElement(node,'{'+ns+'}lastmod').text=str(date)
if cards:
    s=index.read_text()
    s=s.replace('<div class="blog-grid editorial-grid">','<div class="blog-grid editorial-grid">'+''.join(cards),1)
    s=s.replace('<option>Rebates</option>','<option>Rebates</option><option>EV charging</option>',1)
    index.write_text(s)
    tree.write(sitemap,encoding='utf-8',xml_declaration=True)
# Responsive enhancement stays separate from the preserved website archive. It
# applies to all current pages and each newly generated daily blog article.
for filename in ('mobile-responsive.css', 'mobile-navigation.js'):
    shutil.copyfile(ROOT/filename, OUT/'assets'/filename)
mobile_style='<link rel="stylesheet" href="assets/mobile-responsive.css">'
mobile_script='<script src="assets/mobile-navigation.js" defer></script>'
mobile_toggle=('<button type="button" class="sp-mobile-nav-toggle" aria-controls="navigation" '
               'aria-expanded="false"><span class="sp-menu-icon" aria-hidden="true">'
               '<i></i><i></i><i></i></span><span class="sp-menu-label">Menu</span></button>')
responsive_pages=0
for file in OUT.glob('*.html'):
    original=file.read_text()
    if 'href="assets/style.css"' not in original:
        continue
    if '</head>' not in original:
        raise ValueError('Missing HTML head: '+file.name)
    extras=mobile_style
    if 'id="navigation"' in original and '<a class="btn nav-quote"' in original:
        original=original.replace('<a class="btn nav-quote"',mobile_toggle+'<a class="btn nav-quote"',1)
        extras+=mobile_script
    file.write_text(original.replace('</head>',extras+'</head>',1))
    responsive_pages+=1
# Width-specific QA is published only in Netlify Deploy Previews, never production.
if os.environ.get('CONTEXT')=='deploy-preview':
    shutil.copyfile(ROOT/'mobile-layout-check.html',OUT/'mobile-layout-check.html')
print('Responsive page count:',responsive_pages)
assert 'data-netlify="true"' in (OUT/'contact.html').read_text()
assert (OUT/'thank-you.html').exists() and (OUT/'_redirects').exists()
print('Validated site build; new articles:',len(cards))
