"""Build accessible calculator content, metadata and genuinely relevant internal links."""
from pathlib import Path
from xml.etree import ElementTree as ET
import html, json, re, shutil

BASE='https://saveplanet.com.au/'
UPDATED='2026-12-15'
NS='http://www.sitemaps.org/schemas/sitemap/0.9'
VERIFY='2KIwEs8gqfcqg-ZYo9N--vBjW70yO5b3kI5s8WrKVCc'
CER='https://cer.gov.au/schemes/renewable-energy-target/small-scale-renewable-energy-scheme/small-scale-technology-certificates/calculate-small-scale-technology-certificate-entitlements'
DCCEEW='https://www.dcceew.gov.au/energy/programs/cheaper-home-batteries/eligibility-information'
ENERGY='https://www.energy.gov.au/solar/financial-benefits-solar/how-solar-pays-itself-and-batteries-reduce-bills'
REBATETITLE='Solar & Battery Rebate Calculator Australia | Save Planet'
REBATEDESC='Estimate federal solar panel and home battery STCs by postcode, system size and installation date. Compare 2026 and 2027 estimates and check official eligibility conditions.'
SAVINGSTITLE='Solar Calculator Australia – Battery Savings & Payback | Save Planet'
SAVINGSDESC='Compare solar-only and solar plus battery annual savings, grid imports and simple payback with your electricity usage, system size and tariff. Free Australian solar calculator.'
esc=lambda s:html.escape(str(s),quote=True)
SWITCH='<section class="calculator-switch"><div class="wrap"><a href="rebate-calculator.html" aria-current="page">Federal solar &amp; battery rebate (STC) calculator</a><a href="solar-savings-calculator.html">Solar savings &amp; payback calculator</a></div></section>'
HUB='''<section class="calculator-comparison-section" aria-label="Energy calculators"><div class="wrap"><h2>Solar and battery calculators</h2><p>Plan an upgrade using your own system details. Compare indicative federal rebate entitlements, electricity savings and simple payback.</p><div class="calculator-card-grid"><article class="calculator-card"><h3>Solar &amp; battery rebate calculator</h3><p>Estimate Small-scale Technology Certificates (STCs) for rooftop solar and home batteries using capacity, installation date and postcode.</p><a class="btn" href="rebate-calculator.html">Calculate your potential rebate</a></article><article class="calculator-card"><h3>Solar savings &amp; battery payback calculator</h3><p>Compare annual solar-only and battery savings with your electricity tariff, consumption and actual installed quote.</p><a class="btn secondary" href="solar-savings-calculator.html">Estimate electricity savings</a></article></div></div></section>'''
RELATED='''<section class="calculator-related" aria-label="Related calculators"><div class="wrap"><div><h2>Explore your solar and battery estimate</h2><p>Compare indicative federal STCs and annual electricity savings using your own system details and tariff.</p></div><div class="row"><a class="btn" href="rebate-calculator.html">Rebate calculator</a><a class="btn secondary" href="solar-savings-calculator.html">Savings calculator</a></div></div></section>'''
REBATEGUIDE=f'''<section class="section calculator-guide"><div class="wrap"><h2>Solar and battery rebate calculator: what it estimates</h2><p>Our calculator estimates federal Small-scale Technology Certificates (STCs) for an eligible rooftop solar installation, an eligible home battery, or both. Enter an installation date, Australian postcode for solar, panel capacity, and the battery’s confirmed usable capacity. Choose your own assumed certificate value in Australian dollars. This is an independent Save Planet estimate, not an official approval or an offer of a guaranteed discount.</p><div class="calculator-explainer"><article><h3>Solar panel STC calculator</h3><p>Solar certificate estimates depend on rated array size, system location and remaining installation-year deeming period. Check the official postcode zone for the installation address.</p></article><article><h3>Home battery rebate calculator</h3><p>Battery certificate estimates depend on the confirmed usable storage capacity, the applicable date-specific factor and the capacity tiers in force. Nominal and usable capacities can differ.</p></article><article><h3>Estimate the potential dollar value</h3><p>The estimated certificate count is multiplied by your chosen assumed STC value. This is not a live market price; an actual installed discount depends on the quote and certificate arrangements.</p></article></div><h2>Solar and battery rebate questions</h2>
<details><summary>How do I calculate STCs for a rooftop solar system?</summary><p>Select solar or solar plus battery, enter the installation postcode and the total array capacity in kilowatts, and choose an installation date. Confirm the result and eligibility with the <a href="{CER}">Clean Energy Regulator’s certificate calculator guidance</a> and your installer.</p></details>
<details><summary>Can I calculate rebates for Fox ESS, Sungrow, GoodWe, Sigenergy or Tesla batteries?</summary><p>Choose an available model or enter the exact confirmed nominal and usable capacity manually. A brand name or size alone does not establish eligibility. Confirm the selected configuration, product approval status, installation date and the applicable program rules before relying on the estimate.</p></details>
<details><summary>Can I compare a battery installation in 2026 and 2027?</summary><p>Yes. Change the installation date and recalculate to see how the current scheduled factors and capacity tiers affect the estimate. The calculator separately labels modelled future changes that were announced but are still subject to regulations being made. Check the current <a href="{DCCEEW}">Australian Government battery program eligibility information</a> before arranging an installation.</p></details>
<details><summary>Does the calculator guarantee that I qualify for a government rebate?</summary><p>No. Product and installation requirements, eligibility, documentation, previous claims and circumstances affect the entitlement. Your final quote must account for the actual system configuration and confirmed certificate arrangements.</p></details>
<details><summary>Is this the official REC Registry calculator?</summary><p>No. It is an independent estimate intended for preliminary planning. Confirm certificate calculations with the Clean Energy Regulator, REC Registry and the appropriate registered agent before making a claim.</p></details>
<details><summary>How much money could solar and a home battery save?</summary><p>Rebates reduce the upfront cost, while electricity savings depend on generation, consumption, import and feed-in tariffs. Use our separate <a href="solar-savings-calculator.html">solar and battery savings and payback calculator</a> to compare annual scenarios using your own figures.</p></details>
<p class="calculator-source">Official references: <a href="{CER}">Clean Energy Regulator — calculate certificate entitlements</a> · <a href="{DCCEEW}">Australian Government — battery eligibility information</a>.</p></div></section>'''

