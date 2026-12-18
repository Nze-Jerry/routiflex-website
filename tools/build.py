#!/usr/bin/env python3
"""Builds the Routiflex website into the repository root.

Cloudflare Pages serves the repository root as it is (no build command), so the
generated HTML is committed. Run after any change to site.config.json or src/:

    python tools/build.py           build everything
    python tools/build.py --check   build, then fail if any internal link,
                                    asset or anchor is missing

Only the Python standard library is used.
"""
import hashlib
import html
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'src'
CFG = json.loads((ROOT / 'site.config.json').read_text(encoding='utf-8'))
SITE = CFG['site']
BASE = SITE['url'].rstrip('/')
TODAY = date.today().isoformat()

# Every generated file, so a page removed from src/ is removed from the site.
MANIFEST = ROOT / 'tools' / '.generated.json'

esc = html.escape


def read(p):
    return Path(p).read_text(encoding='utf-8')


def write(rel, text):
    out = ROOT / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding='utf-8', newline='\n')
    generated.append(rel.replace('\\', '/'))


generated = []


def asset_version(rel):
    """Short content hash, so assets can be cached for a year and still update."""
    return hashlib.sha256((ROOT / rel.lstrip('/')).read_bytes()).hexdigest()[:10]


def split_meta(text, name):
    m = re.match(r'\s*<!--meta\s*(\{.*?\})\s*-->\s*', text, re.S)
    if not m:
        raise SystemExit('%s: missing <!--meta {...} --> block' % name)
    return json.loads(m.group(1)), text[m.end():]


# ---------------------------------------------------------------- data

def data(name):
    return json.loads(read(SRC / 'data' / (name + '.json')))


SHOTS = data('screenshots')
RELEASES = data('releases')
FEATURES = data('features')


def cfg_get(path):
    cur = CFG
    for part in path.split('.'):
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def money(v):
    return 'US$' + v


# ---------------------------------------------------------------- partials

def logo_svg(size=36, title=False):
    # The official icon (marketing/app-icon/Routiflex-Icon-Original.svg), unchanged,
    # with a corner radius applied by the container only.
    t = '<title>Routiflex</title>' if title else ''
    hidden = '' if title else ' aria-hidden="true" focusable="false"'
    return ('<svg class="logo-mark" width="%d" height="%d" viewBox="0 0 1024 1024"%s>%s'
            '<rect width="1024" height="1024" fill="#123F43"/>'
            '<path d="M590.780,217.988 A304.384,304.384 0 1 0 806.012,590.780" fill="none" '
            'stroke="#FFD27A" stroke-width="126.208" stroke-linecap="round"/>'
            '<circle cx="512" cy="512" r="81.664" fill="#FFD27A"/></svg>') % (size, size, hidden, t)


