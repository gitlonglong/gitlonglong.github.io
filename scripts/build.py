#!/usr/bin/env python3
"""Build a dependency-free academic homepage from editable JSON files."""
from pathlib import Path
from hashlib import sha256
from html import escape
from urllib.parse import urlparse
from datetime import datetime
import json
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist'
PROFILE = json.loads((ROOT / 'data/profile.json').read_text())
PAPERS = json.loads((ROOT / 'data/publications.json').read_text())
NEWS = json.loads((ROOT / 'data/news.json').read_text())
FIGURES = {p['id']: p for p in json.loads((ROOT / 'data/figure-sources.json').read_text()) if p.get('image')}
e = lambda value: escape(str(value), quote=True)
CATEGORIES = {'3d': '3D vision', 'generation': 'Visual generation', 'restoration': 'Image restoration', 'compression': 'Image compression', 'remote-sensing': 'Remote sensing', 'recognition': 'Recognition & representations', 'detection': 'Object detection', 'perception': 'Visual perception', 'attention': 'Visual representations'}


def versioned_asset(name):
    """Change the browser cache key whenever a shared asset changes."""
    path = OUT / 'assets' / name
    version = sha256(path.read_bytes()).hexdigest()[:12]
    return f'assets/{name}?v={version}'


def url(value):
    parsed = urlparse(value)
    if parsed.scheme not in ('', 'https', 'http', 'mailto') or value.startswith('//'):
        raise ValueError(f'Unsupported URL: {value}')
    return e(value)


def external(href, label, symbol=''):
    return f'<a href="{url(href)}" target="_blank" rel="noopener noreferrer">{icon(symbol) if symbol else ""}{e(label)}</a>'


def authorship_role(p):
    names = [author.rstrip('*').strip() for author in p['authors']]
    equal = set(p.get('equalContribution', []))
    equal.update(author.rstrip('*').strip() for author in p['authors'] if author.endswith('*'))
    # Equal contribution with the leading author is co-first authorship.
    if PROFILE['name'] in equal and names[0] in equal and len(equal) > 1:
        return 'co-first'
    return 'first' if names[0] == PROFILE['name'] else 'other'



def icon(name):
    paths = {
        'email': '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="m3 6 9 7 9-7"/>',
        'scholar': '<path d="m1 9 11-5 11 5-11 5zM5 11v6q7 5 14 0v-6M22 10v6"/>',
        'github': '<path d="M8.5 21.7v-3C4.4 20 4.8 16.5 3 16m12.5 5.7v-3.2c0-1.2-.3-2-1-2.6 3.7-.45 6-2.2 6-6.1a5 5 0 0 0-1.4-3.6c.4-1.2.4-2.6-.1-4-1.5 0-3.5 1.2-4.2 1.7a14 14 0 0 0-5.6 0C8.5 3.4 6.5 2.2 5 2.2c-.5 1.4-.5 2.8-.1 4a5 5 0 0 0-1.4 3.6c0 3.9 2.3 5.65 6 6.1-.7.6-1 1.4-1 2.6"/>',
        'download': '<path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"/>',
        'chevron': '<path d="m6 9 6 6 6-6"/>',
        'close': '<path d="m6 6 12 12M6 18 18 6"/>',
    }
    return f'<svg width="18" height="18" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{paths[name]}</svg>'


