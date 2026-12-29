#!/usr/bin/env python3
"""Generate content-addressed responsive WebP variants for the two homepages.

Run from the repository root:
    python tools/build_home_responsive.py

Idempotent: reuses unchanged variants, refreshes assets/responsive/manifest.json,
prunes stale generated files, and injects srcset/sizes/width/height/loading into
index.html and en/index.html. Originals are never modified; lightbox data-image
links continue to point at the full-resolution files.
"""
import hashlib
import html
import io
import json
import posixpath
import re
from html.parser import HTMLParser
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'responsive'
PAGES = ('index.html', 'en/index.html')
WIDTHS = (96, 160, 240, 320, 480, 640, 800, 960, 1200, 1440, 1600)
QUALITY = 80
METHOD = 6

# sizes expressions based on measured rendered widths at 1440px and 390px
SIZES = {
    'hero-portrait': '(max-width: 620px) 106px, 150px',
    'magazine-brand': '(max-width: 620px) 51px, 64px',
    'issue-cover': '(max-width: 620px) 44vw, 205px',
    'book-small': '(max-width: 620px) 82px, 108px',
    'book-zoom': '(max-width: 620px) 44vw, 259px',
    'calendar-cover': '(max-width: 620px) 90vw, 615px',
    'merch-gallery': '(max-width: 620px) 30vw, 357px',
    'object-grid': '(max-width: 620px) 44vw, 264px',
    'journey-slides': '(max-width: 620px) 90vw, 900px',
    'qr': '140px',
}
CONTEXT_ORDER = (
    'hero-portrait', 'magazine-brand', 'issue-cover', 'book-small', 'book-zoom',
    'calendar-cover', 'merch-gallery', 'object-grid', 'journey-slides', 'qr',
)
DEFAULT_SIZES = '(max-width: 620px) 44vw, 259px'
VOID = frozenset(('img', 'br', 'meta', 'link', 'input', 'source', 'hr', 'area',
                  'base', 'col', 'embed', 'param', 'track', 'wbr'))


def norm(page, src):
    """Resolve a page-relative src to a root-relative POSIX key."""
    if not src or re.match(r'^(https?:)?//|data:', src):
        return ''
    src = src.split('?', 1)[0].split('#', 1)[0]
    base = '/' + posixpath.dirname(page)
    return posixpath.normpath(posixpath.join(base, src))


def local_path(key):
    return ROOT / key.lstrip('/')


def stem_for(data):
    return 'h-' + hashlib.md5(data).hexdigest()[:12]


def eval_sizes(expr, vw):
    total = 0.0
    for part in expr.split(','):
        part = part.strip()
        m = re.match(r'\(max-width:\s*(\d+)px\)\s*([\d.]+)(vw|px)', part)
        if m:
            if vw <= int(m.group(1)):
                return float(m.group(2)) * (vw / 100 if m.group(3) == 'vw' else 1)
            continue
        m = re.match(r'([\d.]+)(vw|px)', part)
        if m:
            return float(m.group(1)) * (vw / 100 if m.group(2) == 'vw' else 1)
    return total or 259.0


def widths_for_sizes(expressions):
    """Cover 390px @1-3x and 1440px @1-2x with the smallest fitting ladder widths."""
    targets = set()
    for expr in expressions:
        for vw, dprs in ((390, (1, 2, 3)), (1440, (1, 2))):
            css = eval_sizes(expr, vw)
            for dpr in dprs:
                targets.add(css * dpr)
    widths = set()
    for t in targets:
        for w in WIDTHS:
            if w >= t - 1:
                widths.add(w)
                break
    return sorted(widths)


class TagRewriter(HTMLParser):
    """Collect img tag spans together with their ancestor context."""
    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.text = text
        self.stack = []
        self.spans = []
        self._lines = None

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == 'img':
            line, col = self.getpos()
            pos = self._offset(line, col)
            end = self.text.find('>', pos)
            if end != -1:
                self.spans.append((pos, end + 1, tuple(s for s in self.stack), d))
        if tag not in VOID:
            label = d.get('id') or d.get('class') or tag
            self.stack.append((tag, label))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def _offset(self, line, col):
        if self._lines is None:
            self._lines = self.text.splitlines(keepends=True)
        return sum(len(p) for p in self._lines[:line - 1]) + col


def sizes_for_context(stack, attrs, page='index.html'):
    joined = '/'.join((s[1] if isinstance(s, tuple) else str(s)) for s in stack)
    cls = attrs.get('class') or ''
    if 'hero-portrait' in joined or 'hero-portrait' in cls:
        return SIZES['hero-portrait']
    if 'magazine-brand' in joined:
        return SIZES['magazine-brand']
    if 'issue-cover' in joined:
        return SIZES['issue-cover']
    if 'book-cover' in cls or 'museum-resource' in cls:
        return SIZES['book-small']
    if 'book-zoom' in cls:
        return SIZES['book-zoom']
    if 'calendar-cover-link' in joined:
        return SIZES['calendar-cover']
    if 'merch-gallery' in joined:
        return SIZES['merch-gallery']
    if 'object-grid' in joined:
        return SIZES['object-grid']
    if 'journey-slides' in joined:
        return SIZES['journey-slides']
    if 'qr-grid' in joined:
        return SIZES['qr']
    if 'film-poster' in cls or 'film-poster' in joined:
        # Poster is height-constrained, so compute its actual displayed width from aspect ratio.
        try:
            with Image.open(local_path(norm(page, attrs.get('src') or ''))) as im:
                ratio = im.width / im.height
        except Exception:
            ratio = 1.0
        desktop = min(220 * ratio, 392)
        mobile = min(245 * ratio, 354)
        return f'(max-width: 760px) {round(mobile)}px, {round(desktop)}px'
    return DEFAULT_SIZES