def icon(name):
    """Small line icons (drawn for this site, 24x24, currentColor)."""
    paths = {
        'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
        'sliders': '<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
        'calendar': '<rect x="3.5" y="5" width="17" height="15" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
        'bell': '<path d="M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15z"/><path d="M10 20a2 2 0 0 0 4 0"/>',
        'shield': '<path d="M12 3l7 3v5c0 5-3 8.5-7 10-4-1.5-7-5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
        'lock': '<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/>',
        'offline': '<path d="M3 3l18 18"/><path d="M8.5 16.5a5 5 0 0 1 7 0M5 12.5a10 10 0 0 1 5-2.6M14.5 10a10 10 0 0 1 4.5 2.5M2 8.8a15 15 0 0 1 4-2.6M11 5.1A15 15 0 0 1 22 8.8"/><circle cx="12" cy="20" r="1"/>',
        'walk': '<circle cx="13" cy="4.5" r="1.8"/><path d="M10 21l2.2-6.5L15 17v4M8 12l2-4.5 4 1.5 2 3.5M9.7 9.5L8 14"/>',
        'heart': '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
        'book': '<path d="M5 4.5h9a3 3 0 0 1 3 3V20H8a3 3 0 0 1-3-3z"/><path d="M5 17a3 3 0 0 1 3-3h9"/>',
        'cards': '<rect x="3" y="6" width="11" height="15" rx="2" transform="rotate(-8 8.5 13.5)"/><rect x="10" y="3" width="11" height="15" rx="2"/>',
        'widget': '<rect x="3.5" y="3.5" width="7" height="7" rx="2"/><rect x="13.5" y="3.5" width="7" height="7" rx="2"/><rect x="3.5" y="13.5" width="17" height="7" rx="2"/>',
        'globe': '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18"/>',
        'backup': '<path d="M12 15V4M8 8l4-4 4 4"/><path d="M5 13v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5"/>',
        'transfer': '<path d="M4 8h13l-3-3M20 16H7l3 3"/>',
        'gap': '<path d="M4 12h4M16 12h4"/><rect x="8" y="7" width="8" height="10" rx="2"/>',
        'door': '<path d="M6 21V4h10v17M4 21h16"/><circle cx="13" cy="12.5" r=".9"/>',
        'battery': '<rect x="3" y="7" width="16" height="10" rx="2"/><path d="M21 10.5v3M6.5 10v4"/>',
        'shift': '<path d="M4 7h11l-3-3M4 7l3 3M20 17H9l3 3M20 17l-3-3"/>',
        'sparkle': '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5L18 18M6 18l2.5-2.5M15.5 8.5L18 6"/>',
        'check': '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
        'arrow': '<path d="M5 12h14M13 6l6 6-6 6"/>',
        'play': '<path d="M8 5l11 7-11 7z"/>',
        'mail': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 6l8.5 7 8.5-7"/>',
        'search': '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',
        'accessibility': '<circle cx="12" cy="4.5" r="1.8"/><path d="M5 8.5l7 1.5 7-1.5M12 10v4.5M12 14.5l-3 6.5M12 14.5l3 6.5"/>',
        'moon': '<path d="M19 14.5A7.5 7.5 0 0 1 9.5 5 7.5 7.5 0 1 0 19 14.5z"/>',
        'pill': '<rect x="3" y="9" width="18" height="6" rx="3" transform="rotate(-35 12 12)"/><path d="M9.5 8.5l5 7"/>',
        'drop': '<path d="M12 3.5c3 4 6 7.3 6 10.5a6 6 0 0 1-12 0c0-3.2 3-6.5 6-10.5z"/>',
        'star': '<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.8L12 16.9 6.8 19.6l1-5.8L3.5 9.7l5.9-.8z"/>',
        'chart': '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
        'external': '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
        'menu': '<path d="M4 7h16M4 12h16M4 17h16"/>',
        'close': '<path d="M6 6l12 12M18 6L6 18"/>',
    }
    return ('<svg class="ico" viewBox="0 0 24 24" width="24" height="24" aria-hidden="true" '
            'focusable="false" fill="none" stroke="currentColor" stroke-width="1.8" '
            'stroke-linecap="round" stroke-linejoin="round">%s</svg>') % paths[name]


def play_badge(size='lg'):
    d = CFG['download']
    if d['googlePlayLive']:
        return ('<a class="btn btn-store btn-%s" href="%s" rel="noopener">%s'
                '<span><small>Get it on</small>Google Play</span></a>') % (
                    size, esc(d['googlePlayUrl']), icon('play'))
    return ('<span class="btn btn-store btn-%s is-soon" role="note">%s'
            '<span><small>Android</small>%s</span></span>') % (size, icon('play'), esc(d['comingSoonText']))


def status_line():
    d = CFG['download']
    if d['googlePlayLive']:
        return 'Available on Google Play for %s.' % esc(CFG['app']['minAndroid'])
    return ('Not on Google Play yet. When it launches, this site will link to the official '
            'listing. Please don\'t install Routiflex from other sources.')


def shot(key, cls='', sizes='(min-width: 960px) 320px, 70vw', eager=False):
    s = SHOTS['items'][key]
    w, h = s['w'], s['h']
    srcset = ', '.join('/assets/shots/%s-%d.webp %dw' % (key, x, x) for x in s['widths'])
    largest = max(s['widths'])
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return ('<img class="%s" src="/assets/shots/%s-%d.webp" srcset="%s" sizes="%s" '
            'width="%d" height="%d" alt="%s" %s>') % (
                cls, key, largest, srcset, sizes, w, h, esc(s['alt']), load)


def device(key, kind=None, eager=False, sizes=None, caption=None):
    s = SHOTS['items'][key]
    kind = kind or s['device']
    sz = sizes or {'phone': '(min-width: 960px) 300px, 62vw',
                   'fold': '(min-width: 960px) 420px, 80vw',
                   'tablet': '(min-width: 960px) 560px, 90vw'}[kind]
    fig = '<div class="device device-%s">%s</div>' % (kind, shot(key, '', sz, eager))
    if caption:
        return '<figure class="device-fig">%s<figcaption>%s</figcaption></figure>' % (fig, caption)
    return fig


