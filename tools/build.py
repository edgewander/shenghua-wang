#!/usr/bin/env python3
"""Generate the bilingual static site from shared data and templates.

Source of truth: data/site.json + tools/templates/
Run from the repository root: python tools/build.py
"""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, "tools", "templates")
DATA = json.load(open(os.path.join(ROOT, "data", "site.json"), encoding="utf-8"))
DOMAIN = DATA["site"]["domain"]
VERSION = "?v=20261227-materials2"
UI = DATA["ui"]
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"]


def e(value):
    return html.escape(str(value or ""), quote=True)


def rel(target, out_path):
    start = os.path.dirname(out_path) or "."
    return os.path.relpath(target, start=start).replace("\\", "/")


def write(out_path, text):
    full = os.path.join(ROOT, out_path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def lang_switch(zh_path, en_path, out_path, lang):
    zh_href = rel(zh_path, out_path)
    en_href = rel(en_path, out_path)
    return (
        '<div class="language" aria-label="Language">'
        f'<a href="{e(zh_href)}" hreflang="zh-CN" lang="zh-CN" aria-current="{"true" if lang == "zh" else "false"}">中</a>'
        f'<a href="{e(en_href)}" hreflang="en" lang="en" aria-current="{"true" if lang == "en" else "false"}">EN</a>'
        "</div>"
    )


def page_url(path):
    return f"{DOMAIN}/{path}" if path else f"{DOMAIN}/"


def hreflang_links(zh_path, en_path):
    return "\n".join([
        f'<link rel="alternate" hreflang="zh-CN" href="{page_url(zh_path)}">',
        f'<link rel="alternate" hreflang="en" href="{page_url(en_path)}">',
        f'<link rel="alternate" hreflang="x-default" href="{page_url(zh_path)}">',
    ])


def head_meta(*, title, desc, canonical, zh_path, en_path, image=None,
              image_alt=None, image_size=None, og_type="website", ld=None, lang="zh"):
    # Compute asset prefix from the canonical path instead of guessing.
    depth = canonical.count("/")
    asset_prefix = "../" * depth
    canonical_url = page_url(canonical)
    locale = "zh_CN" if lang == "zh" else "en_US"
    parts = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta name="theme-color" content="#eae8df">',
        f"<title>{e(title)}</title>",
        f'<meta name="description" content="{e(desc)}">',
        f'<link rel="canonical" href="{canonical_url}">',
        hreflang_links(zh_path, en_path),
        '<meta name="robots" content="index, follow, max-image-preview:large">',
        f'<link rel="icon" href="{asset_prefix}assets/favicon.png" type="image/png" sizes="64x64">',
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:locale" content="{locale}">',
        '<meta property="og:site_name" content="王胜华 | Shenghua Wang">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:url" content="{canonical_url}">',
    ]
    if image:
        img_url = image if image.startswith("http") else f"{DOMAIN}/{image}"
        parts.append(f'<meta property="og:image" content="{img_url}">')
        if image_alt:
            parts.append(f'<meta property="og:image:alt" content="{e(image_alt)}">')
        if image_size:
            parts.append(f'<meta property="og:image:width" content="{image_size[0]}">')
            parts.append(f'<meta property="og:image:height" content="{image_size[1]}">')
    parts += [
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{e(title)}">',
        f'<meta name="twitter:description" content="{e(desc)}">',
    ]
    if image:
        img_url = image if image.startswith("http") else f"{DOMAIN}/{image}"
        parts.append(f'<meta name="twitter:image" content="{img_url}">')
    if ld:
        parts.append('<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False, separators=(",", ":")) + "</script>")
    parts.append(f'<link rel="stylesheet" href="{asset_prefix}style.css{VERSION}">')
    parts.append(f'<script src="{asset_prefix}site.js{VERSION}" defer></script>')
    return "\n".join(parts)


def masthead(out_path, zh_path, en_path, lang, links):
    """Shared masthead for detail pages. `links` is a list of (zh_label, en_label, target_rel_to_root)."""
    home = rel("index.html", out_path)
    nav = "".join(
        f'<a href="{e(rel(target, out_path))}"{" " + ("data-en=" + json.dumps(en_label, ensure_ascii=False) if lang == "zh" else "")}>'
        f'{e(zh_label) if lang == "zh" else e(en_label)}</a>'
        for zh_label, en_label, target in links
    )
    wordmark = (
        '<a class="wordmark" href="' + e(home) + '"><b>王胜华</b><span>SHENGHUA WANG</span></a>'
        if lang == "zh"
        else '<a class="wordmark" href="' + e(home) + '"><b>Shenghua Wang</b><span>FILMS · ART</span></a>'
    )
    return (
        '<header class="masthead">' + wordmark +
        f'<nav aria-label="{"网站导航" if lang == "zh" else "Site navigation"}">' + nav + "</nav>" +
        lang_switch(zh_path, en_path, out_path, lang) + "</header>"
    )


def footer(out_path, lang):
    home = rel("index.html", out_path)
    label = "返回首页" if lang == "zh" else "Back to home"
    return f'<footer class="wrap"><span>© 王胜华 · SHENGHUA WANG</span><a href="{e(home)}">{label}</a></footer>'


def lightbox():
    return (
        '<dialog id="lightbox"><button class="close" type="button" aria-label="关闭 / Close">×</button>'
        '<img alt=""><p></p><div class="lightbox-nav" hidden>'
        '<button type="button" class="prev" aria-label="上一张 / Previous">‹</button>'
        '<span class="lightbox-counter" aria-live="polite"></span>'
        '<button type="button" class="next" aria-label="下一张 / Next">›</button>'
        "</div></dialog>"
    )


def split_bilingual(text):
    """Split '中文 / English' captions into the English half."""
    if not text:
        return ""
    return text.split(" / ", 1)[-1].strip() if " / " in text else text


# ---------------------------------------------------------------------------
# Home page shared blocks (Chinese source, expanded to English statically)
# ---------------------------------------------------------------------------
def home_film_catalog():
    out = []
    for f in DATA["films"]:
        title_zh, title_en = f["titleZh"], f["titleEn"]
        orig = f["originalTitle"]
        detail = f"films/{f['slug']}.html"
        syn_zh = "".join(f'<p data-en="{e(en)}">{e(zh)}</p>' for zh, en in zip(f["synopsisZh"], f["synopsisEn"]))
        if f["poster"]:
            poster = (
                f'<button class="zoom film-poster" type="button" data-image="{e(f["poster"])}" '
                f'data-caption="{e(title_zh + " / " + title_en)}">'
                f'<img src="{e(f["poster"])}" loading="lazy" alt="{e(f["posterAltZh"])}" '
                f'data-alt-en="{e(f["posterAltEn"])}" width="{f["posterWidth"]}" height="{f["posterHeight"]}" decoding="async"></button>'
            )
        else:
            poster = (
                f'<div class="film-poster-pending"><span>{e(title_zh)}</span><i>{e(title_en)}</i>'
                '<small data-en="Poster to be added">海报待补</small></div>'
            )
        credit = ""
        if f["creditZh"]:
            credit = f'<p class="film-credit" data-en="{e(f["creditEn"])}">{e(f["creditZh"])}</p>'
        out.append(
            '<article class="film-entry">'
            f'<div class="film-poster-wrap">{poster}</div>'
            '<div class="film-description">'
            f'<h3 data-en="{e(title_en)}">{e(title_zh)}</h3>'
            f'<p class="film-original-title" data-en="{e(title_zh)}">{e(orig)}</p>'
            f'<div class="film-meta"><span data-en="Documentary">纪录片</span><span>{e(f["year"])}</span>'
            f'<span data-en="{e(f["durationEn"])}">{e(f["durationZh"])}</span></div>'
            f'{credit}'
            f'<div class="film-synopsis">{syn_zh}</div>'
            f'<a class="text-link film-detail-link" href="{detail}" data-en="Film profile">影片档案</a>'
            "</div></article>"
        )
    return '<div class="film-catalog">\n      ' + "\n      ".join(out) + "\n    </div>"


def home_issue_grid():
    out = []
    for issue in DATA["issues"]:
        n = issue["number"]
        path = f"magazine-{n:02d}.html"
        label_zh, label_en = issue["labelZh"], issue["labelEn"]
        cap_zh = f"{label_zh} · 阅读" if issue["pdf"] else label_zh
        cap_en = f"{label_en} · Read" if issue["pdf"] else label_en
        out.append(
            '<figure class="issue-card">'
            f'<a class="issue-cover issue-link" href="{path}">'
            f'<img src="{e(issue["cover"])}" alt="《狱望》{e(label_zh)}封面" '
            f'data-alt-en="Prison Art, {e(label_en)}, cover" loading="lazy" '
            f'width="{issue["coverWidth"]}" height="{issue["coverHeight"]}" decoding="async"></a>'
            f'<figcaption><a href="{path}" data-en="{e(cap_en)}">{e(cap_zh)}</a>'
            + (f'<time>{e(issue["date"])}</time>' if issue["date"] else "")
            + "</figcaption></figure>"
        )
    out.append(
        '<figure class="issue-card issue-pending"><div class="issue-placeholder">'
        '<span data-en="Prison Art">狱望</span><strong>Ⅹ</strong>'
        '<span data-en="To be continued">未完待续</span></div>'
        '<figcaption><span data-en="Issue X">第十期</span></figcaption></figure>'
    )
    return '<div class="magazine-grid">\n      ' + "\n      ".join(out) + "\n    </div>"


def home_wip():
    ui = UI
    items = []
    for idx, item in enumerate(DATA["wip"], 1):
        en_title = item["titleEn"]
        title_html = f'<h3>{e(item["titleZh"])}' + (f'<small>{e(en_title)}</small>' if en_title and en_title != item["titleZh"] else "") + "</h3>"
        if item["descZh"]:
            desc = f'<p data-en="{e(item["descEn"])}">{e(item["descZh"])}</p>'
        else:
            desc = f'<p class="wip-pending" data-en="{e(ui["detailsToFollow"][1])}">{e(ui["detailsToFollow"][0])}</p>'
        link = f'<a class="text-link" href="{e(item["url"])}" target="_blank" rel="noopener" data-en="{e(ui["visitWebsite"][1])}">{e(ui["visitWebsite"][0])}</a>' if item["url"] else ""
        items.append(f'<article class="wip-item"><span class="wip-index">{idx:02d}</span>{title_html}{desc}{link}</article>')
    return (
        '<section class="wip" id="wip"><div class="wrap section-inner">'
        f'<div class="section-title"><h2 data-en="{e(ui["wipTitle"][1])}">{e(ui["wipTitle"][0])}</h2></div>'
        f'<p class="wip-note" data-en="{e(ui["wipNote"][1])}">{e(ui["wipNote"][0])}</p>'
        '<div class="wip-list">' + "".join(items) + "</div></div></section>"
    )


def home_project_grid():
    projects = [
        ("狱望", "Prison Art", "监狱、人文与艺术。", "Prisons, art and humanity.", "https://prison-art.cn/"),
        ("游荡者日历", "Wander Calendar", "世界各地的节日与人文活动。", "Festivals and cultural events around the world.", "https://wander.prison-art.cn/"),
        ("地球之声", "Earth Voice", "将实时气候数据转化为生成音乐。", "Real-time climate data sonification and generative music.", "https://edgewander.github.io/earth-voice/"),
    ]
    cards = "".join(
        f'<article><h3 data-en="{e(en)}">{e(zh)}</h3>'
        f'<p data-en="{e(en_d)}">{e(zh_d)}</p>'
        f'<a class="text-link" href="{e(url)}" target="_blank" rel="noopener" data-en="Visit the website">访问网站</a></article>'
        for zh, en, zh_d, en_d, url in projects
    )
    return '<div class="project-grid">' + cards + "</div>"


# ---------------------------------------------------------------------------
# English expansion of a Chinese source page
# ---------------------------------------------------------------------------
def expand_english(text, out_path):
    # Replace text node of elements carrying data-en, then drop the attribute.
    def repl_en(m):
        tag, attrs, en_text = m.group(1), m.group(2), html.unescape(m.group(3))
        attrs = re.sub(r'\s*data-en="[^"]*"', "", attrs)
        return f"<{tag}{attrs}>{en_text}"

    text = re.sub(r'<([a-zA-Z][\w-]*)([^>]*\bdata-en="([^"]*)"[^>]*)>([^<]*)', repl_en, text)
    # Alt text: replace the existing alt attribute and drop the data-alt-en hint
    def repl_alt_tag(m):
        tag = m.group(0)
        en_alt = html.unescape(re.search(r'\bdata-alt-en="([^"]*)"', tag).group(1))
        tag = re.sub(r'\balt="[^"]*"', f'alt="{e(en_alt)}"', tag)
        return re.sub(r'\s*data-alt-en="[^"]*"', "", tag)
    text = re.sub(r'<img\b[^>]*data-alt-en="[^"]*"[^>]*>', repl_alt_tag, text)
    text = text.replace('aria-label="网站导航"', 'aria-label="Site navigation"')
    # Captions / aria labels containing "中文 / English"
    text = re.sub(r'(data-caption|aria-label)="([^"]* / [^"]*)"', lambda m: f'{m.group(1)}="{e(split_bilingual(m.group(2)))}"', text)
    # Remove bilingual English subtitle spans that are now redundant
    text = re.sub(r'<span lang="en"[^>]*>.*?</span>', "", text, flags=re.S)
    # Homepage hero title has no data-en
    text = text.replace("<h1>王胜华</h1>", "<h1>Shenghua Wang</h1>")
    text = text.replace("<h1>王胜华<span lang=\"en\">Shenghua <br>Wang</span></h1>", "<h1>Shenghua Wang</h1>")
    for cn, en in [
        ('alt="狱望"', 'alt="Prison Art"'),
        ('alt="世界监狱博物馆巡礼封面"', 'alt="A Journey Through the World’s Prison Museums cover"'),
        ('aria-label="T恤系列"', 'aria-label="T-shirts"'),
        ('aria-label="手机壳系列"', 'aria-label="Phone cases"'),
        ('aria-label="米尔班克监狱 · 日常器物"', 'aria-label="Millbank Prison — everyday objects"'),
    ]:
        text = text.replace(cn, en)
    return text


def rewrite_asset_paths(text, out_path):
    prefix = "../" * (out_path.count("/"))
    if not prefix:
        return text
    def repl(m):
        attr, path = m.group(1), m.group(2)
        if path.startswith(("http://", "https://", "#", "mailto:", "tel:", "/", "data:")):
            return m.group(0)
        return f'{attr}="{prefix}{path}"'
    return re.sub(r'\b(src|href|data-image)="([^"]+)"', repl, text)


def patch_home_head(text, out_path, lang, title, desc, image, image_alt, image_size, ld):
    canonical = "" if lang == "zh" else "en/"
    meta = head_meta(
        title=title, desc=desc, canonical=canonical,
        zh_path="", en_path="en/",
        image=image, image_alt=image_alt, image_size=image_size,
        og_type="profile" if lang == "zh" else "website", ld=ld, lang=lang,
    )
    text = re.sub(r"<title>.*?</title>", "", text, count=1, flags=re.S)
    text = re.sub(r'<meta name="description" content="[^"]*">', "", text, count=1)
    text = re.sub(r'<link rel="canonical" href="[^"]*">', "", text, count=1)
    text = re.sub(r"<!-- HREFLANG -->\n?", "", text)
    text = re.sub(r'<meta name="robots" content="[^"]*">', "", text, count=1)
    text = re.sub(r'<link rel="icon" [^>]*>', "", text, count=1)
    text = re.sub(r'<meta property="og:[^"]*" content="[^"]*">', "", text)
    text = re.sub(r'<meta name="twitter:[^"]*" content="[^"]*">', "", text)
    text = re.sub(r'<script type="application/ld\+json">.*?</script>', "", text, count=1, flags=re.S)
    text = re.sub(r'<link rel="stylesheet" href="[^"]*">', "", text, count=1)
    text = re.sub(r'<script src="[^"]*" defer></script>', "", text)
    # Insert shared head after viewport/theme-color
    marker = '<meta name="theme-color" content="#eae8df">'
    assert text.count(marker) == 1
    text = text.replace(marker, marker + "\n" + meta)
    return text


# ---------------------------------------------------------------------------
# Film detail pages
# ---------------------------------------------------------------------------
def render_film_page(film, lang):
    zh = lang == "zh"
    out_path = ("" if zh else "en/") + f"films/{film['slug']}.html"
    zh_path = f"films/{film['slug']}.html"
    en_path = f"en/films/{film['slug']}.html"
    prefix = "../" * (out_path.count("/"))
    title = f"《{film['titleZh']}》｜王胜华 Shenghua Wang" if zh else f"{film['titleEn']} | Shenghua Wang"
    desc = " ".join(film["synopsisZh"])[:150] if zh else " ".join(film["synopsisEn"])[:160]
    image = film["poster"]
    image_alt = film["posterAltZh"] if zh else film["posterAltEn"]
    poster_size = (film["posterWidth"], film["posterHeight"]) if film["posterWidth"] else None
    idx = next(i for i, f in enumerate(DATA["films"]) if f["slug"] == film["slug"])
    minutes = int(re.search(r"\d+", film["durationZh"]).group(0))
    ld = {
        "@context": "https://schema.org", "@type": "Movie",
        "name": film["titleZh"] if zh else film["titleEn"],
        "alternateName": film["titleEn"] if zh else film["titleZh"],
        "url": f"{DOMAIN}/{out_path}", "description": desc,
        "inLanguage": "zh-CN" if zh else "en",
        "datePublished": film["year"],
        "duration": f"PT{minutes}M",
        "director": {"@type": "Person", "name": DATA["site"]["authorZh"] if zh else DATA["site"]["authorEn"],
                     "url": f"{DOMAIN}/"},
    }
    if image and poster_size:
        ld["image"] = f"{DOMAIN}/{image}"

    # Poster
    if image:
        poster = (
            f'<button type="button" class="zoom" data-image="{prefix}{e(image)}" '
            f'data-caption="{e(film["titleZh"] + " / " + film["titleEn"] + " poster")}" '
            f'data-gallery="film-{e(film["slug"])}">'
            f'<img src="{prefix}{e(image)}" alt="{e(image_alt)}" width="{film["posterWidth"]}" '
            f'height="{film["posterHeight"]}" decoding="async"></button>'
        )
    else:
        poster = (
            f'<div class="film-poster-pending"><span>{e(film["titleZh"] if zh else film["titleEn"])}</span>'
            f'<i>{e(film["titleEn"] if zh else film["titleZh"])}</i>'
            f'<small>{"海报待补" if zh else "Poster to be added"}</small></div>'
        )

    # Credits
    director_label = "导演：" if zh else "Director: "
    credits = [f'<p><b>{director_label}</b>{e(film["directorZh"] if zh else film["directorEn"])}</p>']
    if film["creditZh"]:
        credits.append(f'<p>{e(film["creditZh"] if zh else film["creditEn"])}</p>')

    synopsis = "".join(f"<p>{e(p)}</p>" for p in (film["synopsisZh"] if zh else film["synopsisEn"]))

    # Optional sections — only rendered when real material exists
    stills_html = ""
    if film["stills"]:
        figures = "".join(
            f'<figure><button type="button" class="zoom" data-image="{prefix}{e(s["src"])}" '
            f'data-caption="{e(s["captionZh"] if zh else s["captionEn"])}" '
            f'data-gallery="film-{e(film["slug"])}-stills">'
            f'<img src="{prefix}{e(s["src"])}" alt="{e(s["captionZh"] if zh else s["captionEn"])}" '
            f'width="{s["width"]}" height="{s["height"]}" loading="lazy" decoding="async"></button>'
            f'<figcaption>{e(s["captionZh"] if zh else s["captionEn"])}</figcaption></figure>'
            for s in film["stills"]
        )
        stills_html = f'<h2>{"电影剧照" if zh else "Stills"}</h2><div class="film-stills">{figures}</div>'

    notes_html = ""
    notes = film["notesZh"] if zh else film["notesEn"]
    if notes:
        inner = "".join(notes)
        inner = re.sub(r'\b(src|href|data-image)="(?!https?://|\.\./|/|#|data:)([^"]+)"',
                       lambda m: f'{m.group(1)}="{prefix}{m.group(2)}"', inner)
        if not zh:
            inner = ('<p class="notes-lang">Filmmaker’s notes in original Chinese; English translation to follow.</p>'
                     '<div lang="zh-Hans">' + inner + '</div>')
        notes_html = f'<h2>{"创作手记" if zh else "Filmmaker’s notes"}</h2><div class="film-notes">{inner}</div>'

    reviews_html = ""
    reviews = film.get("reviewsZh" if zh else "reviewsEn") or []
    if reviews:
        articles = "".join(
            '<article>'
            + (f'<p class="notes-byline">{e(r["author"])}</p>' if r.get("author") else "")
            + "".join(f'<p>{e(p)}</p>' for p in r["paragraphs"])
            + '</article>'
            for r in reviews
        )
        if not zh:
            articles = ('<p class="notes-lang">Chinese review; English translation to follow.</p>'
                        '<div lang="zh-Hans">' + articles + '</div>')
        reviews_html = f'<h2>{"影评" if zh else "Reviews"}</h2><div class="film-reviews">{articles}</div>'

    prev_film = DATA["films"][idx - 1] if idx > 0 else None
    next_film = DATA["films"][idx + 1] if idx < len(DATA["films"]) - 1 else None
    nav_prev = f'<a href="{e(prev_film["slug"] + ".html")}">← {e(prev_film["titleZh"] if zh else prev_film["titleEn"])}</a>' if prev_film else "<span></span>"
    nav_next = f'<a href="{e(next_film["slug"] + ".html")}">{e(next_film["titleZh"] if zh else next_film["titleEn"])} →</a>' if next_film else "<span></span>"

    back_target = "../index.html#films"
    links = [("首页", "Home", "index.html"), ("纪录片", "Films", "index.html#films"), ("出版", "Publications", "index.html#publications")]
    head = head_meta(
        title=title, desc=desc, canonical=out_path, zh_path=zh_path, en_path=en_path,
        image=image, image_alt=image_alt, image_size=poster_size, og_type="video.movie", ld=ld, lang=lang,
    )
    return (
        f'<!doctype html>\n<html lang="{"zh-CN" if zh else "en"}">\n<head>\n{head}\n</head>\n'
        f'<body class="detail-page film-page">\n'
        f'{masthead(out_path, zh_path, en_path, lang, links)}\n'
        f'<main class="wrap section-inner">'
        f'<a class="text-link" href="{e(back_target)}">{"全部纪录片" if zh else "All films"}</a>'
        f'<div class="detail-hero"><figure class="film-poster-frame">{poster}</figure>'
        f'<div><h1>{e(film["titleZh"] if zh else film["titleEn"])}</h1>'
        f'<p class="film-original-title">{e(film["originalTitle"] if zh else film["titleZh"])}</p>'
        f'<div class="film-meta-list"><span><b>{"类型：" if zh else "Genre: "}</b>{e(film["genreZh"] if zh else film["genreEn"])}</span>'
        f'<span><b>{"年份：" if zh else "Year: "}</b>{e(film["year"])}</span>'
        f'<span><b>{"片长：" if zh else "Runtime: "}</b>{e(film["durationZh"] if zh else film["durationEn"])}</span></div>'
        f'<div class="film-credits">{"".join(credits)}</div></div></div>'
        f'<div class="film-body"><h2>{"影片简介" if zh else "Synopsis"}</h2>{synopsis}</div>'
        f'{stills_html}{notes_html}{reviews_html}'
        f'<div class="film-nav">{nav_prev}{nav_next}</div>'
        f'</main>\n{footer(out_path, lang)}\n{lightbox()}\n</body>\n</html>\n'
    )


# ---------------------------------------------------------------------------
# Magazine issue archive pages
# ---------------------------------------------------------------------------
def render_issue_page(issue, lang):
    zh = lang == "zh"
    n = issue["number"]
    out_path = ("" if zh else "en/") + f"magazine-{n:02d}.html"
    zh_path = f"magazine-{n:02d}.html"
    en_path = f"en/magazine-{n:02d}.html"
    prefix = "../" * (out_path.count("/"))
    label = issue["labelZh"] if zh else issue["labelEn"]
    title = f"《狱望》{label}｜王胜华 Shenghua Wang" if zh else f"Prison Art · {label} | Shenghua Wang"
    desc = issue["themeZh"] or f"《狱望》独立杂志{label}封面与档案。" if zh else (issue["themeEn"] or f"Prison Art independent magazine, {label} archive and cover.")
    image = issue["cover"]
    image_alt = f"《狱望》{label}封面" if zh else f"Prison Art, {label}, cover"
    size = (issue["coverWidth"], issue["coverHeight"])
    ld = {
        "@context": "https://schema.org", "@type": "PublicationIssue",
        "name": f"Prison Art · {issue['labelEn']}" if not zh else f"狱望 · {label}",
        "issueNumber": n, "url": f"{DOMAIN}/{out_path}", "description": desc,
        "inLanguage": "zh-CN" if zh else "en",
        "isPartOf": {"@type": "Periodical", "name": "狱望 / Prison Art", "url": f"{DOMAIN}/"},
        "image": f"{DOMAIN}/{image}",
    }
    if issue["date"]:
        ld["datePublished"] = issue["date"].replace(".", "-")

    cover = (
        f'<button type="button" class="zoom" data-image="{prefix}{e(image)}" '
        f'data-caption="{e(image_alt)}" data-gallery="issue-{n:02d}">'
        f'<img src="{prefix}{e(image)}" alt="{e(image_alt)}" width="{issue["coverWidth"]}" '
        f'height="{issue["coverHeight"]}" decoding="async"></button>'
    )
    pdf_html = ""
    if issue["pdf"]:
        pdf_html = (
            '<div class="issue-actions">'
            f'<button class="text-link pdf-action" type="button" data-pdf="read">'
            f'{"在线阅读完整 PDF" if zh else "Read the full PDF"}</button>'
            f'<button class="text-link pdf-action" type="button" data-pdf="download">'
            f'{"免费下载 PDF" if zh else "Download PDF (free)"}</button></div>'
            f'<p class="fine">{e(issue["pdf"]["sizeTextZh"] if zh else issue["pdf"]["sizeTextEn"])}</p>'
        )
    contents_html = ""
    if issue.get("contentsSections"):
        secs = issue["contentsSections"]
        all_bilingual = all(s.get("en") for s in secs)
        has_scan = bool(issue.get("contentsPages"))
        if zh:
            note = "按原刊目录整理；完整目录亦见上方目录页图片。" if has_scan else "按原刊目录整理。"
        elif all_bilingual:
            note = ("Original Chinese article titles reproduced from the print edition; English section headings as printed."
                    + (" See the scanned contents pages above as well." if has_scan else ""))
        else:
            note = ("Original Chinese table of contents reproduced from the print edition; English translation to follow."
                    + (" See the scanned contents page above as well." if has_scan else ""))
        sections = []
        for sec in secs:
            if zh:
                heading, sub = sec["zh"], sec.get("en", "")
            elif sec.get("en"):
                heading, sub = sec["en"], sec["zh"]
            else:
                heading, sub = sec["zh"], ""
            items = "".join(
                f'<li><span>{e(it["title"])}</span><i>{e(it["page"])}</i></li>'
                for it in sec["items"]
            )
            head = f'<h3><span>{e(heading)}</span>' + (f'<small>{e(sub)}</small>' if sub else "") + '</h3>' if heading else ""
            sections.append(f'<section class="issue-toc-section">{head}<ol>{items}</ol></section>')
        contents_html = (
            '<div class="issue-contents"><h2>' + ("目录" if zh else "Contents") + '</h2>'
            f'<p class="issue-contents-note">{e(note)}</p>'
            '<div class="issue-toc">' + "".join(sections) + "</div></div>"
        )
    elif issue["contentsTextZh"] or issue["contentsTextEn"]:
        lines = issue["contentsTextZh"] if zh else issue["contentsTextEn"]
        contents_html = '<div class="issue-contents"><h2>' + ("目录" if zh else "Contents") + '</h2><ul>' + "".join(f"<li>{e(x)}</li>" for x in lines) + "</ul></div>"
    pages_html = ""
    if issue["pages"]:
        figures = "".join(
            f'<figure><button type="button" class="zoom" data-image="{prefix}{e(p["src"])}" '
            f'data-caption="{e(p["captionZh"] if zh else p["captionEn"])}" data-gallery="issue-{n:02d}">'
            f'<img src="{prefix}{e(p["src"])}" alt="{e(p["captionZh"] if zh else p["captionEn"])}" '
            f'width="{p["width"]}" height="{p["height"]}" loading="lazy" decoding="async"></button>'
            f'<figcaption>{e(p["captionZh"] if zh else p["captionEn"])}</figcaption></figure>'
            for p in issue["pages"]
        )
        pages_html = f'<h2>{"目录与精选内页" if zh else "Contents & selected pages"}</h2><div class="detail-gallery">{figures}</div>'

    archive_nav = "".join(
        f'<a href="magazine-{i:02d}.html"{" aria-current=\"page\"" if i == n else ""}>{e(ROMAN[i - 1])}</a>'
        for i in range(1, 10)
    )
    heading = f"狱望 · {label}" if zh else f"Prison Art · {label}"
    intro = f'<p>{e(issue["themeZh"] if zh else issue["themeEn"])}</p>' if (issue["themeZh"] if zh else issue["themeEn"]) else ""
    back_target = "index.html#publications" if zh else "../index.html#publications"
    links = [("首页", "Home", "index.html"), ("出版", "Publications", "index.html#publications"), ("狱望周边", "Prison Art Objects", "index.html#objects")]
    head = head_meta(
        title=title, desc=desc, canonical=out_path, zh_path=zh_path, en_path=en_path,
        image=image, image_alt=image_alt, image_size=size, og_type="article", ld=ld, lang=lang,
    )
    return (
        f'<!doctype html>\n<html lang="{"zh-CN" if zh else "en"}">\n<head>\n{head}\n</head>\n'
        f'<body class="detail-page">\n'
        f'{masthead(out_path, zh_path, en_path, lang, links)}\n'
        f'<main class="wrap section-inner">'
        f'<a class="text-link" href="{e(back_target)}">{"全部期刊" if zh else "All issues"}</a>'
        f'<div class="detail-hero"><figure>{cover}</figure><div><h1>{e(heading)}</h1>'
        + (f'<p class="fine">{e(issue["date"])}</p>' if issue["date"] else "")
        + f'{intro}{pdf_html}</div></div>'
        f'{contents_html}{pages_html}'
        f'<nav class="issue-archive-nav" aria-label="{"期刊索引" if zh else "Issue index"}">{archive_nav}</nav>'
        f'</main>\n{footer(out_path, lang)}\n{lightbox()}\n</body>\n</html>\n'
    )


# ---------------------------------------------------------------------------
# Build orchestration
# ---------------------------------------------------------------------------
def build_home(lang):
    out_path = "index.html" if lang == "zh" else "en/index.html"
    tpl = open(os.path.join(TPL, "home.html"), encoding="utf-8").read()
    tpl = tpl.replace("<!-- FILM_CATALOG -->", home_film_catalog())
    tpl = tpl.replace("<!-- ISSUE_GRID -->", home_issue_grid())
    tpl = tpl.replace("<!-- WIP_SECTION -->", home_wip())
    tpl = tpl.replace("<!-- PROJECT_GRID -->", home_project_grid())
    # Latest issue block should link to the unified archive page
    tpl = tpl.replace('href="magazine-09.html"', 'href="magazine-09.html"')
    if lang == "en":
        tpl = expand_english(tpl, out_path)
        tpl = rewrite_asset_paths(tpl, out_path)
    tpl = tpl.replace("<!-- LANG_SWITCH -->", lang_switch("index.html", "en/index.html", out_path, lang))
    tpl = re.sub(r'<script src="[^"]*" defer></script>', "", tpl)
    title = "王胜华 Shenghua Wang｜纪录片、狱望与行旅" if lang == "zh" else "Shenghua Wang | Documentary Films, Prison Art & Journeys"
    desc = ("王胜华的个人网站。野生监狱研究员，爱旅行，偶尔拍纪录片。这里收录纪录片、《狱望》杂志、个人随笔、旅行摄影与独立项目。"
            if lang == "zh" else
            "Personal archive of Shenghua Wang — self-taught prison researcher, traveller and documentary filmmaker. Films, Prison Art magazine, essays, travel photography and ongoing projects.")
    ld = ({"@context": "https://schema.org", "@type": "ProfilePage", "name": "王胜华 | Shenghua Wang",
           "url": DOMAIN + "/", "inLanguage": "zh-CN",
           "mainEntity": {"@type": "Person", "name": "王胜华", "alternateName": "Shenghua Wang",
                          "url": DOMAIN + "/", "image": DOMAIN + "/assets/shenghua-wang-portrait.webp",
                          "description": "野生监狱研究员，爱旅行，偶尔拍纪录片。",
                          "sameAs": ["https://cathayplay.com/zh-hans/directors/wang-sheng-hua/"]}}
          if lang == "zh" else
          {"@context": "https://schema.org", "@type": "ProfilePage", "name": "Shenghua Wang",
           "url": DOMAIN + "/en/", "inLanguage": "en",
           "mainEntity": {"@type": "Person", "name": "Shenghua Wang", "alternateName": "王胜华",
                          "url": DOMAIN + "/en/", "image": DOMAIN + "/assets/shenghua-wang-portrait.webp",
                          "description": "A self-taught prison researcher, keen traveler and occasional documentary filmmaker.",
                          "sameAs": ["https://cathayplay.com/zh-hans/directors/wang-sheng-hua/"]}})
    tpl = patch_home_head(tpl, out_path, lang, title, desc,
                          "assets/share-home.jpg", "王胜华个人网站封面" if lang == "zh" else "Shenghua Wang personal website cover",
                          (1200, 630), ld)
    if lang == "en":
        tpl = tpl.replace('<html lang="zh-CN">', '<html lang="en">')
    write(out_path, tpl)


def build_existing_pages():
    src_dir = os.path.join(TPL, "pages")
    for name in sorted(os.listdir(src_dir)):
        if not name.endswith(".html"):
            continue
        tpl = open(os.path.join(src_dir, name), encoding="utf-8").read()
        for lang in ("zh", "en"):
            out_path = name if lang == "zh" else "en/" + name
            prefix = "../" * (out_path.count("/"))
            zh_path = name
            en_path = "en/" + name
            text = tpl
            if lang == "en":
                text = expand_english(text, out_path)
                text = rewrite_asset_paths(text, out_path)
            text = text.replace(
                '<div class="language" aria-label="Language"><button type="button" data-lang="zh-CN" aria-pressed="true">中</button><button type="button" data-lang="en" aria-pressed="false">EN</button></div>',
                lang_switch(zh_path, en_path, out_path, lang)
            )
            # Add hreflang to existing pages without touching their existing canonical/OG
            canonical = DOMAIN + "/" + (zh_path if lang == "zh" else en_path)
            if "<!-- HREFLANG -->" not in text:
                text = re.sub(r'(<link rel="canonical" href="[^"]*">)', r"\1\n" + hreflang_links(zh_path, en_path), text, count=1)
            else:
                text = text.replace("<!-- HREFLANG -->", hreflang_links(zh_path, en_path))
            if lang == "en":
                text = text.replace('<html lang="zh-CN">', '<html lang="en">')
                text = re.sub(r'<meta property="og:locale" content="zh_CN">', '<meta property="og:locale" content="en_US">', text)
                text = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{DOMAIN}/{en_path}">', text, count=1)
                text = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{DOMAIN}/{en_path}">', text, count=1)
                # English document title derived from h1 or preserved English part
                m = re.search(r"<title>(.*?)</title>", text, re.S)
                if m:
                    title = m.group(1)
                    if re.search(r"[\u4e00-\u9fff]", title):
                        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
                        en_h1 = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h1.group(1))).strip() if h1 else "Shenghua Wang"
                        text = text.replace(m.group(0), f"<title>{e(en_h1)} | Shenghua Wang</title>")
                text = re.sub(r'<script src="(?:\.\./)*site\.js\?v=[^"]*" defer></script>', f'<script src="{prefix}site.js{VERSION}" defer></script>', text)
                text = re.sub(r'<link rel="stylesheet" href="(?:\.\./)*style\.css\?v=[^"]*">', f'<link rel="stylesheet" href="{prefix}style.css{VERSION}">', text)
            else:
                text = re.sub(r'<script src="(?:\.\./)*site\.js\?v=[^"]*" defer></script>', f'<script src="{prefix}site.js{VERSION}" defer></script>', text)
                text = re.sub(r'<link rel="stylesheet" href="(?:\.\./)*style\.css\?v=[^"]*">', f'<link rel="stylesheet" href="{prefix}style.css{VERSION}">', text)
            write(out_path, text)


