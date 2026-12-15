#!/usr/bin/env python3
"""Keeps /privacy/ consistent with the official Routiflex privacy policy.

The official policy is published at https://nze-jerry.github.io/routiflex-privacy/
and stays the authoritative text. This tool copies its <main> content, unchanged,
into src/privacy/official.html (with the fetch date and a SHA-256 of the copied
text), so the website's /privacy/ page shows exactly the published wording and
keeps its section anchors (#data, #delete, #contact and the rest).

    python tools/sync_privacy.py           fetch and update the copy
    python tools/sync_privacy.py --check   exit 1 if the published policy differs
                                           from the copy (run before every deploy)

Then run python tools/build.py. Never edit src/privacy/official.html by hand.
"""
import hashlib
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

URL = 'https://nze-jerry.github.io/routiflex-privacy/'
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'src' / 'privacy' / 'official.html'
META = ROOT / 'src' / 'privacy' / 'official.json'
REQUIRED_IDS = ['data', 'alerts', 'sharing', 'purchases', 'delete', 'children', 'website', 'contact']


def fetch():
    req = urllib.request.Request(URL, headers={'User-Agent': 'routiflex-website-sync'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8')


def extract(page):
    m = re.search(r'<main[^>]*>(.*?)</main>', page, re.S)
    if not m:
        raise SystemExit('No <main> in the published policy; check it by hand.')
    body = m.group(1).strip()
    if re.search(r'<script|<iframe|<form|on\w+=', body, re.I):
        raise SystemExit('The published policy contains scripts or forms; check it by hand.')
    eff = re.search(r'Effective\s+([0-9]{1,2}\s+\w+\s+[0-9]{4})', page)
    missing = [i for i in REQUIRED_IDS if 'id="%s"' % i not in body]
    if missing:
        raise SystemExit('Section anchors missing from the published policy: %s' % ', '.join(missing))
    return body, (eff.group(1) if eff else '')


def main():
    body, effective = extract(fetch())
    digest = hashlib.sha256(body.encode('utf-8')).hexdigest()
    if '--check' in sys.argv:
        old = json.loads(META.read_text(encoding='utf-8')) if META.exists() else {}
        if old.get('sha256') != digest:
            print('DIFFERENT: the published policy changed. Run python tools/sync_privacy.py, then build.')
            sys.exit(1)
        print('same: /privacy/ matches the published policy (effective %s)' % effective)
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(body + '\n', encoding='utf-8', newline='\n')
    META.write_text(json.dumps({'source': URL, 'fetched': date.today().isoformat(),
                                'effective': effective, 'sha256': digest}, indent=2) + '\n',
                    encoding='utf-8', newline='\n')
    print('copied the policy (effective %s), sha256 %s' % (effective, digest[:16]))


if __name__ == '__main__':
    main()