def once(s,old,new,context):
    if s.count(old)!=1: raise ValueError('Unexpected '+context)
    return s.replace(old,new,1)

def add_style(s):
    if 'href="assets/calculator-seo.css"' not in s:
        s=once(s,'</head>','<link rel="stylesheet" href="assets/calculator-seo.css"></head>','HTML head')
    return s

def set_metadata(s,title,description,canonical,image=None):
    s,n=re.subn(r'<title>.*?</title>',lambda _: '<title>'+esc(title)+'</title>',s,count=1,flags=re.S)
    if n!=1:raise ValueError('Missing page title')
    s,n=re.subn(r'<meta name="description" content="[^"]*">',lambda _: '<meta name="description" content="'+esc(description)+'">',s,count=1)
    if n!=1:raise ValueError('Missing page description')
    s=re.sub(r'<link\b[^>]*\brel=["\']canonical["\'][^>]*>', '',s,flags=re.I)
    s=re.sub(r'<meta\b[^>]*\bproperty=["\']og:(?:title|description|url|type|image)["\'][^>]*>','',s,flags=re.I)
    tags='<link rel="canonical" href="'+esc(canonical)+'">'
    for name,value in [('title',title),('description',description),('url',canonical),('type','website')]+([('image',BASE+image)] if image else []):
        tags+='<meta property="og:'+name+'" content="'+esc(value)+'">'
    return once(s,'</head>',tags+'</head>','metadata head')