def price_block():
    p = CFG['pricing']
    if p['published']:
        yearly = '<p class="price"><strong>%s</strong> a year</p>' % money(p['yearly'])
        life = '<p class="price"><strong>%s</strong> once</p>' % money(p['lifetime'])
        note = ('Prices are in US dollars. Google Play shows the price for your country, in your '
                'currency, before you confirm; local prices and taxes can differ.')
    else:
        yearly = '<p class="price price-tba">Subscription · price shown at launch</p>'
        life = '<p class="price price-tba">One-time purchase · price shown at launch</p>'
        note = ('Prices will be shown here when Routiflex launches. Google Play always shows the '
                'price for your country, in your currency, before you confirm.')
    return yearly, life, note


def more_apps(heading_level=2, compact=False):
    out = []
    h = 'h%d' % heading_level
    for a in CFG['moreApps']:
        gp = ('<a class="btn btn-ghost" href="%s" rel="noopener">Google Play</a>' % esc(a['googlePlayUrl'])
              if a['googlePlayLive'] and a['googlePlayUrl']
              else '<span class="pill pill-muted">Google Play: coming soon</span>')
        feats = ''.join('<li>%s%s</li>' % (icon('check'), esc(f)) for f in a['features'])
        out.append('''
<section class="more-apps%s" aria-labelledby="more-apps-title">
  <div class="wrap">
    <div class="more-apps-head">
      <p class="eyebrow">More apps by Vantage Data Media</p>
      <%s id="more-apps-title">Two apps. One commitment to privacy.</%s>
      <p class="lede">Routiflex helps you manage your time. Qash Compass helps you manage your money. Both are designed to give you greater control over your personal information and independence from constant internet connectivity.</p>
    </div>
    <div class="app-card">
      <div class="app-card-text">
        <div class="app-id"><img src="%s" width="56" height="56" alt="" loading="lazy" decoding="async"><div><h3>%s</h3><p class="app-tag">%s</p></div></div>
        <p>%s</p>
        %s
        <div class="btn-row">
          <a class="btn btn-primary" href="%s" rel="noopener">%sMicrosoft Store</a>
          <a class="btn btn-ghost" href="%s" rel="noopener">Visit website</a>
          %s
        </div>
      </div>
      <figure class="app-card-shot">
        <div class="device device-laptop"><img src="%s" srcset="%s 683w, %s 1366w" sizes="(min-width: 960px) 520px, 90vw" width="1366" height="768" alt="%s" loading="lazy" decoding="async"></div>
      </figure>
    </div>
  </div>
</section>''' % (' is-compact' if compact else '', h, h, esc(a['icon']), esc(a['name']), esc(a['tagline']),
                 esc(a['description']),
                 '' if compact else '<ul class="ticks">%s</ul>' % feats,
                 esc(a['microsoftStore']), icon('external'), esc(a['website']), gp,
                 esc(a['screenshot']), esc(a['screenshotSmall']), esc(a['screenshot']), esc(a['screenshotAlt'])))
    return '\n'.join(out)


def feature_cards(group=None, limit=None, link=True):
    items = [f for f in FEATURES if group is None or f['group'] == group]
    if limit:
        items = [f for f in items if f.get('home')][:limit]
    out = []
    for f in items:
        more = ('<a class="card-link" href="/features/#%s">How it works%s</a>' % (f['id'], icon('arrow'))
                if link else '')
        badge = '<span class="pill pill-free">Free</span>' if f.get('free') else ''
        out.append('<article class="feature-card"><div class="feature-ico">%s</div><h3>%s %s</h3><p>%s</p>%s</article>'
                   % (icon(f['icon']), esc(f['title']), badge, esc(f['summary']), more))
    return '<div class="feature-grid">%s</div>' % ''.join(out)


LANG_CODES = {'العربية': ('ar', 'rtl'), 'Español': ('es', 'ltr')}


def lang_attr(s):
    """lang and dir for a caption written in the screenshot's own language."""
    code = LANG_CODES.get(s['lang'])
    return ' lang="%s" dir="%s"' % code if code else ''


def data_lang(s):
    code = LANG_CODES.get(s['lang'])
    return ' data-lang="%s" data-dir="%s"' % code if code else ''