def build_sitemap():
    zh_paths = [""]
    zh_paths += [f"films/{f['slug']}.html" for f in DATA["films"]]
    zh_paths += [f"magazine-{i:02d}.html" for i in range(1, 10)]
    src_dir = os.path.join(TPL, "pages")
    zh_paths += sorted(n for n in os.listdir(src_dir) if n.endswith(".html") and n != "404.html")
    pairs = [(p, "en/" + p) for p in zh_paths]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
             'xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for zh_path, en_path in pairs:
        lines += [
            "  <url>",
            f"    <loc>{page_url(zh_path)}</loc>",
            "    <lastmod>2026-12-27</lastmod>",
            f'    <xhtml:link rel="alternate" hreflang="zh-CN" href="{page_url(zh_path)}"/>',
            f'    <xhtml:link rel="alternate" hreflang="en" href="{page_url(en_path)}"/>',
            "  </url>",
            "  <url>",
            f"    <loc>{page_url(en_path)}</loc>",
            "    <lastmod>2026-12-27</lastmod>",
            f'    <xhtml:link rel="alternate" hreflang="zh-CN" href="{page_url(zh_path)}"/>',
            f'    <xhtml:link rel="alternate" hreflang="en" href="{page_url(en_path)}"/>',
            "  </url>",
        ]
    lines.append("</urlset>")
    write("sitemap.xml", "\n".join(lines) + "\n")
    return len(pairs) * 2