def paper_html(p):
    authors = []
    for author in p['authors']:
        name = author.rstrip('*').strip()
        label = e(name)
        if name == PROFILE['name']:
            label = '<strong>' + label + '</strong>'
        if author.endswith('*') or name in p.get('equalContribution', []):
            label += '<sup>*</sup>'
        authors.append(f'<span>{label}</span>')

    links = ''.join(external(p[field], label) for field, label in
                    [('paper', 'Paper'), ('code', 'Code'), ('project', 'Project')] if p.get(field))
    if p.get('bibtex'):
        links += f"""<details class="citation">
          <summary aria-label="BibTeX citation for {e(p['title'])}">BibTeX{icon('chevron')}</summary>
          <div class="citation-panel">
            <pre>{e(p['bibtex'])}</pre>
            <button type="button" class="copy-button" hidden>Copy citation</button>
            <span class="copy-status" role="status"></span>
          </div>
        </details>"""

    fig = FIGURES.get(p['id'])
    visual = ''
    if fig:
        alt = fig.get('description', f'Figure from {p["title"]}')
        visual = f"""<a class="paper-visual" href="{url(fig['image'])}" target="_blank" rel="noopener noreferrer" aria-label="Enlarge figure for {e(p['title'])}">
        <img src="{url(fig['image'])}" alt="{e(alt)}" width="{fig['width']}" height="{fig['height']}" loading="lazy">
      </a>"""
    venue, _, distinction = p['venue'].partition(' · ')
    label = f'{e(venue)} {p["year"]}'
    if distinction:
        label += f' ({e(distinction)})'
    return f"""<article class="paper" data-category="{e(p['category'])}" data-authorship="{authorship_role(p)}" id="paper-{p['id']}" aria-labelledby="title-{p['id']}">
      {visual}
      <div class="paper-body">
        <h4 class="paper-title" id="title-{p['id']}">{external(p['paper'], p['title'])}</h4>
        <p class="authors">{', '.join(authors)}</p>
        <div class="paper-links"><span class="venue">{label}</span>{links}</div>
        <p class="paper-summary">{e(p['summary'])}</p>
      </div>
    </article>"""


assert PAPERS, 'Add at least one publication'
assert len({p['id'] for p in PAPERS}) == len(PAPERS), 'Duplicate publication IDs'
for p in PAPERS:
    assert re.fullmatch(r'[a-z0-9-]+', p['id']), 'Use URL-safe publication IDs'
    assert p['category'] in CATEGORIES, p['category']
    assert isinstance(p['year'], int)
    assert p['summary'].strip(), f"Missing publication summary for {p['id']}"
PAPERS = sorted(PAPERS, key=lambda p: p['year'], reverse=True)
papers_by_id = {p['id']: p for p in PAPERS}
groups = []
for group_id, title in [('lead', 'First &amp; co-first author'), ('other', 'Other collaborations')]:
    works = [p for p in PAPERS if (authorship_role(p) != 'other') == (group_id == 'lead')]
    if not works:
        continue
    note = '<span class="equal-note">* Equal contribution</span>' if any(
        p.get('equalContribution') or any(a.endswith('*') for a in p['authors']) for p in works) else ''
    groups.append(f"""<section class="authorship-group" data-authorship-group="{group_id}" aria-labelledby="authorship-{group_id}">
    <div class="group-heading"><h3 id="authorship-{group_id}">{title}</h3>{note}</div>
    {''.join(paper_html(p) for p in works)}
  </section>""")


news_labels = {pid: label for item in NEWS for pid, label in item['labels'].items()}
news_links = {pid: f'<a href="#paper-{pid}">{e(label)}</a>'
              for pid, label in news_labels.items() if pid in papers_by_id}


def news_item(item):
    ids = item['paperIds']
    assert ids and len(set(ids)) == len(ids)
    assert item.get('sources'), 'Acceptance news needs a source for its date'
    date = ''
    if item['date']:
        month = datetime.strptime(item['date'], '%Y-%m')
        date = f'<time datetime="{item["date"]}">{month:%b %Y}</time>'
    venue = f'<span class="news-venue">{e(item["venue"])}</span>'
    if item.get('text'):
        sentence = e(item['text']).format(venue=venue, **news_links)
    else:
        titles = [news_links[pid] for pid in ids]
        subject = titles[0] if len(ids) == 1 else ', '.join(titles[:-1]) + ' and ' + titles[-1]
        verb = 'was' if len(ids) == 1 else 'were'
        preposition = 'at' if re.search(r'\d{4}$', item['venue']) else 'by'
        sentence = f'{subject} {verb} accepted {preposition} {venue}.'
    assert all(news_links[pid] in sentence for pid in ids), 'News text omits an accepted paper'
    return f'<li class="news-item" data-paper-ids="{e(" ".join(ids))}"><span>{date}</span><span>{sentence}</span></li>'


news_html = ''
if NEWS:
    rows = [news_item(i) for i in sorted(NEWS, key=lambda item: item['date'] or '', reverse=True)]
    news_html = f"""<section class="news" id="news" aria-labelledby="news-title">
    <h2 id="news-title">News</h2>
    <ul class="news-list">{''.join(rows)}</ul>
  </section>"""

