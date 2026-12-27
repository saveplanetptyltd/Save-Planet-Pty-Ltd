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
# Logo source: https://www.tesla.com/themes/custom/tesla_frontend/assets/favicons/favicon-196x196.png
for filename in ('mobile-responsive.css', 'mobile-navigation.js', 'tesla-logo.png', 'seller-slider.js'):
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
# Keep the two marks together without extending the NETCC link.
footer_netcc = '<a class="footer-netcc"'

footer_powerwall = (
    '<div class="footer-powerwall">'
    '<img src="assets/tesla-logo.png" width="46" height="46" alt="">'
    '<span class="powerwall-status">Approved Retailer</span>'
    '<strong>Tesla Powerwall</strong>'
    '<span>Battery installation</span>'
    '</div>'
)
footer_social = '<div class="footer-social">'
def seller_slider(html):
    before, marker, content = html.partition('<section class="netcc-highlight">')
    original, end, after = content.partition('</section>')
    if not marker or not end or 'footer-netcc' in original or 'netcc-approved-seller' not in original:
        raise ValueError('Check homepage seller banner')
    return before + (
        '<section class="netcc-highlight" aria-label="Seller information" aria-roledescription="carousel">'
        '<div class="seller-track"><div class="seller-slide">' + original + '</div>'
        '<div class="seller-slide" inert><div class="wrap">'
        '<img src="assets/tesla-logo.png" alt=""><div>'
        '<h2>Tesla Powerwall Approved Retailer</h2>'
        '<p>Save Planet supplies and installs Tesla Powerwall home batteries.</p>'
        '<a href="blog-tesla-powerwall-3-what-to-ask-when-comparing-home-batteries.html">Explore Tesla Powerwall 3</a>'
        '</div></div></div></div>'
        '<div class="seller-controls" hidden>'
        '<button type="button" aria-label="Pause slides">Ⅱ</button>'
        '<button type="button" data-slide="0" aria-label="Show NETCC"></button>'
        '<button type="button" data-slide="1" aria-label="Show Tesla Powerwall"></button>'
        '</div></section><script src="assets/seller-slider.js" defer></script>'
    ) + after

responsive_pages=0
for file in OUT.glob('*.html'):
    original=file.read_text()
    if 'href="assets/style.css"' not in original:
        continue
    if '</head>' not in original:
        raise ValueError('Missing HTML head: '+file.name)
    before, opening, footer = original.partition('<footer')
    if opening and 'class="footer-brand"' in footer:
        if footer.count(footer_social) != 1 or footer.count(footer_netcc) != 1:
            raise ValueError('Check footer layout: '+file.name)
        footer = footer.replace(footer_netcc, '<div class="footer-badges">' + footer_netcc, 1)
        footer = footer.replace(footer_social, footer_powerwall + '</div>' + footer_social, 1)
    original = before + opening + footer.replace(footer_description, '', 1)
    if file.name=="index.html":
        original=seller_slider(original)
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