def build_todo():
    lines = [
        "# 待补充素材清单 / Content to Add",
        "",
        "本清单列出公开页面暂未展示的缺失素材。没有真实资料时不虚构内容、不显示空区块。",
        "补充素材后，将对应条目填入 `data/site.json` 并运行 `python tools/build.py` 即可自动更新所有中英文页面。",
        "",
        "## 一、七部纪录片",
        "",
        "| 影片 | 已有 | 待补充 |",
        "|---|---|---|",
    ]
    for f in DATA["films"]:
        have = ["中英文片名、年份、片长、简介"]
        if f["poster"]:
            have.append("正式海报")
        if f["creditZh"]:
            have.append("主创署名")
        if f["stills"]:
            have.append(f"剧照 {len(f['stills'])} 张")
        if f["notesZh"]:
            have.append("创作手记原文")
        if f.get("reviewsZh"):
            have.append(f"影评 {len(f['reviewsZh'])} 篇")
        pending = []
        if not f["poster"]:
            pending.append("正式海报")
        if not f["stills"]:
            pending.append("电影剧照（含图注与尺寸）")
        if not f["notesZh"]:
            pending.append("创作手记（支持长文与图文混排）")
        pending.append("完整主创名单")
        lines.append(f"| {f['titleZh']} / {f['titleEn']} | {'、'.join(have)} | {'、'.join(pending)} |")
    lines += [
        "",
        "说明：导演署名按本站个人作品档案统一为王胜华 / Wang Shenghua；其余主创仅展示现有真实署名。",
        "展映经历、获奖与收藏记录未提供，未在任何页面添加。",
        "现有创作手记均按作者原始文稿逐字录入，英文页暂保留中文原文并附说明；如需英文全译可后续补入。",
        "",
        "## 二、《狱望》九期杂志",
        "",
        "第九期已具备封面、主题简介、按原刊整理的文字版目录（7 个栏目、20 篇）、目录页图片（p002 / p003）、精选内页 7 张及授权公开的完整 PDF 阅读与下载。",
        "",
        "| 期号 | 已有 | 待补充 |",
        "|---|---|---|",
    ]
    for issue in DATA["issues"][:8]:
        have = [f"原始封面、出版时间：{issue['date'] or '待确认'}"]
        pending = []
        if issue.get("contentsSections"):
            n_items = sum(len(s["items"]) for s in issue["contentsSections"])
            have.append(f"文字版目录（{n_items} 篇）")
        else:
            pending.append("完整文章目录")
        if issue.get("pages"):
            have.append(f"目录或内页图片 {len(issue['pages'])} 张")
        else:
            pending.append("精选内页图片")
        if issue.get("themeZh"):
            have.append("主题简介")
        else:
            pending.append("当期主题或内容简介")
        pending.append("如获授权，可提供原始 PDF")
        lines.append(f"| {issue['labelZh']} / {issue['labelEn']} | {'、'.join(have)} | {'、'.join(pending)} |")
    lines += [
        "",
        "第一至第八期暂不开放完整 PDF 下载。",
        "第九期与第 1–8 期文字目录按原刊中文呈现；第九期原刊目录页本身印有英文栏目名，其余各期如需英文译名或目录英译可后续补入。",
        "第二期目录截图分辨率较低，个别译名（如「迦曼的艺术」「小圆千浦」「莉兹·萨丁」）建议对照原刊复核。",
        "",
        "## 三、正在进行的创作 / Work in Progress",
        "",
        "| 项目 | 已有 | 待补充 |",
        "|---|---|---|",
        "| 玩转监狱 / Prison Planet | 名称、简介、https://map.prison-art.cn/ | — |",
        "| 捕梦要略 | 中文名称 | 正式英文名称（如确定）、简介、图片、创作理念 |",
        "| 中本聪庙 | 中文名称 | 正式英文名称（如确定）、简介、图片、创作理念 |",
        "",
        "## 四、其他可选补充",
        "",
        "- 纪录片与杂志独立社交分享封面（1200×630）：当前各详情页使用对应真实海报或杂志封面作为分享图。",
        "- 旅行随笔英文正文：现有英文模式保留中文原文并附说明，如需全文英译可后续补入。",
        "- 影评、创作手记与目录的英文全译：当前英文页保留中文原文并附说明，未做机器翻译。",
        "",
    ]
    write("CONTENT-TODO.md", "\n".join(lines))


def main():
    build_home("zh")
    build_home("en")
    for f in DATA["films"]:
        write(f"films/{f['slug']}.html", render_film_page(f, "zh"))
        write(f"en/films/{f['slug']}.html", render_film_page(f, "en"))
    for issue in DATA["issues"]:
        write(f"magazine-{issue['number']:02d}.html", render_issue_page(issue, "zh"))
        write(f"en/magazine-{issue['number']:02d}.html", render_issue_page(issue, "en"))
    build_existing_pages()
    n = build_sitemap()
    build_todo()
    print(f"Built {n} sitemap URLs, {len(DATA['films'])} films x2, {len(DATA['issues'])} issues x2, homepage x2 and existing pages x2.")


if __name__ == "__main__":
    main()