links = ''
if PROFILE.get('email'):
    links += f'<a href="mailto:{e(PROFILE["email"])}">{icon("email")}Email</a>'
for field, label in [('scholar', 'Google Scholar'), ('github', 'GitHub'), ('cv', 'CV')]:
    if PROFILE.get(field):
        links += external(PROFILE[field], label, 'download' if field == 'cv' else field)

biography_links = {
    PROFILE[name_key]: PROFILE[url_key]
    for name_key, url_key in [('group', 'groupUrl'), ('institution', 'institutionUrl'), ('advisorName', 'advisorUrl')]
    if PROFILE.get(name_key) and PROFILE.get(url_key)
}
if biography_links:
    pattern = '(' + '|'.join(re.escape(name) for name in sorted(biography_links, key=len, reverse=True)) + ')'
    biography = ''.join(external(biography_links[part], part) if part in biography_links else e(part)
                        for part in re.split(pattern, PROFILE['biography']))
else:
    biography = e(PROFILE['biography'])
portrait = f'<img class="portrait" src="{url(PROFILE["photo"])}" alt="{e(PROFILE["name"])}" width="256" height="256">' if PROFILE.get('photo') else ''
options = '<option value="all">All topics</option>'
for key, label in CATEGORIES.items():
    if any(p['category'] == key for p in PAPERS):
        options += f'<option value="{key}">{label}</option>'
description = f'{PROFILE["name"]}, Ph.D. student at UESTC. Publications and research in computer vision, image restoration, and 3D vision.'
schema = {'@context': 'https://schema.org', '@type': 'Person', 'name': PROFILE['name'], 'jobTitle': PROFILE['role'], 'affiliation': {'@type': 'Organization', 'name': PROFILE['institution']}, 'sameAs': [PROFILE['scholar'], PROFILE['github']]}
canonical = ''
if PROFILE.get('siteUrl'):
    schema['url'] = PROFILE['siteUrl']
    canonical = f'<link rel="canonical" href="{url(PROFILE["siteUrl"])}"><meta property="og:url" content="{url(PROFILE["siteUrl"])}">'
jsonld = json.dumps(schema, ensure_ascii=False).replace('<', '\\u003c')
html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(PROFILE['name'])} | UESTC</title><meta name="description" content="{e(description)}"><meta name="theme-color" content="#ffffff"><meta property="og:title" content="{e(PROFILE['name'])} | UESTC"><meta property="og:description" content="{e(description)}"><meta property="og:type" content="website">{canonical}
<link rel="icon" href="{versioned_asset('favicon.svg')}" type="image/svg+xml">
<link rel="stylesheet" href="{versioned_asset('site.css')}">
<script src="{versioned_asset('site.js')}" defer></script>
<script type="application/ld+json">{jsonld}</script></head>
<body id="top">
<a class="skip-link" href="#main">Skip to content</a>
<main id="main" class="container">
  <header class="about" id="about">
    {portrait}
    <h1 id="name">{e(PROFILE['name'])}</h1>
    <div class="bio"><p>{biography}</p><p>{e(PROFILE['researchIntro'])}</p></div>
    <nav class="profile-links" aria-label="Contact and profiles">{links}</nav>
  </header>
  {news_html}
  <section class="publications" id="publications" aria-labelledby="publications-title">
    <div class="section-top">
      <h2 id="publications-title">Publications</h2>
      <div class="tools">
        <label class="topic-control" hidden>
          <span class="sr-only">Filter publications by topic</span>
          <select id="topic-filter">{options}</select>{icon('chevron')}
        </label>
        <a href="publications.bib" download="publications.bib">{icon('download')}BibTeX</a>
      </div>
    </div>
    <p class="sr-only" id="result-count" role="status">{len(PAPERS)} papers</p>
    {''.join(groups)}
  </section>
</main>
<footer class="container"><span>Updated {e(PROFILE['updated'])}</span><a href="#top">Back to top ↑</a></footer>
<dialog id="figure-dialog" aria-labelledby="figure-title">
  <form method="dialog"><button aria-label="Close figure" autofocus>{icon('close')}</button></form>
  <figure><div id="figure-image"></div><figcaption id="figure-title"></figcaption></figure>