def gallery():
    cats = SHOTS['categories']
    order = SHOTS['gallery']
    filters = ''.join('<button type="button" class="chip" data-filter="%s" aria-pressed="false">%s</button>'
                      % (c['id'], esc(c['label'])) for c in cats)
    devices = ''.join('<button type="button" class="chip" data-device="%s" aria-pressed="false">%s</button>'
                      % (d, label) for d, label in (('phone', 'Phone'), ('fold', 'Foldable'), ('tablet', 'Tablet')))
    tiles = []
    for i, key in enumerate(order):
        s = SHOTS['items'][key]
        tiles.append(
            '<li class="g-item g-%s" data-cat="%s" data-device="%s">'
            '<a class="g-link" href="/assets/shots/%s-%d.webp" data-index="%d" data-caption="%s"%s>'
            '%s<span class="g-cap"><span%s>%s</span><small>%s · <span%s>%s</span></small></span></a></li>' % (
                s['device'], s['cat'], s['device'], key, max(s['widths']), i, esc(s['caption']), data_lang(s),
                shot(key, '', '(min-width: 1100px) 260px, (min-width: 700px) 30vw, 45vw'),
                lang_attr(s), esc(s['caption']), esc({'phone': 'Phone', 'fold': 'Foldable', 'tablet': 'Tablet'}[s['device']]),
                lang_attr(s), esc(s['lang'])))
    return ('<div class="gallery-tools" role="group" aria-label="Filter screenshots">'
            '<button type="button" class="chip" data-filter="all" aria-pressed="true">All</button>%s'
            '<span class="chip-sep" aria-hidden="true"></span>%s</div>'
            '<p class="gallery-count" aria-live="polite"><span data-count>%d</span> screenshots</p>'
            '<ul class="gallery" data-gallery>%s</ul>'
            '<dialog class="lightbox" aria-label="Screenshot viewer">'
            '<div class="lb-inner"><img alt="" width="1080" height="2400"><p class="lb-cap" aria-live="polite"></p>'
            '<button type="button" class="lb-btn lb-prev" aria-label="Previous screenshot">‹</button>'
            '<button type="button" class="lb-btn lb-next" aria-label="Next screenshot">›</button>'
            '<button type="button" class="lb-btn lb-close" aria-label="Close viewer">%s</button></div></dialog>'
            % (filters, devices, len(order), ''.join(tiles), icon('close')))


def releases():
    out = []
    for r in RELEASES['released']:
        items = ''.join('<li>%s</li>' % x for x in r['items'])
        tag = '<span class="pill %s">%s</span>' % (r.get('pillClass', 'pill-muted'), esc(r['status']))
        out.append('<article class="release" id="v%s"><header><h3>Version %s <small>build %s</small></h3>%s'
                   '<p class="release-date"><time datetime="%s">%s</time></p></header><p>%s</p><ul>%s</ul></article>'
                   % (r['version'].replace('.', '-'), esc(r['version']), r['build'], tag, r['date'],
                      esc(r['dateLabel']), r['summary'], items))
    planned = ''.join('<li><strong>%s.</strong> %s</li>' % (esc(p['title']), p['text']) for p in RELEASES['planned'])
    return '\n'.join(out), planned


PARTIALS = {
    'logo': lambda: logo_svg(40),
    'play_badge': lambda: play_badge('lg'),
    'play_badge_sm': lambda: play_badge('sm'),
    'status_line': status_line,
    'more_apps': lambda: more_apps(2),
    'more_apps_compact': lambda: more_apps(2, True),
    'feature_cards_home': lambda: feature_cards(limit=9),
    'gallery': gallery,
    'releases': lambda: releases()[0],
    'planned': lambda: releases()[1],
    'price_yearly': lambda: price_block()[0],
    'price_lifetime': lambda: price_block()[1],
    'price_note': lambda: price_block()[2],
    'official_policy': lambda: read(SRC / 'privacy' / 'official.html'),
    'policy_effective': lambda: esc(json.loads(read(SRC / 'privacy' / 'official.json'))['effective']),
    'policy_fetched': lambda: esc(json.loads(read(SRC / 'privacy' / 'official.json'))['fetched']),
}