# Browser favicon: the existing Save Planet leaf-and-plug emblem, cropped
# from assets/brand-image-01.webp and reduced to 48 x 48 with transparency.
# Embedded PNG keeps this addition atomic and requires no new build dependency.
import base64
import struct
favicon_png = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAYAAABXAvmHAAAQt0lEQVR42u1ZaZCdZZV+zvt+2723lySksygJSjRIGoiQDioC'
    'SUMQmQAO6u1xmTAqasapYVEZR0bGm1uggiIYECWpSJEIit0g4oBDQkLSkshi2iGG7gBJCGTrdKe32/feb3uXMz86HZIAZXCp'
    'mqnKqfp+3KXe7zznnOdsL3BMjskx+X8t9Jce0Nqaly0tbWb08w9bZ9Rkpk6cZkw8iYWtsWylZlNiMoPDIfZcP2/Tnjc8iEEg'
    '8OjHQqEgisWi/dsBYFABoCLBAsCd7TPnSxldYsHNJL3jrbEZcokMMxKlmRxKY+WWk4Q2W4//pwbuHwdC3rhGOTs6Lu0IAQAb'
    'Z7mXb/Wn+rryGZGaB5Zc0bkp35qXbS1tFngN3F8MgBlEB6x159MzPyRcUwDsWX6GofTIY9nCWEAzwwAwTLAgQAqAgDRUGNhn'
    '2Hj+TpecHgKpmOK6rJedHlfo1Wh4aOY7XvlM+qe88JYBFAoQxSJsvjUvz5uy7RZ3nLlGOylKvSlsmikb5j3a2H1JHJUtqMqO'
    'NCDyyHINEwXWwjWGcxLB2z1LE9gxsA7AzGCdQDgGw5F7XnN6xoaX8XKmJDMXfOf+9Q8VZoCLRfCRnqA/x/Ktv3t/ptuvPu4F'
    '9oP7u8OnqpF9UAp+ZWwwftBh4Tsun6A81aCga1Ri6xON2mpk642yda7v5oyxGSmdtxGoLtUJS2YGsw5qPD8eVt+/9WPbrr3r'
    'qfd9NOvazJZuMd4RquGG+X+4/kA4mUN1ct6q8jdtnFe/NxlcmUTl8t5d8ZwxY8diyhh/jnDiq+KoNA1avp2yhCCQ8NjC5Bie'
    'BlDRSBMJthaQDGNiWMMgJjDBZsa4fjxo7q/0nXcdsA1A8o+h4omQ1S+4bq7zPx9878M3fKzt9wWGGOXdW/EAFQoFasx3ZXcP'
    '7v5mGFVe8v3k5aDGuzYx+iIvAySRgtECsBLGGqOMhtEGFoTUCGjFsNYlIgkAJKGgSVt2pAxcH6qS/rjas/3qpQuh7ll/ZjNn'
    '9KpyHKtI27PLsbsyibFrdvKe2Z2dbVwsvgZAHm3GmbuunUr19e90rdo/Zpw61/FxJ1x+dxhqVqE2KrYohwqRMmQtCUuOSA0L'
    'pSBS4wjLEBAghgUTW5AQXq0n2AYDKnKvXPz3W27seAR22ZqmkygbP6xh6pS0TmrMA0rnJsc5OffhrfueW3Fd75Z8a152tXUx'
    'AIijIi4KVCzCum6qMvXp9zN19kqrLMLhFMaklmHhuhLZbBbZIGBrLVeGE1Yx2GiyDGtIkGaCFa6goFZIKa2lqnuvM1B75u0f'
    'ee4nYNCt7bMmm9rKr6wfvy1JrQ4CSZJsrpJ6XVWbcuDJrwBAW77NHjUHCgWIIhXtkvZPT3Zyz29wXTuxtE/usOSQ6ybj2XFr'
    'EuWjEpYRqhgCDIYLcgRABHaIPIfhCQvWEnGc7TNR+ks3EUtvumxzBwB8ccksd966nf5grvQQZcV7ogppkiwsLGDIcYzoFrEh'
    '8uyZH767afZjtPH3RweAQUABrY1dsl92PppC7ykP8McdNDyH6DQVZ1ZNfmGXeX9GOPOl65zKjtNAJGsFZIZIWEJatVqVEtgd'
    'UnlbHJFZVc+Zp4qXbOoFgAJDdC+FXLqwQ536zMnLc7X6fdVBaCmFYyxb0kDOlwNOpuJBKVjf86r7KhcB+BMADpT11ra8aGkp'
    'mqXrG/9DS3Rd2dR5OTBKoHYAeOXAcz8YdPU9c+o51XW5bG2NTti4jqp8e8cTPVsa5518csvqzaPH3/LUrBWupfVX08alAOwP'
    'np35WTerP1keghaCHMPEqU0JsctqSPf2hGqKl8sCxiCJbNPR1gECwMvWNJ8gnOhTn5vz9HdGgRUKEMVF4MIiUFcjCMjjyPx8'
    '0BbLPnBKJaeu2jgpd9WP9rer03PnT0u9gWe0GD77xvO3d/7oj6eOVVHSScJOsppYSinSVBtZo2WlmtnQtdX5lqZ0Rs24Mbfs'
    '2h+ib6/a7/Umpz5z+46eN/XAko1w95bBxWboSn+OB6vn3gY8DRD4eysuyP3b5Y9XUQSKB6ti2whgBgqLQI2NeQI6ZWdD3pb3'
    'Pbrcs+a+5ub2uFCA0Kfqs0wqL7/xsu2dAIAyL/Bq7eTqsDVSOlIrtsJhCRuU+vvoIWuiz0sv89skTUDksLHx2IicdwDoeV0W'
    'YgYVWvPe/urpT3j+GSsA4JqWR3biM8UUAL7229lfECf1b77l0dOmj3aMRwQeF4uwDZ291NLSlV6764EbajPpGSnUbwBgLiB2'
    'r6rcd8NlG/+rwCPvVmQv1ZoZDJBhuB4Jx/N6wmHctn8o+aSAPN6yMJU4gTbWWpATEca/jgOjlfYrv47qgsScTQYvjv7W3TFL'
    'Ah22zwzMGhP471Ru8E4ALzU2dtEbVGxJ1K7jtukX+Vn+ejygnn3M37KVWyGpBRroQGEtnCJB/2D1eRMT3dckEk0MIoZUSWK3'
    'hMZ2DUa0QNa70/RQ5mcpO2MTImjAWpA0kv03JXEp7rPGRLEXiGj0u8nlGgaAik3iUiys1axHAqftCOULgqhohu6ZNU3o5B5I'
    'wLj4TUsLzKGGWnQgESQynpIarjMGYCYhYXWi1AT2vdPKsUY59qw1YnNV26nadWFYga05jLrO64hbAqq1glNrDpK8+6UKASCt'
    'iLR22ESGj0wAzCCgyM8XZniuV13hBnKCKjEH1rRE975nlpt1c8Om5sW2Rcdf09g4QnjF/ccZx1CcOpYtCeLEk76YNFyV3DeQ'
    'WCJHCo1nFOm8MS5YkSANCFemo+89GMOLDmQdTx3HFtlMmrr1B1pXfnF6DQNgVUHGGlciGdF5RsNrINpaIIjAUxrpjuxYOssq'
    'BZAh6WNGUM+XQDrnGRO25Re1qWrDHBcAjHFqiACjCdYaWHJQqnjc3Rsak5OywmrlIOKdRNyI1ECbVCahtW7FLb0OwGiHF2bG'
    'RyZyrrZKLAIzgZkm7J/AzExUyf58YI+9jkqZFwuFgig2QwMAt+ZlSxtM7wPz/871cx9VlWCXFbk9TEIry8owMJzKBQ2f2LSW'
    'CPzZ5vYYACoxB7F2oK1lwwKDFcbuHm1TN3BSlSsprl+IRH5QesInC11NDLRVoesnu19XBy684/2fz9TqfyWTaiYME0EIUvVC'
    'EBMA1zMQxBGYYgvOwRU1QtP6n3Zt+ZfWxjx1drbx56bPr3dqSab9Uo8TO0/2/WS1Xy+y1TLdXtOy+WoAWLHytAnaqT/lc+c/'
    '+cSXH5mxEEFyV1qBHgytLIdMlKlBopydtuoujq1d5wh9k1PjXZCEQu3sLrtpSa3/4N6tc9vaRnh1kAPGqPGJtTMZI+HN1kIQ'
    'IEnD8QAIAyEsHBKAITjSwKTuq/nGPI0O9UU8Ojh6XnTf6af5DZls2E/rXjjxjGuZN9M96+b42o3XsEIrgCd0mJsqHINUReRl'
    'fKp1At3Tl65NlbNWSjXX9eVOIvkBnTAniSKdVOGr7IZR5Q8LodXXdNy0fdvgL1/tLttXXx1Ue7srdl9vaHt7Q1sdtDauCBuX'
    'hY2r0MxsTWJemibFZW0tbeYnaz408+fPnjMFADYumTUS3256kR62ZcKYf2pqWqqIwMPVuJHJveOK5idvAABL4XQNDSJPCQ7+'
    'WBqUD2rlR/5Y8W0D/TvBdI4IRA1BmIH+IZlUDQtpV77pRFabqd8na1hwkjAJK6TDcIVExs0gcAlCGJBQ8FwlYDjFyY0AupB6'
    'amY1qdy0bP1JJzWd3VHufvDECZrtPFuhBXULVu88UAPM1Rc/0wGgAwDyrXmvbJ47RSYWMBkMDfNxYWo/EjT4QTQUbyJBGyyZ'
    '1Yhgw1BRNYrhI7N5+7hPtANFGp2ND58HWL3MxkAbzUYzrAWMAVKtoY2FZgtrmAkCSJyh4iltqlCA+NI5a1f0l8yKV/qy8wGg'
    'nide6Gp/Sd2CPzzEa+c4lIctFCBaW/Oy8OtZWQDkx1tPBuS7VCi5ahBUtHm7crSXhsoEMvNlsuIb0pMerEDf/kGABJHE91Es'
    'WuRf0/swD0iJ/7aRuQkCgoGReRWMVBm4HsGRBAKxoAwbMlsAcFfjDLe1tdG0XNz29a+uvCAHAKY0rrtzsnl4yZJZ7qJ17QbN'
    '4JG+qQ0AQgDICnWVkcKpGM8MJ1omWqSZMTkv6ku+wTI9zav3LjShML39wyhVSWbTbMerDc79KECg+BoH6MhN2KxFpzxsanEp'
    'R5HyPXalBCQRMllCJuuyS8bU+b7DiT73hG1bNozOp6PDdmsr5KGVFwAWL17s55p+Namqhk/067MzB8Pwoy/tGjg7NhlUNKGS'
    'aJ2pG+Mmw3QvK3s3PPsYQzpD/Qn27Oljh3yuS7PnvHDX5qcPAHj9RFYc6S2pdD1/xSvL9wVZb2KaxjpwiLRDMgw1hIStbcg5'
    'Sb9Z/rMrtjwJAHdumDs/y/KSdOnQlUCHbWmBufOxc6YgW5knvPAsFt67hFo+FTKdkAlkDQUGvT39KJvUKptBolwR1NS4uip/'
    'GlcGb/Zrs49L4Xml/tTu3ttnPM9z/RJ/7YVlm59GHvJQ6x8eQiOoxLZvdW5v+mrTPCv4bifIzrbQ0FobyY6MHFcOddt7x+87'
    '7p8B4IdrTj1XevHNWrsPLFzYoVas/MCEdFz0zSp6P+W63lgiC3AF1nURaUYl9njnrm7bV9XSeLUiHJZg9voQ8bf6uwd+UXuc'
    'u064cvLQ/sjs3T3E0gtcHWHJnmXbvod8XqKtzf7pzdwBF83Iz/CyM0SL9OjTzhjzYZtyf3lIX/58cetvRv+zbNVZb5swbtzQ'
    'pU2PhLe0N53leMnPgmx6QjmqwtiMThPYvqEILHxiNqiElkLrcsp+pVTBi8xy2BrcGcfJ5rqx9aukI9/VvWtQ7++rELmB9KvB'
    'PTt+/PErUCgCb7CVe/OJ7JA4YzBdcPvsn8ox9GlVMbeZntqvtRfb9Zy1c5z25nZ9wYqJuZmTJn2qzo9u812bU6lURMYxHpML'
    'F0oLdPcxhhWgSIBFDQYH4j4W8rdpOXpcBAECL7gxSs1xu3bsT8Nq4jlBAC+R391xx9Z/PzAF4s2Wu288E48oT3MKcyQtIgPC'
    'gubFTf3OZO/LJMOZ59/a9IU1ze0vA8DxNePOVQbXlEIOcp6A6wlXK0BHcshIuyMQ2DNl/MR9r/QPbH+1z0RKM6VVfiGoyUZB'
    'LvOJOA0X7ts3SD37Kto6gedSfZ9M6Jodd3TdhwLEgZU7/yXLXRrtLs5bPPvzMkc/Vo4CYnG9swN3rb65owQAX/z1iVPHZsyJ'
    'EbN0tRxWKrfz9o8833PkYfnlF08tqcpnw2r4pWocTezrGeTYGCIE8GzmFyKquW7nsmd3IA+JNpi/1v0AFQqgYhH23Jvf+27k'
    '/Fv9enmxTnnQ0Xz3BOR+Udo7rfOR4tLw8PT5Yb+rLpoca+cdw2ll7qDhD1USM7uqQ6d/MAQShtCCWYhVYHy354cvPzGC8uiU'
    'f8vb6UO3wyd9Y9rc7LjstRknmO8HAjrW2hXui0xyt2FEnkf1iSpNTWMxSWmTS02CSmyQRAydGBB7uyTkI8La5Xt+tPWZg9x7'
    'LYT/RldMBQgsGhngAaD2H8ZPrx1fe7Hr2wsdxzudCQ0sR3qUNFVIQwHDNGxIDTjk7fBZPs2ueHL8kPfUpuWbhg6uA1ogjtbq'
    'f5Urpnw+L2e0zuAiHXKDcua4uvHHj5mYDZwJDmSd67nWc5wS+dmB2I8GXrq1o+9wY8xx0NXOf47ix+SYHJNj8n9D/he9+3gO'
    'NgNVPwAAAABJRU5ErkJggg=='
)
(OUT / 'favicon.png').write_bytes(favicon_png)
# Standard ICO container with a PNG image for clients requesting /favicon.ico.
(OUT / 'favicon.ico').write_bytes(
    struct.pack('<HHHBBBBHHII', 0, 1, 1, 48, 48, 0, 0, 1, 32,
                len(favicon_png), 22) + favicon_png
)
favicon_tag = '<link rel="icon" type="image/png" sizes="48x48" href="/favicon.png?v=1">'
favicon_pages = 0
for page in OUT.rglob('*.html'):
    document = page.read_text()
    if '</head>' not in document:
        continue
    # Remove previous icon declarations only, leaving other head metadata intact.
    document = re.sub(r'<link\b(?=[^>]*\brel=["\'](?:shortcut )?icon["\'])[^>]*>\s*',
                      '', document, flags=re.I)
    page.write_text(document.replace('</head>', favicon_tag + '</head>', 1))
    favicon_pages += 1
assert favicon_pages > 0 and (OUT / 'favicon.ico').exists()
print('Added branded browser icon to', favicon_pages, 'pages')