</dialog>
</body></html>'''
OUT.mkdir(exist_ok=True)
(OUT / 'index.html').write_text(html, encoding='utf-8')
(OUT / '.nojekyll').touch()
(OUT / 'publications.bib').write_text('\n\n'.join(p['bibtex'] for p in PAPERS if p.get('bibtex')) + '\n')
(ROOT / 'publications.bib').write_text((OUT / 'publications.bib').read_text())
if PROFILE.get('siteUrl'):
    (OUT / 'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{e(PROFILE["siteUrl"])}</loc></url></urlset>')
    (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {PROFILE["siteUrl"].rstrip("/")}/sitemap.xml\n')
else:
    (OUT / 'sitemap.xml').unlink(missing_ok=True)
    (OUT / 'robots.txt').write_text('User-agent: *\nAllow: /\n')
# The user site publishes main / (root). Keep a root entry with paths pointing
# at the same assets, while dist remains independently previewable/exportable.
root_html = html.replace('href="assets/', 'href="dist/assets/').replace('src="assets/', 'src="dist/assets/')
(ROOT / 'index.html').write_text(root_html, encoding='utf-8')
(ROOT / '.nojekyll').touch()
(ROOT / 'robots.txt').write_text((OUT / 'robots.txt').read_text())
if (OUT / 'sitemap.xml').exists():
    (ROOT / 'sitemap.xml').write_text((OUT / 'sitemap.xml').read_text())
else:
    (ROOT / 'sitemap.xml').unlink(missing_ok=True)
sources = '# Content sources\n\nVerified 2026-11-04.\n\n'
sources += '- Google Scholar exact profile: https://scholar.google.com/citations?user=CsVTBJoAAAAJ&hl=en&pagesize=100\n'
sources += '- Complete snapshot: 18 article rows, “Articles 1–18”, Show more disabled. The profile was retrieved through the configured proxy after a direct timeout.\n'
sources += f'- The homepage currently displays {len(PAPERS)} entries. Explicit author-requested exclusions are recorded in data/publication-exclusions.json; the historical Scholar snapshot is preserved. Formal venue year is used for grouping.\n'
sources += '- Identity/group: https://github.com/gitlonglong. User confirmed PhD student at UESTC, GitHub gitlonglong, and public email lwsch5940@163.com.\n'
sources += '- User confirmed advisor Shuhang Gu: https://shuhanggu.github.io/. The group website https://diggers.ai/ is linked by UESTC’s official article https://news.uestc.edu.cn/info/1005/38639.htm.\n'
sources += '- Portrait is the photo from the user-supplied Scholar profile. Paper figures come from the authors’ official repositories or the user-provided paper PDFs; extraction pages and regions are recorded in data/figure-sources.json.\n'
sources += '- Descriptions are original summaries. Equal contribution is only marked when supported by Scholar or the authors’ repository. No citation statistics are reproduced.\n'
sources += '- Every displayed BibTeX entry was audited against official conference/publisher exports or publisher-deposited Crossref metadata; preprints use official arXiv BibTeX. Citation sources and findings are recorded in data/citation-audit.json. Unverified fields are omitted and citation keys are preserved.\n\n'
sources += '- Authorship groups use author order and verified equal-contribution marks; co-first authors share the leading author’s contribution group.\n\n'
sources += '## Acceptance news\n\n'
for item in NEWS:
    sources += f'- {item["date"] or "Acceptance month not established"} / {item["venue"]} / {", ".join(item["paperIds"])}: {item["evidenceNote"]}\n'
    sources += ''.join(f'  - {source}\n' for source in item['sources'])
    if item.get('evidenceDocument'):
        doc = item['evidenceDocument']
        sources += f'  - Supplied publisher PDF: {doc["fileName"]}, page {doc["page"]}: “{doc["quote"]}”\n'
sources += '\n'
for p in PAPERS:
    sources += f'## {p["title"]}\n\n' + '\n'.join(f'- {s}' for s in p['sources']) + '\n'
    if p['id'] in FIGURES:
        figure = FIGURES[p['id']]
        sources += f'- Figure: {figure["source"]}\n'
        if figure.get('localSource'):
            sources += f'- Supplied PDF figure: {figure["localSource"]}, page {figure["pdfPage"]}, Figure {figure["figureNumber"]}.\n'
    sources += '\n'
(ROOT / 'SOURCES.md').write_text(sources)
print(f'Built {OUT / "index.html"} with {len(PAPERS)} publications.')