def render_tokens(text, page_path):
    def rep(m):
        tok = m.group(1).strip()
        if tok.startswith('>'):
            name, _, arg = tok[1:].strip().partition(' ')
            if name == 'device':
                parts = arg.split()
                key = parts[0]
                opts = dict(p.split('=', 1) for p in parts[1:])
                return device(key, opts.get('kind'), opts.get('eager') == '1',
                              caption=opts.get('caption', '').replace('_', ' ') or None)
            if name == 'shot':
                return shot(arg.split()[0], 'plain-shot', '(min-width: 960px) 360px, 80vw')
            if name == 'icon':
                return icon(arg)
            if name == 'features':
                return feature_cards(group=arg, link=False)
            return PARTIALS[name]()
        if tok.startswith('cfg.'):
            return esc(str(cfg_get(tok[4:])))
        if tok == 'trialDays':
            return str(CFG['pricing']['trialDays'])
        if tok == 'offlineDays':
            return str(CFG['pricing']['yearlyOfflineDays'])
        raise SystemExit('%s: unknown token {{%s}}' % (page_path, tok))
    return re.sub(r'\{\{(.*?)\}\}', rep, text)


# ---------------------------------------------------------------- layout

CSS = '/assets/css/site.css'
JS = '/assets/js/site.js'


def nav_html(current):
    items = []
    for n in CFG['nav']:
        cur = ' aria-current="page"' if current.startswith(n['href']) else ''
        items.append('<li><a href="%s"%s>%s</a></li>' % (n['href'], cur, esc(n['label'])))
    return ''.join(items)


def footer_html():
    cols = []
    for c in CFG['footer']:
        links = ''.join('<li><a href="%s"%s>%s</a></li>' % (
            esc(l['href']), ' rel="noopener"' if l['href'].startswith('http') else '', esc(l['label']))
            for l in c['links'])
        cols.append('<div><h2 class="foot-h">%s</h2><ul>%s</ul></div>' % (esc(c['title']), links))
    apps = ''.join('<li><a href="%s" rel="noopener">%s</a></li>' % (esc(a['website']), esc(a['name']))
                   for a in CFG['moreApps'])
    cols.append('<div><h2 class="foot-h">More apps</h2><ul>%s</ul></div>' % apps)
    return ''.join(cols)


def breadcrumb_ld(crumbs):
    return {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'name': name, 'item': BASE + href}
            for i, (name, href) in enumerate(crumbs)
        ],
    }


def app_ld():
    a = CFG['app']
    ld = {
        '@context': 'https://schema.org',
        '@type': 'SoftwareApplication',
        'name': SITE['name'],
        'operatingSystem': 'Android 7.0 or later',
        'applicationCategory': 'ProductivityApplication',
        'softwareVersion': a['version'],
        'description': 'A flexible routine planner for Android that adapts when your day changes. Works offline, with no account and no ads.',
        'url': BASE + '/',
        'image': BASE + '/assets/img/routiflex-icon-512.png',
        'inLanguage': ['en', 'es', 'ar'],
        'author': {'@type': 'Organization', 'name': SITE['developer']},
        'publisher': {'@type': 'Organization', 'name': SITE['developer']},
    }
    p = CFG['pricing']
    if p['published']:
        ld['offers'] = [
            {'@type': 'Offer', 'name': 'Yearly', 'price': p['yearly'], 'priceCurrency': p['currency']},
            {'@type': 'Offer', 'name': 'Lifetime', 'price': p['lifetime'], 'priceCurrency': p['currency']},
        ]
    if CFG['download']['googlePlayLive']:
        ld['downloadUrl'] = CFG['download']['googlePlayUrl']
    return ld