def schema_for(s,title,description,url,image,name):
    graph={'@context':'https://schema.org','@graph':[
        {'@type':'WebPage','@id':url+'#page','url':url,'name':title,'description':description,'inLanguage':'en-AU','dateModified':UPDATED,'primaryImageOfPage':BASE+image,'mainEntity':{'@id':url+'#calculator'},'breadcrumb':{'@id':url+'#breadcrumbs'}},
        {'@type':'WebApplication','@id':url+'#calculator','name':name,'url':url,'description':description,'applicationCategory':'FinanceApplication','operatingSystem':'Web browser','isAccessibleForFree':True,'offers':{'@type':'Offer','price':'0','priceCurrency':'AUD'},'publisher':{'@type':'Organization','name':'Save Planet Pty Ltd','url':BASE}},
        {'@type':'BreadcrumbList','@id':url+'#breadcrumbs','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':BASE},{'@type':'ListItem','position':2,'name':name,'item':url}]}
    ]}
    return once(s,'</head>','<script type="application/ld+json">'+json.dumps(graph).replace('<','\\u003c')+'</script></head>','schema head')

def utility_links(s):
    # Add actual links in the existing footer Quick Links section, preserving the rest of the footer.
    marker='<div><h2>Quick Links</h2><ul>'
    if marker in s:
        s=s.replace(marker,marker+'<li><a href="rebate-calculator.html">Solar &amp; battery rebate calculator</a></li><li><a href="solar-savings-calculator.html">Solar savings calculator</a></li>',1)
    return s

def normalize_calculator_nav(s,page):
    # Use one consistent main-menu calculator entry, including the calculator
    # pages whose historical header otherwise omitted it.
    def transform(match):
        nav=match.group(0)
        calculator_page=page in {'rebate-calculator','solar-savings-calculator'}
        if calculator_page:
            nav=re.sub(r'(<a href="rebates\.html") aria-current="(?:page|location)"',r'\1',nav)
        marker=' aria-current="page"' if page=='rebate-calculator' else (' aria-current="location"' if page=='solar-savings-calculator' else '')
        link='<a href="rebate-calculator.html"'+marker+'>Calculators</a>'
        nav,found=re.subn(r'<a href="rebate-calculator\.html"(?: aria-current="(?:page|location)")?>Calculators?</a>',lambda _:link,nav,count=1)
        if not found:
            nav,added=re.subn(r'<a href="rebates\.html"[^>]*>Rebates</a>',lambda m:m.group(0)+link,nav,count=1)
            if added!=1: raise ValueError('Calculator navigation missing Rebates entry: '+page)
        return nav
    return re.sub(r'<nav id="navigation"[^>]*>.*?</nav>',transform,s,count=1,flags=re.S)

