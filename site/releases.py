#!/usr/bin/env python3
"""The notes of all releases in one small text file, for the game's window "What's new".

    python site/releases.py <out file> [--latest <release.json>] [--from <releases.json>]

Run by .github/workflows/pages.yml when the site is published; the site is published anew when a
release is. So the game reads one static file of the site (https://kr2uhd.space/data/releases.txt),
however many releases there are, and never asks GitHub's API (60 questions an hour from an address).

The file, UTF-8:

    siyanie-releases 1
    # <version> | <date>
    ## <heading>
    - <point>
    <a line of plain text>

The newest release comes first. The Markdown of the notes is brought to these four kinds of lines here,
and the characters the game's fonts do not have are replaced: both can be changed without a new game.
The first public release is left out: the game tells of it itself (UHD\\whatsnew.txt).

--latest writes the version and the date of the newest release, {"version": "0.1.12", "date":
"2026-12-13"}: the site's page shows them (data/release.json), so it asks GitHub nothing either.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request

REPO = os.environ.get('GITHUB_REPOSITORY', 'LucasNova/kr2uhd')
FIRST = (0, 1, 0)      # told by the game itself
MARK = 'siyanie-releases 1'

# what the game's fonts have (data\\Font\\Verdana_08_1.aft, ranger_6.aft)
GLYPHS = set(' 0123456789(){}[]<>-+*/\\=.,!#%^&\'":;~?_@$|'
             'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
             'АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя')
REPLACE = {'«': '"', '»': '"', '“': '"', '”': '"', '„': '"', '’': "'", '‘': "'", '`': "'",
           '—': '-', '–': '-', '−': '-', '‑': '-', '×': 'x', '→': '->', '←': '<-', '≈': '~', '…': '...',
           '•': '-', '·': '-', '№': 'N', '≤': '<=', '≥': '>=', '°': ' град.', ' ': ' ', ' ': ' ', '\t': ' '}


def plain(text: str) -> str:
    """A line of Markdown without its marks, in the characters of the game's fonts."""
    text = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', text)                 # pictures
    text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)             # links: their text
    parts = re.split(r'`([^`]*)`', text)                             # code: its marks inside are kept
    for i in range(0, len(parts), 2):
        part = re.sub(r'</?[A-Za-z][^>]*>', '', parts[i])
        part = re.sub(r'\*\*|__|~~', '', part)
        part = re.sub(r'(?<!\w)[*_](?=\S)|(?<=\S)[*_](?!\w)', '', part)
        parts[i] = re.sub(r'\\([\\`*_{}\[\]()#+.!~-])', r'\1', part)
    text = ''.join(parts)
    text = ''.join(REPLACE.get(c, c) for c in text)
    text = ''.join(c for c in text if c in GLYPHS)
    text = text.replace(' | ', ' / ')
    text = re.sub(r'<(?![ =\d-])', '', text)                         # '<' and a letter begin a mark of the game's own
    return re.sub(r' {2,}', ' ', text).strip()


def convert(body: str) -> list:
    """The lines of a release's notes for the game."""
    body = re.sub(r'<!--.*?-->', '', (body or '').replace('\r', ''), flags=re.S)
    out = []
    for raw in body.split('\n'):
        line = raw.strip()
        if re.match(r'(\*\*)?Full Changelog', line) or re.match(r'([-*_] ?){3,}$', line) or line.startswith('```'):
            continue
        bullet = re.match(r'[-*+]\s+(.*)', line)
        heading = re.match(r'#{1,6}\s+(.*?)\s*#*$', line) or re.match(r'\*\*([^*]+)\*\*\s*:?$', line) \
            or re.match(r'([^.:!?]{1,40}):$', line)
        if bullet:
            text, sign = plain(bullet.group(1)), '- '
        elif heading:
            text, sign = plain(heading.group(1)).rstrip(': '), '## '
        else:
            text, sign = plain(line), ''
            text = text.lstrip('#- ') if text[:1] in '#-' else text  # (not to be read as another kind)
        if text:
            out.append(sign + text)
    return out


def version_of(tag: str):
    m = re.match(r'v?(\d+(?:\.\d+)*)$', tag or '')
    return tuple(int(p) for p in m.group(1).split('.')) if m else None


def build(releases: list) -> str:
    known = []
    for r in releases:
        version = version_of(r.get('tag_name'))
        if version is None or version <= FIRST or r.get('draft') or r.get('prerelease'):
            continue
        known.append((version, (r.get('published_at') or '')[:10], convert(r.get('body'))))
    known.sort(key=lambda k: k[0], reverse=True)
    lines = [MARK]
    for version, date, notes in known:
        lines.append(f'# {".".join(map(str, version))} | {date}')
        lines.extend(notes)
    return '\n'.join(lines) + '\n'


def latest(releases: list):
    """The newest published release: its version and date, or None."""
    known = [(version_of(r.get('tag_name')), (r.get('published_at') or '')[:10]) for r in releases
             if not r.get('draft') and not r.get('prerelease')]
    known = [k for k in known if k[0] is not None]
    if not known:
        return None
    version, date = max(known)
    return {'version': '.'.join(map(str, version)), 'date': date}


def fetch() -> list:
    releases, page = [], 1
    while True:
        request = urllib.request.Request(f'https://api.github.com/repos/{REPO}/releases?per_page=100&page={page}',
                                         headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'site-build'})
        if os.environ.get('GITHUB_TOKEN'):
            request.add_header('Authorization', 'Bearer ' + os.environ['GITHUB_TOKEN'])
        with urllib.request.urlopen(request, timeout=30) as answer:
            part = json.load(answer)
        releases += part
        if len(part) < 100:
            return releases
        page += 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('out')
    parser.add_argument('--latest', help='where to write the newest release\'s version and date (JSON)')
    parser.add_argument('--from', dest='source', help='a saved answer of the API instead of asking it')
    args = parser.parse_args()
    if args.source:
        with open(args.source, encoding='utf-8') as f:
            releases = json.load(f)
    else:
        releases = fetch()
    text = build(releases)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    print(f'{args.out}: {text.count(chr(10) + "# ")} releases, {len(text.encode("utf-8"))} bytes')
    last = latest(releases)
    if args.latest and last:
        with open(args.latest, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(last, f)
        print(f'{args.latest}: {last["version"]} of {last["date"]}')


if __name__ == '__main__':
    sys.exit(main())