def srcset_for(item, prefix=''):
    return ', '.join(f'{prefix}assets/responsive/{v["file"]} {v["w"]}w'
                     for v in item['variants'] if v['w'] <= item['w'])


def collect_sources():
    sizes_by_key = {}
    for page in PAGES:
        text = (ROOT / page).read_text(encoding='utf-8')
        parser = TagRewriter(text)
        parser.feed(text)
        for start, end, stack, attrs in parser.spans:
            src = attrs.get('src') or attrs.get('data-src') or ''
            key = norm(page, src)
            if not key or not local_path(key).is_file():
                continue
            sizes_by_key.setdefault(key, set()).add(sizes_for_context(stack, attrs, page))
    return {k: v for k, v in sorted(sizes_by_key.items()) if v}


def build_variants(sizes_by_key):
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {'version': 1, 'quality': QUALITY, 'items': {}}
    created = 0
    for key, expressions in sizes_by_key.items():
        src = local_path(key)
        data = src.read_bytes()
        try:
            with Image.open(io.BytesIO(data)) as raw:
                im = ImageOps.exif_transpose(raw)
                im.load()
        except Exception as exc:
            print('skip', key, exc)
            continue
        if im.mode == 'P':
            im = im.convert('RGBA') if 'transparency' in im.info else im.convert('RGB')
        elif im.mode not in ('RGB', 'RGBA'):
            im = im.convert('RGB')
        w0, h0 = im.size
        stem = stem_for(data)
        widths = [w for w in widths_for_sizes(expressions) if w <= w0]
        if not widths:
            widths = [w0]
        variants = []
        for w in widths:
            h = max(1, round(h0 * w / w0))
            name = f'{stem}-{w}w.webp'
            dest = OUT / name
            resized = im if w == w0 else im.resize((w, h), Image.LANCZOS)
            buf = io.BytesIO()
            resized.save(buf, 'WEBP', quality=QUALITY, method=METHOD)
            out = buf.getvalue()
            if not dest.exists() or dest.read_bytes() != out:
                dest.write_bytes(out)
                created += 1
            variants.append({'w': w, 'h': h, 'file': name, 'bytes': len(out)})
        manifest['items'][key] = {'w': w0, 'h': h0, 'variants': variants}
    active = {v['file'] for item in manifest['items'].values() for v in item['variants']}
    pruned = 0
    for stale in OUT.glob('h-*.webp'):
        if stale.name not in active:
            stale.unlink()
            pruned += 1
    (OUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    print(f'variants_created={created} pruned={pruned} variant_bytes={sum(v["bytes"] for i in manifest["items"].values() for v in i["variants"]) // 1024} KB')
    return manifest


def set_attr(raw, name, value):
    if re.search(rf'\s+{name}="[^"]*"', raw):
        return re.sub(rf'\s+{name}="[^"]*"', f' {name}="{html.escape(value, quote=True)}"', raw, count=1)
    close = '/>' if raw.rstrip().endswith('/>') else '>'
    idx = raw.rfind(close)
    return raw[:idx] + f' {name}="{html.escape(value, quote=True)}"' + raw[idx:]


def rewrite_html(page, manifest):
    path = ROOT / page
    text = path.read_text(encoding='utf-8')
    parser = TagRewriter(text)
    parser.feed(text)
    prefix = '../' if page.startswith('en/') else ''
    replacements = []
    for start, end, stack, attrs in parser.spans:
        src = attrs.get('src') or attrs.get('data-src') or ''
        key = norm(page, src)
        item = manifest['items'].get(key)
        if not item:
            continue
        sizes = sizes_for_context(stack, attrs, page)
        new_tag = set_attr(text[start:end], 'srcset', srcset_for(item, prefix))
        new_tag = set_attr(new_tag, 'sizes', sizes)
        if 'width' not in attrs or 'height' not in attrs:
            new_tag = set_attr(new_tag, 'width', str(item['w']))
            new_tag = set_attr(new_tag, 'height', str(item['h']))
        if 'loading' not in attrs and 'fetchpriority' not in attrs:
            new_tag = set_attr(new_tag, 'loading', 'lazy')
        if 'decoding' not in attrs:
            new_tag = set_attr(new_tag, 'decoding', 'async')
        replacements.append((start, end, new_tag))
    for start, end, new_tag in reversed(replacements):
        text = text[:start] + new_tag + text[end:]
    path.write_text(text, encoding='utf-8', newline='\n')
    return len(replacements)


def main():
    sizes_by_key = collect_sources()
    manifest = build_variants(sizes_by_key)
    n_zh = rewrite_html('index.html', manifest)
    n_en = rewrite_html('en/index.html', manifest)
    print(f'sources={len(sizes_by_key)} html_tags: zh={n_zh}, en={n_en}')


if __name__ == '__main__':
    main()