def apply_calculator_seo(root:Path,out:Path):
    for f in ('calculator-seo.css','solar-savings-calculator.js'):
        shutil.copyfile(root/f,out/'assets'/f)
    rebatepath=out/'rebate-calculator.html'
    template=rebatepath.read_text()
    # Keep all fields and current STC logic intact. Make search visitors see the calculator first.
    rebate=once(template,'<body id="top">','<body id="top" data-calculator-page>','calculator body')
    rebate=once(rebate,'<section class="calc-section">',SWITCH+'<section class="calc-section">','rebate switch')
    rebate=once(rebate,'</main>',REBATEGUIDE+'</main>','rebate guide')
    rebate=set_metadata(rebate,REBATETITLE,REBATEDESC,BASE+rebatepath.name,'assets/rebate-calculator-cover.webp')
    rebate=schema_for(add_style(rebate),REBATETITLE,REBATEDESC,BASE+rebatepath.name,'assets/rebate-calculator-cover.webp','Solar and battery rebate calculator')
    rebatepath.write_text(rebate)
    savings=once(template,'<body id="top">','<body id="top" data-calculator-page>','savings body')
    savings,n=re.subn(r'<main\b.*?</main>',lambda _:(root/'solar-savings-main.html').read_text(),savings,count=1,flags=re.S)
    if n!=1: raise ValueError('Missing template main')
    savings=once(savings,'<script src="assets/stc-rules.js" defer></script><script src="assets/stc-calculator.js" defer></script>','<script src="assets/solar-savings-calculator.js" defer></script>','savings script')
    savings=savings.replace('href="rebate-calculator.html" aria-current="page">Calculator</a>','href="rebate-calculator.html">Calculators</a>')
    savings=set_metadata(savings,SAVINGSTITLE,SAVINGSDESC,BASE+'solar-savings-calculator.html','assets/banner-solar.webp')
    savings=schema_for(add_style(savings),SAVINGSTITLE,SAVINGSDESC,BASE+'solar-savings-calculator.html','assets/banner-solar.webp','Solar and battery savings calculator')
    (out/'solar-savings-calculator.html').write_text(savings)
    # Do not block visitors with an unsolicited dialog on calculator landing pages.
    # The homepage arrival popup and every Get a quote action remain unchanged.
    menu=out/'assets'/'menu.js'
    menu.write_text(once(menu.read_text(),'if (!seenThisVisit && window.top === window) {','if (!seenThisVisit && window.top === window && !document.body.hasAttribute("data-calculator-page")) {','arrival popup'))
    linked=0
    for file in out.glob('*.html'):
        s=file.read_text()
        if 'href="assets/style.css"' not in s:continue
        s=utility_links(s)
        s=s.replace('href="rebate-calculator.html">Calculator</a>','href="rebate-calculator.html">Calculators</a>')
        s=s.replace('href="rebate-calculator.html" aria-current="page">Calculator</a>','href="rebate-calculator.html" aria-current="page">Calculators</a>')
        n=file.stem
        s=normalize_calculator_nav(s,n)
        if n=='index':
            s=set_metadata(s,'Solar Panels, Batteries & Home Energy Australia | Save Planet','Explore solar panel installation, home battery storage, heat pump hot water, air conditioning and free energy calculators from Save Planet across Australia.',BASE,'assets/banner-solar.webp')
            s=once(s,'</head>','<meta name="google-site-verification" content="'+VERIFY+'"></head>','Search Console verification')
            s=once(s,'<section class="section featured">',HUB+'<section class="section featured">','homepage calculator section')
            s=add_style(s);linked+=1
        elif n=='rebates':
            s=set_metadata(s,'Solar & Battery Rebates Australia | Government Incentives | Save Planet','Explore government solar and battery incentives, federal STCs and eligibility information. Estimate potential certificate value with the Save Planet rebate calculator.',BASE+file.name,'assets/rebates-home-consultation.webp')
            s=once(s,'<section class="bottom-photo-banner">',HUB+'<section class="bottom-photo-banner">','rebates calculator section')
            s=add_style(s);linked+=1
        elif n=='sitemap':
            s=s.replace('<li><a href="rebates.html">Government Rebates</a></li>','<li><a href="rebates.html">Government Rebates</a></li><li><a href="rebate-calculator.html">Solar &amp; battery rebate calculator</a></li><li><a href="solar-savings-calculator.html">Solar &amp; battery savings calculator</a></li>',1)
        elif n in {'packages','package-solar','package-battery','package-fox','package-sungrow','catalogue','blog'} or (
            n.startswith('blog-') and re.search(r'(solar|battery|batteries|stc|sigenergy|sungrow|fox-ess|goodwe|tesla)',n,re.I)
            and re.search(r'(rebate|stc|savings|payback|quote|capacity|size|kwh|kw-|storage|system|battery)',n,re.I)):
            s=once(s,'</main>',RELATED+'</main>','related calculator links: '+n)
            s=add_style(s);linked+=1
        file.write_text(s)
    ET.register_namespace('',NS)
    sitemap=out/'sitemap.xml';tree=ET.parse(sitemap);root_node=tree.getroot()
    dates={BASE,BASE+'rebate-calculator.html',BASE+'solar-savings-calculator.html',BASE+'rebates.html'}
    for url in sorted(dates):
        node=next((n for n in root_node if n.findtext('{'+NS+'}loc')==url),None)
        if node is None:
            node=ET.SubElement(root_node,'{'+NS+'}url');ET.SubElement(node,'{'+NS+'}loc').text=url
        lm=node.find('{'+NS+'}lastmod')
        if lm is None:lm=ET.SubElement(node,'{'+NS+'}lastmod')
        lm.text=UPDATED
    tree.write(sitemap,encoding='utf-8',xml_declaration=True)
    print('Calculator SEO: 2 distinct calculator pages,',linked,'contextual internal-link sections; sitemap updated.')