def layout(meta, body, path):
    title = meta['title']
    full_title = title if meta.get('fullTitle') else '%s | %s' % (title, SITE['name'])
    desc = meta['description']
    canonical = BASE + path if path != '/404.html' else BASE + '/'
    og_img = BASE + meta.get('ogImage', '/assets/img/og-default.png')
    crumbs = [('Home', '/')] + [tuple(c) for c in meta.get('crumbs', [])]
    lds = []
    if meta.get('appSchema'):
        lds.append(app_ld())
    if len(crumbs) > 1:
        lds.append(breadcrumb_ld(crumbs))
    if meta.get('faqSchema'):
        lds.append(meta['faqSchema'])
    ld_html = ''.join('<script type="application/ld+json">%s</script>' % json.dumps(x, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') for x in lds)
    robots = '<meta name="robots" content="noindex">' if meta.get('noindex') else ''
    crumb_nav = ''
    if len(crumbs) > 1 and not meta.get('hideCrumbs'):
        parts = []
        for i, (name, href) in enumerate(crumbs):
            if i == len(crumbs) - 1:
                parts.append('<li><span aria-current="page">%s</span></li>' % esc(name))
            else:
                parts.append('<li><a href="%s">%s</a></li>' % (href, esc(name)))
        crumb_nav = '<nav class="crumbs wrap" aria-label="Breadcrumb"><ol>%s</ol></nav>' % ''.join(parts)
    v_css, v_js = asset_version(CSS), asset_version(JS)
    return '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{full_title}</title>
<meta name="description" content="{desc}">
{robots}<link rel="canonical" href="{canonical}">
<meta name="theme-color" content="#123F43">
<meta name="color-scheme" content="light">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/assets/img/routiflex-icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="/assets/fonts/inter-latin-var.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{css}?v={v_css}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Routiflex">
<meta property="og:title" content="{og_title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Routiflex: flexible routines for Android, offline and private.">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
{ld}
<script src="{js}?v={v_js}" defer></script>
</head>
<body class="{body_class}">
<a class="skip" href="#main">Skip to content</a>
<header class="site-head">
  <div class="wrap head-row">
    <a class="brand" href="/" aria-label="Routiflex home">{logo}<span>Routiflex</span></a>
    <button class="menu-btn" type="button" aria-expanded="false" aria-controls="site-nav"><span class="menu-open">{menu}</span><span class="menu-close">{close}</span><span class="menu-label">Menu</span></button>
    <nav class="site-nav" id="site-nav" aria-label="Main">
      <ul>{nav}</ul>
      <a class="btn btn-primary btn-sm nav-cta" href="/download/">{cta}</a>
    </nav>
  </div>
</header>
{crumbs}
<main id="main">
{body}
</main>
<footer class="site-foot">
  <div class="wrap">
    <div class="foot-top">
      <div class="foot-brand">
        <a class="brand" href="/" aria-label="Routiflex home">{logo}<span>Routiflex</span></a>
        <p>{tagline}</p>
        <p class="foot-small">Flexible routines for Android. Works offline, with no account and no ads.</p>
      </div>
      <div class="foot-cols">{footer}</div>
    </div>
    <div class="foot-bottom">
      <p>© {year} <span class="dev-name">Vantage Data Media</span>. Routiflex {version}. No cookies, no trackers, no analytics on this site.</p>
      <p><a href="mailto:{email}">{email}</a></p>
    </div>
  </div>
</footer>
</body>
</html>
'''.format(full_title=esc(full_title), desc=esc(desc), robots=robots, canonical=esc(canonical),
           css=CSS, js=JS, v_css=v_css, v_js=v_js, og_title=esc(meta.get('ogTitle', full_title)),
           og_img=esc(og_img), ld=ld_html, body_class=esc(meta.get('bodyClass', '')),
           logo=logo_svg(36), menu=icon('menu'), close=icon('close'), nav=nav_html(path),
           cta='Download' if CFG['download']['googlePlayLive'] else 'Coming soon',
           crumbs=crumb_nav, body=body, tagline=esc(SITE['tagline']), footer=footer_html(),
           year=SITE['copyrightYear'], version=esc(CFG['app']['version']), email=esc(SITE['supportEmail']))


# ---------------------------------------------------------------- guide

def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def add_heading_ids(body):
    seen = set()
    toc = []

    def rep(m):
        level, attrs, inner = m.group(1), m.group(2) or '', m.group(3)
        text = re.sub(r'<[^>]+>', '', inner)
        hid = re.search(r'id="([^"]+)"', attrs)
        hid = hid.group(1) if hid else slugify(text)
        while hid in seen:
            hid += '-2'
        seen.add(hid)
        if level == '2':
            toc.append((hid, text))
        if 'id=' in attrs:
            return m.group(0)
        return '<h%s id="%s"%s>%s</h%s>' % (level, hid, attrs, inner, level)
    body = re.sub(r'<h([23])(\s[^>]*)?>(.*?)</h\1>', rep, body, flags=re.S)
    return body, toc


def build_guide():
    pages = []
    for f in sorted((SRC / 'guide').glob('*.html')):
        meta, body = split_meta(read(f), f.name)
        meta['slug'] = re.sub(r'^\d+-', '', f.stem)
        meta['raw'] = body
        pages.append(meta)
    cats = []
    for p in pages:
        if p['category'] not in cats:
            cats.append(p['category'])
    index = []
    side = ['<nav class="guide-side" aria-label="User guide"><div class="guide-side-inner">'
            '<p class="guide-side-title"><a href="/guide/">User guide</a></p>']
    for c in cats:
        side.append('<p class="guide-cat">%s</p><ul>' % esc(c))
        for p in pages:
            if p['category'] == c:
                side.append('<li><a href="/guide/%s/" data-slug="%s">%s</a></li>' % (p['slug'], p['slug'], esc(p['title'])))
        side.append('</ul>')
    side.append('</div></nav>')
    side_html = ''.join(side)

    for i, p in enumerate(pages):
        body = render_tokens(p['raw'], '/guide/%s/' % p['slug'])
        body, toc = add_heading_ids(body)
        prev_p = pages[i - 1] if i > 0 else None
        next_p = pages[i + 1] if i + 1 < len(pages) else None
        pn = '<nav class="prev-next" aria-label="Previous and next guide pages">'
        pn += ('<a class="pn-prev" href="/guide/%s/"><small>Previous</small>%s</a>' % (prev_p['slug'], esc(prev_p['title']))
               if prev_p else '<span></span>')
        pn += ('<a class="pn-next" href="/guide/%s/"><small>Next</small>%s</a>' % (next_p['slug'], esc(next_p['title']))
               if next_p else '<span></span>')
        pn += '</nav>'
        toc_html = ''
        if len(toc) > 1:
            toc_html = ('<nav class="toc" aria-label="On this page"><p class="toc-title">On this page</p><ol>%s</ol></nav>'
                        % ''.join('<li><a href="#%s">%s</a></li>' % (h, esc(t)) for h, t in toc))
        side_cur = side_html.replace('data-slug="%s">' % p['slug'], 'data-slug="%s" aria-current="page">' % p['slug'])
        page = '''<div class="wrap guide-layout">
<details class="guide-mobile-nav"><summary>Guide contents</summary>{side}</details>
<div class="guide-side-col">{side}</div>
<article class="guide-article prose">
  <p class="eyebrow">{cat}</p>
  <h1>{title}</h1>
  <p class="lede">{summary}</p>
  {toc}
  {body}
  <p class="guide-help">Something not working as described? See <a href="/help/">Help and support</a> or email <a href="mailto:{email}">{email}</a>.</p>
  {pn}
</article>
</div>'''.format(side=side_cur, cat=esc(p['category']), title=esc(p['title']), summary=esc(p['summary']),
                 toc=toc_html, body=body, pn=pn, email=esc(SITE['supportEmail']))
        meta = {'title': p['title'] + ' – User guide', 'description': p['summary'],
                'crumbs': [['User guide', '/guide/'], [p['title'], '/guide/%s/' % p['slug']]],
                'bodyClass': 'page-guide'}
        write('guide/%s/index.html' % p['slug'], layout(meta, page, '/guide/%s/' % p['slug']))
        text = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', body))).strip()
        index.append({'t': p['title'], 'u': '/guide/%s/' % p['slug'], 'c': p['category'], 's': p['summary'],
                      'h': [t for _, t in toc], 'x': text[:6000]})

    # Guide home: search plus every page by category.
    cards = []
    for c in cats:
        lis = ''.join('<li><a href="/guide/%s/"><strong>%s</strong><span>%s</span></a></li>' % (
            p['slug'], esc(p['title']), esc(p['summary'])) for p in pages if p['category'] == c)
        cards.append('<section class="guide-group"><h2>%s</h2><ul class="guide-list">%s</ul></section>' % (esc(c), lis))
    home = '''<section class="page-hero is-compact"><div class="wrap">
<p class="eyebrow">User guide</p>
<h1>Everything Routiflex can do, step by step</h1>
<p class="lede">Short, practical pages for every feature in Routiflex {version}, with the exact names of the buttons you will see.</p>
<form class="guide-search" role="search" action="/guide/">
  <label for="guide-q">Search the guide</label>
  <div class="search-box">{search_icon}<input id="guide-q" type="search" placeholder="Try “alarm”, “backup” or “shift”" autocomplete="off" aria-describedby="guide-q-hint" aria-controls="guide-results"></div>
  <p id="guide-q-hint" class="hint">Results appear as you type. Search works in your browser; nothing is sent anywhere.</p>
</form>
<div id="guide-results" class="guide-results" aria-live="polite"></div>
</div></section>
<div class="wrap guide-home">{cards}</div>'''.format(version=esc(CFG['app']['version']), search_icon=icon('search'), cards=''.join(cards))
    meta = {'title': 'User guide', 'description': 'The complete Routiflex user guide: routines, Adjust time, the week planner, alarms, reminders, backups, privacy and more, step by step.',
            'crumbs': [['User guide', '/guide/']], 'bodyClass': 'page-guide-home'}
    write('guide/index.html', layout(meta, home, '/guide/'))
    write('assets/search-index.json', json.dumps(index, ensure_ascii=False, separators=(',', ':')))
    return pages


# ---------------------------------------------------------------- pages

def build_pages():
    paths = []
    for f in sorted((SRC / 'pages').glob('*.html')):
        meta, body = split_meta(read(f), f.name)
        path = meta['path']
        body = render_tokens(body, path)
        if meta.get('headingIds'):
            body, _ = add_heading_ids(body)
        out = 'index.html' if path == '/' else ('404.html' if path == '/404.html' else path.strip('/') + '/index.html')
        write(out, layout(meta, body, path))
        if not meta.get('noindex'):
            paths.append((path, meta.get('priority', '0.7')))
    return paths


def build_meta_files(paths, guide_pages):
    urls = list(paths) + [('/guide/%s/' % p['slug'], '0.5') for p in guide_pages]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for path, prio in urls:
        sm.append('  <url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>' % (BASE, path, TODAY, prio))
    sm.append('</urlset>')
    write('sitemap.xml', '\n'.join(sm) + '\n')
    write('robots.txt', 'User-agent: *\nAllow: /\nDisallow: /src/\nDisallow: /tools/\n\nSitemap: %s/sitemap.xml\n' % BASE)
    write('site.webmanifest', json.dumps({
        'name': 'Routiflex', 'short_name': 'Routiflex', 'start_url': '/', 'display': 'browser',
        'background_color': '#F7F5EF', 'theme_color': '#123F43',
        'icons': [{'src': '/assets/img/icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
                  {'src': '/assets/img/routiflex-icon-512.png', 'sizes': '512x512', 'type': 'image/png'}],
    }, indent=2) + '\n')


# ---------------------------------------------------------------- checks

def check_site():
    problems = []
    files = [ROOT / g for g in generated if g.endswith('.html')]
    ids_by_file = {}
    for f in files:
        ids_by_file[f] = set(re.findall(r'\sid="([^"]+)"', read(f)))
    for f in files:
        text = read(f)
        for attr, url in re.findall(r'\s(href|src)="([^"]+)"', text):
            if url.startswith(('http://', 'https://', 'mailto:', 'data:')):
                continue
            path, _, frag = url.partition('#')
            path = path.split('?')[0]
            if not path:
                target = f
            else:
                rel = path.lstrip('/')
                target = ROOT / rel
                if path.endswith('/') or target.is_dir():
                    target = target / 'index.html'
            if not target.exists():
                problems.append('%s: missing %s' % (f.relative_to(ROOT), url))
            elif frag and target.suffix == '.html' and frag not in ids_by_file.get(target, set(re.findall(r'\sid="([^"]+)"', read(target)))):
                problems.append('%s: missing anchor %s' % (f.relative_to(ROOT), url))
        for s in re.findall(r'srcset="([^"]+)"', text):
            for part in s.split(','):
                u = part.strip().split(' ')[0]
                if u.startswith('/') and not (ROOT / u.lstrip('/')).exists():
                    problems.append('%s: missing %s' % (f.relative_to(ROOT), u))
        # Vantage Data Media is never a link.
        for m in re.finditer(r'<a\b[^>]*>(?:(?!</a>).)*Vantage Data Media(?:(?!</a>).)*</a>', text, re.S):
            problems.append('%s: Vantage Data Media inside a link' % f.relative_to(ROOT))
        # The only allowed use of the domain is the contact address (1.4.7).
        if 'vantagedatamedia.com' in text.replace('apps@vantagedatamedia.com', ''):
            problems.append('%s: vantagedatamedia.com may appear only as apps@vantagedatamedia.com' % f.relative_to(ROOT))
    return problems


def main():
    old = set(json.loads(read(MANIFEST))) if MANIFEST.exists() else set()
    guide_pages = build_guide()
    paths = build_pages()
    build_meta_files(paths, guide_pages)
    for stale in old - set(generated):
        p = ROOT / stale
        if p.exists():
            p.unlink()
            print('removed stale', stale)
    MANIFEST.write_text(json.dumps(sorted(generated), indent=1) + '\n', encoding='utf-8')
    print('built %d files' % len(generated))
    if '--check' in sys.argv:
        problems = check_site()
        for p in problems:
            print('PROBLEM', p)
        if problems:
            sys.exit(1)
        print('check: every internal link, asset and anchor exists; Vantage Data Media is plain text')


if __name__ == '__main__':
    main()
