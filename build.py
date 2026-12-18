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
# Remove only the old description in the shared footer. Articles use this
# layout too, and the savings calculator inherits the rebate page footer.
footer_description = (
    '<p>Australian supplier and installer of solar, battery storage, air conditioning '
    'and heat pump hot water for homes and businesses nationwide.</p>'
)
responsive_pages=0
for file in OUT.glob('*.html'):
    original=file.read_text()
    if 'href="assets/style.css"' not in original:
        continue
    if '</head>' not in original:
        raise ValueError('Missing HTML head: '+file.name)
    before, opening, footer = original.partition('<footer')
    original = before + opening + footer.replace(footer_description, '', 1)
    extras=mobile_style
    if 'id="navigation"' in original and '<a class="btn nav-quote"' in original:
        original=original.replace('<a class="btn nav-quote"',mobile_toggle+'<a class="btn nav-quote"',1)
        extras+=mobile_script
    file.write_text(original.replace('</head>',extras+'</head>',1))
    responsive_pages+=1
# Width-specific QA is published only in Netlify Deploy Previews, never production.
if os.environ.get('CONTEXT')=='deploy-preview':
    shutil.copyfile(ROOT/'mobile-layout-check.html',OUT/'mobile-layout-check.html')
# Netlify prettifies URL paths; the existing quote dialog and product-category
# highlight should work with clean URLs as well as the original .html links.
menu_file=OUT/'assets'/'menu.js'
menu_src=menu_file.read_text()
for old,new in (
    ("location.pathname.endsWith('/catalogue.html')", r"/\/catalogue(?:\.html)?\/?$/.test(location.pathname)"),
    ("destination.pathname.endsWith('/contact.html')", r"/\/contact(?:\.html)?\/?$/.test(destination.pathname)"),
):
    if menu_src.count(old)!=1: raise ValueError('Unexpected menu source: '+old)
    menu_src=menu_src.replace(old,new)
menu_file.write_text(menu_src)
# Preserve the existing desktop transitions and 2-second timing. Phones and
# tablets use distinct low-motion variants that never wipe the entire image or text.
showcase_file=OUT/'assets'/'showcase.js'
showcase_src=showcase_file.read_text()
for old,new in (
    ('if (canAnimate && index === 1) fracturePrevious();',
     "const compactLayout = matchMedia('(max-width: 960px)').matches;\n      if (canAnimate && index === 1 && !compactLayout) fracturePrevious();"),
    ('const frames = index === 0 ? [',
     "const frames = compactLayout ? (index === 0 ? [\n          {opacity:.87,transform:'scale(1.015)'},{opacity:1,transform:'none'}\n        ] : index === 1 ? [\n          {filter:'brightness(.78)'},{filter:'brightness(1)'}\n        ] : [\n          {opacity:.87,transform:'translateY(-4px)'},{opacity:1,transform:'none'}\n        ]) : index === 0 ? ["),
    ("{opacity:0,transform:'translateY(22px)'},", "{opacity:compactLayout?.88:0,transform:compactLayout?'translateY(4px)':'translateY(22px)'},"),
):
    if showcase_src.count(old)!=1: raise ValueError('Unexpected showcase source: '+old)
    showcase_src=showcase_src.replace(old,new)
showcase_file.write_text(showcase_src)
from calculator_seo import apply_calculator_seo
apply_calculator_seo(ROOT,OUT)
print('Responsive page count:',responsive_pages+1)
assert 'data-netlify="true"' in (OUT/'contact.html').read_text()
assert (OUT/'thank-you.html').exists() and (OUT/'_redirects').exists()
print('Validated site build; new articles:',len(cards))

# Keep the campaign separate from the archived homepage and rotating slides.
home = OUT / 'index.html'
markup = home.read_text()
anchor = '<section class="brand-strip"'
assert markup.count(anchor) == 1
shutil.copyfile(ROOT / 'goodwe-esa.webp', OUT / 'assets/goodwe-esa.webp')
for asset in ('fox-kit.webp', 'fox-offer.webp', 'goodwe-offer.webp'):
    shutil.copyfile(ROOT / asset, OUT / 'assets' / asset)
offer = (ROOT / 'goodwe-esa.html').read_text()
markup = markup.replace('</head>', '<link rel="stylesheet" href="assets/goodwe-esa.css"></head>')
shutil.copyfile(ROOT / 'goodwe-esa.css', OUT / 'assets/goodwe-esa.css')
home.write_text(markup.replace(anchor, offer + anchor))

# The same document can be reached with a clean path, .html, or a campaign
# query. Give each indexable page one preferred URL from the final sitemap.
# Keep form destinations, package parameters and existing page bodies intact.
canonical_tag = re.compile(r'<link\b[^>]*\brel=["\']canonical["\'][^>]*>', re.I)
for loc in ET.parse(sitemap).iterfind('.//{'+ns+'}loc'):
    url = loc.text or ''
    name = url.removeprefix(BASE) or 'index.html'
    if not url.startswith(BASE) or not re.fullmatch(r'[a-zA-Z0-9_-]+\.html', name):
        raise ValueError('Unexpected sitemap URL: '+url)
    page = OUT / name
    document = page.read_text()
    tag = '<link rel="canonical" href="'+esc(url)+'">'
    existing = canonical_tag.findall(document)
    if existing == [tag]:
        continue
    if existing or document.count('</head>') != 1:
        raise ValueError('Check canonical URL and head in '+name)
    page.write_text(document.replace('</head>', tag+'</head>', 1))

# Netlify applies these exact legacy paths before the fallback in netlify.toml.
shutil.copyfile(ROOT / '404.html', OUT / '404.html')
with (OUT / '_redirects').open('a') as redirects:
    redirects.write('\n'+(ROOT / 'legacy-redirects.txt').read_text())
