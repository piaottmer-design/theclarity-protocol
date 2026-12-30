#!/usr/bin/env python3
"""Build The Clarity Protocol site: content/*.json -> dist/.

Plain Python 3, standard library only (no installs). Run from the repo root:
    python3 scripts/build.py            # build, refreshing Substack articles if online
    python3 scripts/build.py --offline  # build from the cached articles only
"""
import html, json, re, shutil, sys, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT, DIST = ROOT / "content", ROOT / "dist"
SITE = json.loads((CONTENT / "site.json").read_text())
LINKS = SITE["links"]
OFFLINE = "--offline" in sys.argv
NOLAZY = "--nolazy" in sys.argv  # for local screenshots only
E = html.escape


# ---------- helpers ----------
def href(h):
    """'@key' points to a link in site.json."""
    return LINKS.get(h[1:], "#") if h and h.startswith("@") else h



NEW_TAB = " (opens in a new tab)"


def new_tab_notice(html):
    """WCAG 3.2.5: every link that opens a new tab says so to screen readers (hidden text, no visual change)."""
    def fix(m):
        tag, inner = m.group(1), m.group(2)
        if 'aria-label="' in tag:
            return re.sub(r'aria-label="([^"]*)"', lambda a: f'aria-label="{a.group(1)}{NEW_TAB}"', tag, 1) + inner + "</a>"
        return f'{tag}{inner}<span class="vh">{NEW_TAB}</span></a>'
    return re.sub(r'(<a\b[^>]*target="_blank"[^>]*>)(.*?)</a>', fix, html, flags=re.S)

def button(b, cls="btn"):
    if not b:
        return ""
    rel = "noopener sponsored" if b.get("sponsored") else "noopener"  # sponsored = affiliate link (Google's rule)
    ext = f' target="_blank" rel="{rel}"' if b.get("external") else ""
    ev = f' data-event="{E(b["event"])}"' if b.get("event") else ""
    ev += f' data-format="{E(b["format"])}"' if b.get("format") else ""        # which edition (tracking)
    ev += f' data-placement="{E(b["placement"])}"' if b.get("placement") else ""  # where on the site (tracking)
    return f'<a class="{cls}" href="{E(href(b["href"]))}"{ext}{ev}>{E(b["label"])}</a>'


def buttons(bs, cls="btn"):
    return '<div class="btns">' + "".join(button(b, cls) for b in bs or []) + "</div>" if bs else ""


def paras(ps):
    return "".join(f"<p>{p}</p>" for p in ps or [])  # content may hold <strong>/<br>; it is ours


def theme(s, default="cream"):
    return f'theme-{s.get("theme", default)}'


def img(src, alt, cls="", lazy=True):
    load = ' loading="lazy" decoding="async"' if lazy and not NOLAZY else ""
    return f'<img class="{cls}" src="{E(src)}" alt="{E(alt)}"{load}>'


def accordion(items):
    # stable id from the content, so the HTML is identical between builds
    import hashlib
    uid = hashlib.sha1("|".join(it.get("title", "") for it in items).encode()).hexdigest()[:8]
    out = []
    for i, it in enumerate(items):
        out.append(
            f'<div class="acc-item"><h3><button class="acc-btn" aria-expanded="false" aria-controls="acc-{uid}-{i}">'
            f'{E(it["title"])}<span class="acc-ico" aria-hidden="true"></span></button></h3>'
            f'<div class="acc-body" id="acc-{uid}-{i}" hidden><p>{it["text"]}</p></div></div>')
    return '<div class="acc">' + "".join(out) + "</div>"


# ---------- Substack ----------
def substack_articles():
    cache = CONTENT / "substack.json"
    imgdir = ROOT / "assets" / "img" / "articles"
    if not OFFLINE:
        try:
            req = urllib.request.Request(LINKS["substack"] + "/feed", headers={"User-Agent": "Mozilla/5.0"})
            root = ET.fromstring(urllib.request.urlopen(req, timeout=20).read())
            items = []
            imgdir.mkdir(parents=True, exist_ok=True)
            for it in root.iter("item"):
                title = html.unescape(it.findtext("title", "")).strip()
                link = it.findtext("link", "").strip()
                desc = html.unescape(re.sub(r"<[^>]+>", "", it.findtext("description", ""))).strip()
                date = parsedate_to_datetime(it.findtext("pubDate")).strftime("%-d %b %Y")
                enc = it.find("enclosure")
                image = ""
                if enc is not None and enc.get("url"):
                    slug = re.sub(r"[^a-z0-9]+", "-", link.rstrip("/").split("/")[-1].lower())[:60]
                    local = imgdir / f"{slug}.jpg"
                    if not local.exists():  # download once, so visitors never load Substack's CDN
                        r = urllib.request.Request(enc.get("url"), headers={"User-Agent": "Mozilla/5.0"})
                        local.write_bytes(urllib.request.urlopen(r, timeout=20).read())
                    image = f"assets/img/articles/{local.name}"
                items.append({"title": title, "link": link, "excerpt": desc, "date": date, "image": image})
            if items:
                cache.write_text(json.dumps(items, indent=2, ensure_ascii=False))
        except Exception as e:  # offline or feed down: keep the cached list
            print("  Substack not refreshed:", e)
    return json.loads(cache.read_text()) if cache.exists() else []


# ---------- sections ----------
NB = '<span style="white-space:nowrap">brain-first</span>'  # never split over two lines


def s_hero(s):
    l1, l2 = s["title_lines"]
    mq = E(s.get("marquee", ""))
    track = "".join(f"<span>{mq}</span>" for _ in range(4))
    mqhtml = (f'<div class="marquee hero-marquee" aria-label="{mq}"><div class="marquee-track" aria-hidden="true">{track}{track}</div>'
              '<button class="marquee-toggle" type="button" aria-label="Pause the moving text" aria-pressed="false"></button></div>') if mq else ""
    return f'''<section class="hero theme-blue" aria-label="Introduction">
  <div class="glow" aria-hidden="true"></div>
  <div class="wrap hero-inner">
    <p class="hero-kicker">{E(s["kicker"])}</p>
    <h1 class="hero-title" aria-label="{E(l1)} {E(l2)}"><span class="l1">{E(l1)}</span> <span class="l2">{E(l2)}</span></h1>
    {f'<p class="hero-lead">{E(s["lead"]).replace("brain-first", NB)}</p>' if s.get("lead") else ""}
    {buttons(s["buttons"], "btn btn-light")}
  </div>
  {mqhtml}
</section>'''


def s_marquee(s):
    t = E(s["text"])
    track = "".join(f"<span>{t}</span>" for _ in range(4))
    return f'''<section class="marquee" aria-label="{t}">
  <div class="marquee-track" aria-hidden="true">{track}{track}</div>
  <button class="marquee-toggle" type="button" aria-label="Pause the moving text" aria-pressed="false"></button>
</section>'''


def s_split(s):
    return f'''<section class="split {theme(s, "blue")}">
  <div class="glow glow-right" aria-hidden="true"></div>
  <div class="wrap split-grid">
    <div class="split-text"><h2 class="display">{s["title"]}</h2><p class="lead">{s["text"]}</p>{buttons(s.get("buttons"), "btn btn-light")}</div>
    <div class="split-img reveal">{img(s["image"], s["image_alt"])}</div>
  </div>
</section>'''


def card_alt(a):
    """A small second option under a card button, e.g. 'Prefer Kindle? Get the ebook'."""
    if not a:
        return ""
    rel = "noopener sponsored" if a.get("sponsored") else "noopener"
    return (f'<span class="card-alt">{E(a["text"])} <a href="{E(href(a["href"]))}" target="_blank" rel="{rel}"'
            f'{" data-event=" + chr(34) + E(a["event"]) + chr(34) if a.get("event") else ""}>{E(a["label"])}</a></span>')


def s_cards(s):
    cards = "".join(f'''<article class="card reveal">
      <div class="card-img">{img(c["image"], c["image_alt"])}</div>
      <h3>{E(c["title"])}</h3><p class="card-sub">{E(c["sub"])}</p><p>{E(c["text"])}</p>
      {button(c.get("button"), "btn btn-blue")}{card_alt(c.get("alt"))}
    </article>''' for c in s["cards"])
    return f'''<section class="cards-sec {theme(s)}">
  <div class="wrap"><h2 class="sec-title center">{E(s["title"])}</h2><div class="cards">{cards}</div></div>
</section>'''


def s_protocol(s):
    return f'''<section class="protocol {theme(s, "blue")} curve-bottom">
  <div class="glow glow-left" aria-hidden="true"></div>
  <div class="wrap protocol-grid">
    <div><h2 class="display">{E(s["title"])}</h2>{paras(s["paragraphs"])}{buttons(s.get("buttons"), "btn btn-light")}</div>
    <div><h2 class="h2 acc-title">{E(s["accordion_title"])}</h2>{accordion(s["items"])}</div>
  </div>
</section>'''


def s_feature(s):
    return f'''<section class="feature {theme(s, "orange")}">
  <div class="wrap feature-grid">
    <div class="feature-img reveal">{img(s["image"], s["image_alt"])}</div>
    <div><h2 class="display">{E(s["title"])}</h2><p class="lead">{s["text"]}</p></div>
  </div>
</section>'''


def s_articles(s, articles):
    skip = [x.lower() for x in s.get("exclude", [])]  # never show these (matched against the article link)
    items = [a for a in articles if not any(k in a["link"].lower() for k in skip)][: s.get("count", 3)]
    if s.get("pick"):  # Pia's chosen articles, in her order (matched against the link)
        chosen = [next((a for a in articles if k.lower() in a["link"].lower()), None) for k in s["pick"]]
        items = [a for a in chosen if a]
    if not items:
        return ""
    cards = "".join(f'''<article class="article reveal">
      <a href="{E(a["link"])}" target="_blank" rel="noopener" data-event="article_click">
        {f'<div class="article-img">{img(a["image"], "")}</div>' if a["image"] else ""}
        <h3>{E(a["title"])}</h3><p>{E(a["excerpt"])}</p>
        <span class="btn btn-blue btn-sm read-btn">Read</span>
      </a></article>''' for a in items)
    return f'''<section class="articles {theme(s)}">
  <div class="wrap">
    <div class="articles-head"><div>{kick(s)}<h2 class="display">{E(s["title"])}</h2></div><p class="articles-intro">{E(s["intro"])}</p></div>
    <div class="article-grid">{cards}</div>
    {buttons([s["button"]], "btn btn-light" if s.get("theme") == "blue" else "btn btn-blue")}
  </div>
</section>'''




def s_services(s):
    items = "".join(f'<div class="svc reveal"><h3>{E(i["title"])}</h3><p>{E(i["text"])}</p>{buttons([i["button"]], "btn btn-light") if i.get("button") else ""}</div>' for i in s["items"])
    sec_btn = buttons([s["button"]], "btn btn-light") if s.get("button") else ""
    return f'''<section class="services {theme(s, "blue")}">
  <div class="glow glow-right" aria-hidden="true"></div>
  <div class="wrap"><h2 class="display">{E(s["title"])}</h2><div class="svc-grid">{items}</div>{sec_btn}</div>
</section>'''


def s_cta(s):
    light = s.get("theme", "cream") == "blue"
    return f'''<section class="cta {theme(s)}">
  {'<div class="glow" aria-hidden="true"></div>' if light else ''}
  <div class="wrap {"cta-left" if s.get("left") else "center narrow"}">{kick(s)}<h2 class="display">{s["title"]}</h2><p class="lead">{E(s["text"])}</p>
  {buttons(s["buttons"], ("btn btn-big" if s.get("solid") else "btn btn-light") if light else "btn btn-blue")}</div>
</section>'''


def s_page_hero(s):
    sub = f'<p class="hero-sub">{E(s["sub"])}</p>' if s.get("sub") else ""
    return f'''<section class="page-hero {theme(s, "blue")} curve-bottom">
  <div class="glow" aria-hidden="true"></div>
  <div class="wrap narrow"><h1 class="display">{E(s["title"])}</h1>{sub}{paras(s.get("paragraphs"))}</div>
</section>'''


def s_products(s):
    items = "".join(f'''<article class="product reveal">
      <div class="product-img">{img(p["image"], p["image_alt"])}</div>
      <h2 class="h2">{E(p["title"])}</h2><p class="date">{E(p["label"])}</p>
      <p class="price">{E(p["price"])}</p><p>{E(p["text"])}</p>
      {button(p.get("button"), "btn btn-blue") or '<span class="btn btn-ghost" aria-disabled="true">Coming soon</span>'}
    </article>''' for p in s["items"])
    return f'''<section class="products {theme(s)}">
  <div class="wrap"><div class="product-grid">{items}</div><p class="note">{E(s.get("note", ""))}</p></div>
</section>'''


def s_accordion(s):
    return f'<section class="acc-sec {theme(s)}"><div class="wrap narrow">{accordion(s["items"])}</div></section>'


def s_founder(s):
    return f'''<section class="founder {theme(s)}">
  <div class="wrap founder-grid">
    <div class="founder-img reveal">{img(s["image"], s["image_alt"])}</div>
    <div><h2 class="display">{E(s["title"])}</h2>{paras(s["paragraphs"])}</div>
  </div>
</section>'''


def s_statement(s):
    return f'''<section class="statement {theme(s, "blue")}"><div class="glow" aria-hidden="true"></div>
  <div class="wrap narrow center"><p class="statement-text">{E(s["text"])}</p></div></section>'''


def s_service(s):
    lst = "".join(f"<li>{E(x)}</li>" for x in s["list"])
    btn = "btn btn-light" if s.get("theme") == "blue" else "btn btn-blue"
    return f'''<section class="service {theme(s)}" id="{E(s["number"])}">
  <div class="wrap service-grid">
    <div><h2 class="display">{E(s["title"])}</h2>{paras(s["paragraphs"])}
      <h3 class="list-title">{E(s["list_title"])}</h3><ul class="ticks">{lst}</ul>{button(s["button"], btn)}</div>
    <div class="service-img reveal">{img(s["image"], s["image_alt"])}</div>
  </div>
</section>'''


def s_contact(s):
    """Contact as a short step-by-step flow, like the Colours by Pia Miriam booking form:
    1 choose what it is about (moves on by itself) · 2 a bit more detail · 3 name + email. Sent with Web3Forms (site.js)."""
    f = s["flow"]
    key = SITE["form"]["web3forms_access_key"]
    topics = "".join(f'<label class="opt"><input type="radio" name="topic" value="{E(t["value"])}"><span>{E(t["label"])}</span></label>' for t in f["topics"])
    types = "".join(f'<label class="chip"><input type="checkbox" name="types" value="{E(t)}"><span>{E(t)}</span></label>' for t in f["types"])
    steps = [
        (f["s1"], f'<div class="opts">{topics}</div>'),
        (f["s2"], f'<div class="only-writing"><p class="sub">{E(f["types_label"])}</p><div class="chips">{types}</div>'
                  f'<input class="fi" type="text" name="brand" aria-label="{E(f["brand"])}" placeholder="{E(f["brand"])}" autocomplete="organization"></div>'
                  f'<textarea class="fi" name="message" rows="5" data-ph="{E(f["message"])}" data-ph-writing="{E(f["message_writing"])}" data-ph-waitlist="{E(f["message_waitlist"])}" aria-label="{E(f["message"])}" placeholder="{E(f["message"])}"></textarea>'),
        (f["s3"], f'<input class="fi" type="text" name="name" aria-label="{E(f["name"])}" placeholder="{E(f["name"])}" autocomplete="name" required>'
                  f'<input class="fi" type="email" name="email" aria-label="{E(f["email"])}" placeholder="{E(f["email"])}" autocomplete="email" required>'
                  f'<p class="small consent">{f["consent"]}</p><p class="small consent-waitlist" hidden>{f["consent_waitlist"]}</p>'),
    ]
    n = len(steps)
    body = "".join(f'<fieldset class="step" data-step="{i}"{"" if i == 0 else " hidden"}><legend class="step-t">{E(t)}</legend>{h}</fieldset>' for i, (t, h) in enumerate(steps))
    return f'''<section class="contact {theme(s)}">
  <div class="wrap contact-grid">
    <div><h1 class="display">{E(s["title"])}</h1><p class="lead">{E(s["intro"])}</p></div>
    <div class="flow-wrap">
      <form class="flow" id="flow-form" data-clarity-mask="true" novalidate data-key="{E(key)}" data-sending="{E(f["sending"])}" data-error="{E(f["error"])}" data-send="{E(f["send"])}" data-send-waitlist="{E(f["send_waitlist"])}">
        <div class="prog"><span class="lbl">{E(f["step"])} <b class="cur">1</b> {E(f["of"])} {n}</span><i><b class="bar"></b></i></div>
        {body}
        <input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
        <div class="flow-nav"><button type="button" class="back btn btn-blue" hidden>{E(f["back"])}</button><button type="button" class="next btn btn-blue">{E(f["next"])}</button><button type="submit" class="send btn btn-blue" hidden>{E(f["send"])}</button></div>
      </form>
      <div class="flow-done" hidden><h2 class="h2">{E(f["thanks_title"])}</h2><p>{E(f["thanks_text"])}</p></div>
      <div class="flow-done flow-done-waitlist" hidden><h2 class="h2">{E(f["thanks_title_waitlist"])}</h2><p>{E(f["thanks_text_waitlist"])}</p></div>
    </div>
  </div>
</section>'''


def s_waitlist_flow(s):
    """Waitlist (or pre-order list, topic "preorder") as its own page, same look and behaviour as the contact flow (site.js #flow-form):
    1 what they'd like to work on (optional) · 2 name + email. Same Web3Forms key, so it lands in the same inbox."""
    f = s["flow"]
    key = SITE["form"]["web3forms_access_key"]
    steps = [
        (f["s1"], f'<label class="opt" hidden><input type="radio" name="topic" value="{E(s.get("topic", "waitlist"))}" checked><span>{E(f["topic_label"])}</span></label>'
                  f'<textarea class="fi" name="message" rows="5" aria-label="{E(f["message"])}" placeholder="{E(f["message"])}"></textarea>'),
        (f["s2"], f'<input class="fi" type="text" name="name" aria-label="{E(f["name"])}" placeholder="{E(f["name"])}" autocomplete="name" required>'
                  f'<input class="fi" type="email" name="email" aria-label="{E(f["email"])}" placeholder="{E(f["email"])}" autocomplete="email" required>'
                  f'<p class="small consent">{f["consent"]}</p>'),
    ]
    n = len(steps)
    body = "".join(f'<fieldset class="step" data-step="{i}"{"" if i == 0 else " hidden"}><legend class="step-t">{E(t)}</legend>{h}</fieldset>' for i, (t, h) in enumerate(steps))
    return f'''<section class="contact {theme(s)}">
  <div class="wrap contact-grid">
    <div><h1 class="display">{E(s["title"])}</h1><p class="lead">{E(s["intro"])}</p></div>
    <div class="flow-wrap">
      <form class="flow" id="flow-form" data-clarity-mask="true" novalidate data-key="{E(key)}" data-sending="{E(f["sending"])}" data-error="{E(f["error"])}" data-send="{E(f["send"])}" data-send-waitlist="{E(f["send"])}" data-placement="{E(s.get("placement", ""))}">
        <div class="prog"><span class="lbl">{E(f["step"])} <b class="cur">1</b> {E(f["of"])} {n}</span><i><b class="bar"></b></i></div>
        {body}
        <input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
        <div class="flow-nav"><button type="button" class="back btn btn-blue" hidden>{E(f["back"])}</button><button type="button" class="next btn btn-blue">{E(f["next"])}</button><button type="submit" class="send btn btn-blue" hidden>{E(f["send"])}</button></div>
      </form>
      <div class="flow-done flow-done-waitlist" hidden><h2 class="h2">{E(f["thanks_title"])}</h2><p>{E(f["thanks_text"])}</p></div>
    </div>
  </div>
</section>'''

def no_clarity(t):
    """While no Microsoft Clarity ID is set, the privacy text only describes what is actually used."""
    if AN.get("clarity_id"):
        return t
    for a_, b_ in [("Google Analytics and Microsoft Clarity only if you accept them", "Google Analytics only if you accept it"),
                   (", and Microsoft Clarity by Microsoft Corporation (United States)", ""),
                   (" and Microsoft's privacy statement (privacy.microsoft.com/privacystatement)", ""),
                   (" Microsoft Clarity keeps recordings for up to 30 days and summary data for up to 13 months.", ""),
                   (" from Google or Microsoft", " from Google")]:
        t = t.replace(a_, b_)
    return t


def s_legal(s):
    pe = SITE["form"].get("privacy_email")
    out = []
    for b in s["blocks"]:
        extra = f" or by email at {E(pe)}" if pe else ""
        body = "".join("<p>" + E(no_clarity(p)).replace("{{privacy_email}}", extra) + "</p>" for p in b.get("p", []))
        items = [no_clarity(x) for x in b.get("list", []) if AN.get("clarity_id") or not x.startswith("Microsoft Clarity")]
        body += "<ul>" + "".join(f"<li>{E(x)}</li>" for x in items) + "</ul>" if items else ""
        out.append(f"<h2>{E(b['h'])}</h2>{body}")
    return f'''<section class="legal {theme(s)}"><div class="wrap narrow">
  <h1 class="display">{E(s["title"])}</h1><p class="date">{E(s["updated"])}</p>{"".join(out)}</div></section>'''


def s_trusted(s):
    """'Products I trust': upfront notices, then affiliate product cards (or a friendly empty state)."""
    notes = "".join(f'''<div class="notice reveal">
      <h3>{E(n["title"])}</h3>{paras(n.get("paragraphs"))}
      {"<ul class='ticks'>" + "".join(f"<li>{E(i)}</li>" for i in n["list"]) + "</ul>" if n.get("list") else ""}{paras(n.get("after"))}
    </div>''' for n in s.get("notices", []))
    items = s.get("items") or []
    if items:
        cards = "".join(f'''<article class="product trusted reveal">
      {('<div class="product-img">' + img(p["image"], p["image_alt"]) + '</div>') if p.get("image") else ""}
      <h3 class="h2">{E(p["name"])}</h3>
      <p class="brand">{E(p.get("brand", ""))}</p><p>{E(p["why"])}</p>
      <div class="buy">{button({"label": p.get("button") or "Buy on " + p["shop"], "href": p["href"], "external": True, "sponsored": True, "event": "outbound_click"}, "btn btn-blue")}
      <span class="aff-tag">Affiliate link</span></div>
    </article>''' for p in items)
        grid = f'<div class="product-grid">{cards}</div>'
    else:
        e = s["empty"]
        grid = f'<div class="empty center reveal"><h3 class="h2">{E(e["title"])}</h3>{paras(e.get("paragraphs"))}{buttons(e.get("buttons"), "btn btn-blue")}</div>'
    small = f'<div class="small-print"><h2 class="h2">{E(s["small_print_title"])}</h2>{paras(s.get("small_print"))}</div>' if s.get("small_print") else ""
    return f'''<section class="trusted-sec {theme(s)}">
  <div class="wrap"><h2 class="sec-title center">{E(s["title"])}</h2>{grid}
  <div class="notices">{notes}</div>{small}</div>
</section>'''


# ---------- story sections (home page, 2026-11-25 redesign) ----------
def kick(s):
    return ""  # Pia, 2026-11-25: no small labels above headlines, ever


def s_story(s):
    words = " ".join(f"<span>{E(w)}</span>" for w in s["words"].split())
    chips = "".join(f"<li>{E(c)}</li>" for c in s["chips"])
    return f'''<section class="story {theme(s)}" aria-label="The problem">
  <div class="story-pin">
    <div class="wrap story-inner">
      {kick(s)}<p class="story-lead">{E(s["lead"])}</p>
      <p class="story-words" data-words>{words}</p>
      <p class="story-punch" data-punch>{E(s["punch"])}</p>
      <div class="story-chips"><ul class="chips">{chips}</ul></div>
    </div>
  </div>
</section>'''


def s_pillars(s):
    items = "".join(f'''<li class="pillar" data-pillar><span class="pillar-n">{i:02d}</span>
      <div><h3>{E(it["title"])}</h3><p>{E(it["text"])}</p></div></li>''' for i, it in enumerate(s["items"], 1))
    return f'''<section class="pillars theme-blue">
  <div class="glow glow-left" aria-hidden="true"></div>
  <div class="wrap pillars-grid">
    <div class="pillars-head">{kick(s)}<h2 class="display">{E(s["title"])}</h2><p class="lead">{E(s["text"])}</p>
      <div class="pillars-progress" aria-hidden="true"><span></span></div></div>
    <ol class="pillar-list">{items}</ol>
  </div>
</section>'''


def s_book3d(s):
    inside = "".join(f"<li>{E(x)}</li>" for x in s["inside"])
    return f'''<section class="book3d {theme(s)}" id="book">
  <div class="wrap book-grid">
    <div class="book-photo reveal">{img(s["image"], s["image_alt"])}</div>
    <div class="book-copy">
      {kick(s)}<h2 class="display">{E(s["title"])}</h2><p class="book-sub">{E(s["sub"])}</p>
      <blockquote class="book-quote">“{E(s["quote"])}”<cite>Pia Miriam</cite></blockquote>
      {buttons(s["buttons"], "btn btn-blue")}
    </div>
  </div>
</section>'''


def s_days(s):
    cards = "".join(f'''<article class="day">
      <span class="day-letter" aria-hidden="true">{E(d["letter"])}</span>
      <h3><span class="sr">Template {E(d["letter"])}: </span>{E(d["name"])}</h3><p>{E(d["text"])}</p>
      <ul class="day-recipes">{"".join(f"<li>{E(r)}</li>" for r in d["recipes"])}</ul>
    </article>''' for d in s["items"])
    return f'''<section class="days {theme(s)}">
  <div class="days-pin">
    <div class="glow glow-right" aria-hidden="true"></div>
    <div class="wrap days-head">{kick(s)}<h2 class="display">{E(s["title"])}</h2><p class="days-text">{E(s["text"])}</p></div>
    <div class="days-track" tabindex="0" aria-label="Day templates">{cards}<div class="day day-end">{button(s["button"], "btn btn-light")}</div></div>
  </div>
</section>'''


def s_founder2(s):
    svc = "".join(f'<div class="svc"><h3>{E(x["title"])}</h3><p>{E(x["text"])}</p></div>' for x in s["services"])
    return f'''<section class="founder2 {theme(s)}">
  <div class="wrap founder2-grid">
    <div class="founder2-img reveal">{img(s["image"], s["image_alt"])}</div>
    <div>{kick(s)}<h2 class="display">{E(s["title"])}</h2>{paras(s["paragraphs"])}
      <h3 class="founder-sub">{E(s["services_title"])}</h3><div class="svc-grid">{svc}</div>
      {buttons([s["button"]], "btn btn-blue")}</div>
  </div>
</section>'''


def s_finale(s):
    lines = "".join(f'<span class="fl">{E(l)}</span>' for l in s["lines"])
    return f'''<section class="finale theme-blue">
  <div class="glow" aria-hidden="true"></div>
  <div class="wrap center"><h2 class="finale-title">{lines}</h2>
    {buttons(s["buttons"], "btn btn-light btn-big")}{card_alt(s.get("alt"))}</div>
</section>'''


def s_waitlist(s):
    """A short sign-up: name + email only. Uses the same Web3Forms sending as the contact form (site.js)."""
    key = SITE["form"]["web3forms_access_key"]
    return f'''<section class="contact waitlist {theme(s)}">
  <div class="wrap contact-grid">
    <div><h1 class="display">{E(s["title"])}</h1><p class="lead">{E(s["intro"])}</p></div>
    <form class="form" id="contact-form" data-clarity-mask="true" action="https://api.web3forms.com/submit" method="POST" data-key="{E(key)}" novalidate>
      <input type="hidden" name="access_key" value="{E(key)}">
      <input type="hidden" name="subject" value="{E(s["subject"])}">
      <input type="hidden" name="topic" value="waitlist">
      <input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
      <label>Name<input name="name" required autocomplete="name"></label>
      <label>Email<input name="email" type="email" required autocomplete="email"></label>
      <label>{E(s["message_label"])}<textarea name="message" rows="4" placeholder="{E(s.get("message_hint", ""))}"></textarea></label>
      <p class="small">{s["consent"]}</p>
      <button class="btn btn-blue" type="submit">{E(s["submit"])}</button>
      <p class="form-status" role="status" aria-live="polite"></p>
    </form>
  </div>
</section>'''


def s_store(s):
    """The book as a store product: cover, short pitch, then one tile per format, each linking to Amazon and tagged for tracking."""
    tiles = []
    for f in s["formats"]:
        inner = (f'<span class="fmt-name">{E(f["name"])}</span><span class="fmt-spec">{E(f["spec"])}</span>'
                 f'<span class="fmt-price">{E(f["price"])}</span>')
        if f.get("page"):
            # same-site page (e.g. the paperback pre-order list): same tile, no new tab
            tiles.append(f'<a class="fmt" href="{E(f["page"])}" data-event="{E(f.get("event", "preorder_click"))}" '
                         f'data-format="{E(f["id"])}" data-placement="{E(s.get("placement", "book_page"))}" aria-label="{E(f["name"])}, {E(f["price"])}: {E(f["cta"])}">{inner}'
                         f'<span class="fmt-cta">{E(f["cta"])}</span></a>')
        elif f.get("href"):
            tiles.append(f'<a class="fmt" href="{E(href(f["href"]))}" target="_blank" rel="noopener sponsored" data-event="amazon_click" '
                         f'data-format="{E(f["id"])}" data-placement="{E(s.get("placement", "book_page"))}" aria-label="{E(f["name"])}, {E(f["price"])}: {E(f["cta"])}">{inner}'
                         f'<span class="fmt-cta">{E(f["cta"])}</span></a>')
        else:
            tiles.append(f'<div class="fmt fmt-soon" aria-disabled="true">{inner}<span class="fmt-cta">{E(f["cta"])}</span></div>')
    return f'''<section class="store theme-cream">
  <div class="wrap store-grid">
    <div class="store-cover reveal">{img(s["image"], s["image_alt"], lazy=False)}</div>
    <div class="store-info">
      <h1 class="display">{E(s["title"])}</h1>
      <p class="store-sub">{E(s["sub"])}</p>
      <p class="store-by">{E(s["by"])}{(f'<span class="store-credit">{E(s["credit"]["text"])} <a href="{E(s["credit"]["href"])}" target="_blank" rel="noopener" data-event="credit_click">{E(s["credit"]["name"])}</a></span>') if s.get("credit") else ""}</p>
      <p class="store-text">{E(s["text"])}</p>
      <p class="store-choose">{E(s["choose"])}</p>
      <div class="fmts">{"".join(tiles)}</div>
      <p class="store-note">{E(s["note"])}</p>
    </div>
  </div>
</section>'''


def s_reviews(s):
    """Amazon reader reviews, copied word for word. Cards in the site style; Amazon shown by the orange stars and the source line."""
    star = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M10 1.6l2.6 5.3 5.8.8-4.2 4.1 1 5.8L10 14.9l-5.2 2.7 1-5.8L1.6 7.7l5.8-.8z"/></svg>'
    cards = []
    for r in s["items"]:
        body = "".join(f"<p>{E(t)}</p>" for t in r["text"])
        src = r.get("source") or (("Verified Purchase · " if r.get("verified") else "") + s["source"])
        title = f'<h3 class="rev-title">{E(r["title"])}</h3>' if r.get("title") else ""
        name = E(r["name"])
        if r.get("href"):
            name = f'<a href="{E(href(r["href"]))}" target="_blank" rel="noopener" data-event="credit_click" data-placement="book_reviews">{name}</a>'
        if r.get("link"):
            src = f'<a href="{E(href(r["link"]))}" target="_blank" rel="noopener" data-event="goodreads_click" data-placement="book_review_card">{E(src)}</a>'
        else:
            src = E(src)
        cards.append(f'''<figure class="rev reveal">
  <div class="rev-stars" role="img" aria-label="{r["stars"]} out of 5 stars">{star * r["stars"]}</div>
  <blockquote>{title}<div class="rev-body">{body}</div></blockquote><button type="button" class="rev-more-btn" aria-expanded="false">Read more</button>
  <figcaption><span class="rev-name">{name}</span><span class="rev-src">{src} · {E(r["date"])}</span></figcaption>
</figure>''')
    return f'''<section class="reviews theme-cream" id="reviews" aria-labelledby="reviews-title">
  <div class="wrap">
    <div class="rev-head"><div><h2 class="sec-title" id="reviews-title">{E(s["title"])}</h2></div><div class="rev-nav"><button type="button" class="rev-arrow" data-dir="-1" aria-label="Previous reviews"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg></button><button type="button" class="rev-arrow" data-dir="1" aria-label="Next reviews"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg></button></div></div>
    <div class="rev-grid" tabindex="0" aria-label="Reader reviews, scroll sideways">{"".join(cards)}</div>
    <div class="rev-bar" aria-hidden="true"><i></i></div><div class="btns rev-more"><a class="btn btn-blue" href="{E(href(s["href"]))}" target="_blank" rel="noopener" data-event="amazon_click" data-format="reviews" data-placement="book_reviews">{E(s["cta"])}</a></div>{f'<p class="rev-alt"><a href="{E(href(s["cta2_href"]))}" target="_blank" rel="noopener" data-event="goodreads_click" data-placement="book_reviews">{E(s["cta2"])}</a></p>' if s.get("cta2") else ""}
  </div>
  <script>function T(n,p){{document.dispatchEvent(new CustomEvent("tcp:track",{{detail:{{name:n,params:p}}}}))}}document.querySelectorAll(".rev").forEach(function(c){{var b=c.querySelector(".rev-body"),t=c.querySelector(".rev-more-btn");function chk(){{c.classList.toggle("long",!c.classList.contains("open")&&b.scrollHeight>b.clientHeight+2)}}t.addEventListener("click",function(){{c.classList.add("open");c.classList.remove("long");t.setAttribute("aria-expanded","true");T("review_read_more",{{reviewer:c.querySelector(".rev-name").textContent}})}});chk();addEventListener("resize",chk)}});(function(){{var g=document.querySelector(".rev-grid"),bs=document.querySelectorAll(".rev-arrow");var bar=document.querySelector(".rev-bar i");function st(){{bs[0].disabled=g.scrollLeft<4;bs[1].disabled=g.scrollLeft+g.clientWidth>=g.scrollWidth-4;var w=g.clientWidth/g.scrollWidth;bar.style.width=(w*100)+"%";bar.style.transform="translateX("+(g.scrollLeft/g.clientWidth*100)+"%)"}}var busy=0,target=0;function step(){{var c=g.querySelector(".rev");return c.offsetWidth+parseFloat(getComputedStyle(g).columnGap||24)}}function glide(to){{var max=g.scrollWidth-g.clientWidth;to=Math.max(0,Math.min(max,to));target=to;var from=g.scrollLeft,d=to-from;if(Math.abs(d)<1)return;if(matchMedia("(prefers-reduced-motion: reduce)").matches){{g.scrollLeft=to;return}}var t0=performance.now(),D=700,edge=(to<=0||to>=max);busy++;g.style.scrollSnapType="none";function ease(t){{var c1=edge?0:1.15,c3=c1+1;return 1+c3*Math.pow(t-1,3)+c1*Math.pow(t-1,2)}}function f(n){{var t=Math.min(1,(n-t0)/D);g.scrollLeft=from+d*ease(t);if(t<1&&target===to)requestAnimationFrame(f);else{{busy--;if(!busy)g.style.scrollSnapType=""}}}}requestAnimationFrame(f)}}bs.forEach(function(b){{b.addEventListener("click",function(){{var s=step(),base=busy?target:Math.round(g.scrollLeft/s)*s;glide(base+(+b.dataset.dir)*s);T("reviews_scroll",{{direction:+b.dataset.dir>0?"next":"previous"}})}})}});g.addEventListener("scroll",st,{{passive:true}});g.querySelectorAll(".rev").forEach(function(c,i){{c.style.setProperty("--i",i)}});if("IntersectionObserver" in window){{var io=new IntersectionObserver(function(es){{es.forEach(function(e){{if(e.isIntersecting&&g.querySelector(".rev.in"))e.target.classList.add("in");e.target.classList.toggle("off",e.intersectionRatio<.85)}})}},{{root:g,threshold:[0,.85,1]}});g.querySelectorAll(".rev").forEach(function(c){{io.observe(c)}})}}addEventListener("resize",st);st()}})();</script>
</section>'''


def s_inside(s):
    """Look inside: the first five pages, as on Kindle or as the printed page (same viewer idea as Enkuadre)."""
    n = len(s["pages"])
    imgs = "".join(f'<img class="ins-page{" on" if i == 0 else ""}" src="{E(pg["src"])}" alt="{E(pg["alt"])}" loading="{"eager" if i == 0 else "lazy"}" decoding="async">' for i, pg in enumerate(s["pages"]))
    dots = "".join(f'<button type="button" class="ins-dot{" on" if i == 0 else ""}" data-go="{i}" aria-label="Page {i + 1}"></button>' for i in range(n))
    arrow = lambda d, path, lbl: f'<button type="button" class="rev-arrow ins-arrow" data-step="{d}" aria-label="{lbl}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{path}"/></svg></button>'
    return f'''<section class="inside theme-cream" id="look-inside" aria-labelledby="inside-title">
  <div class="wrap ins-box" data-mode="kindle">
    <div class="ins-side">
      <h2 class="sec-title" id="inside-title">{E(s["title"])}</h2>
      <div class="ins-tabs" role="tablist" aria-label="Preview format"><button type="button" role="tab" class="ins-tab on" aria-selected="true" data-mode="kindle">{E(s["tabs"]["kindle"])}</button><button type="button" role="tab" class="ins-tab" aria-selected="false" data-mode="print">{E(s["tabs"]["print"])}</button></div>
      <p class="ins-cap"><span class="ins-cap-k">{E(s["captions"]["kindle"])}</span><span class="ins-cap-p">{E(s["captions"]["print"])}</span><br><span class="ins-num">Page 1 of {n}</span></p>
    </div>
    <div class="ins-card">
      <div class="ins-stage">{arrow(-1, "M15 5l-7 7 7 7", "Previous page")}
        <div class="ins-frame"><div class="ins-screen">{imgs}</div></div>
      {arrow(1, "M9 5l7 7-7 7", "Next page")}<div class="ins-dots">{dots}</div></div>
      {buttons(s.get("buttons"), "btn btn-blue")}
    </div>
  </div>
  <script>(function(){{function T(n,p){{document.dispatchEvent(new CustomEvent("tcp:track",{{detail:{{name:n,params:p}}}}))}}var PL=document.body.dataset.page||location.pathname.replace(/^.*\//,"")||"index.html",c=document.querySelector(".ins-box"),ps=c.querySelectorAll(".ins-page"),ds=c.querySelectorAll(".ins-dot"),num=c.querySelector(".ins-num"),ab=c.querySelectorAll(".ins-arrow"),n=ps.length,k=0;
  function go(i,dir){{i=Math.max(0,Math.min(n-1,i));if(i===k)return;var out=ps[k];out.classList.remove("on","in-l","in-r");out.classList.add(dir>0?"out-l":"out-r");setTimeout(function(){{out.classList.remove("out-l","out-r")}},600);k=i;ps[k].classList.remove("out-l","out-r");ps[k].classList.add("on",dir>0?"in-r":"in-l");ds.forEach(function(d,j){{d.classList.toggle("on",j===k)}});num.textContent="Page "+(k+1)+" of "+n;T("look_inside_page",{{page:k+1,mode:c.dataset.mode,placement:PL}});ab[0].disabled=k===0;ab[1].disabled=k===n-1}}
  ab.forEach(function(b){{b.addEventListener("click",function(){{go(k+(+b.dataset.step),+b.dataset.step)}})}});ds.forEach(function(d){{d.addEventListener("click",function(){{var i=+d.dataset.go;go(i,i>k?1:-1)}})}});ab[0].disabled=true;
  var x0=null;c.addEventListener("touchstart",function(e){{x0=e.touches[0].clientX}},{{passive:true}});c.addEventListener("touchend",function(e){{if(x0===null)return;var dx=e.changedTouches[0].clientX-x0;if(Math.abs(dx)>40)go(k+(dx<0?1:-1),dx<0?1:-1);x0=null}});
  c.addEventListener("keydown",function(e){{if(e.key==="ArrowRight")go(k+1,1);if(e.key==="ArrowLeft")go(k-1,-1)}});
  document.querySelectorAll(".ins-tab").forEach(function(t){{t.addEventListener("click",function(){{c.dataset.mode=t.dataset.mode;T("look_inside_mode",{{mode:t.dataset.mode,placement:PL}});document.querySelectorAll(".ins-tab").forEach(function(u){{var on=u===t;u.classList.toggle("on",on);u.setAttribute("aria-selected",on)}})}})}})}})();</script>
</section>'''


RENDER = {"hero": s_hero, "marquee": s_marquee, "split": s_split, "cards": s_cards, "protocol": s_protocol,
          "feature": s_feature, "services": s_services, "cta": s_cta, "page-hero": s_page_hero,
          "products": s_products, "accordion": s_accordion, "founder": s_founder, "statement": s_statement,
          "service": s_service, "contact": s_contact, "legal": s_legal, "trusted": s_trusted, "waitlist": s_waitlist, "waitlist-flow": s_waitlist_flow, "store": s_store, "reviews": s_reviews, "inside": s_inside,
          "story": s_story, "pillars": s_pillars, "book3d": s_book3d, "days": s_days, "founder2": s_founder2, "finale": s_finale}


# ---------- page shell ----------
def header(current):
    cur = ' aria-current="page"'
    links = "".join(
        f'<a href="{E(n["href"])}"{cur if n["href"] == current else ""}>{E(n["label"])}</a>'
        for n in SITE["nav"])
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="site-header" id="top">
  <div class="wrap header-inner">
    <a class="logo" href="index.html" aria-label="The Clarity Protocol, home"><svg class="logo-svg" viewBox="0 0 500 500" width="64" height="64" aria-hidden="true"><path fill="currentColor" d="M68.2484 85.5246V98.4185H42.405V165H27.7882V98.4185H1.94481V85.5246H68.2484ZM90.4549 132.348V165H76.5051V82.7458H90.4549V121.789C93.2338 109.284 101.181 102.059 112.602 102.059C126.163 102.059 133.916 112.313 133.916 130.07V165H119.966V131.459C119.966 120.094 115.409 114.397 106.155 114.397C96.2627 114.397 90.4549 120.9 90.4549 132.348ZM189.487 144.464H202.936C199.685 158.303 188.792 166.667 174.175 166.667C155.918 166.667 143.635 153.634 143.635 134.294C143.635 115.008 155.779 102.059 173.842 102.059C191.654 102.059 203.214 114.675 203.214 134.155C203.214 135.6 203.158 137.017 202.992 138.601H157.418C158.586 148.799 164.894 154.913 174.536 154.913C181.845 154.913 186.763 151.384 189.487 144.464ZM157.613 128.597H189.403C187.93 118.899 182.567 113.702 173.897 113.702C165.005 113.702 159.141 119.204 157.613 128.597ZM19.1182 240.262C19.1182 258.297 27.7604 268.718 42.5161 268.718C54.3541 268.718 61.7458 261.854 64.1635 248.599H78.7247C75.5568 269.19 61.9404 281.667 42.4884 281.667C20.0074 281.667 4.44578 265.05 4.44578 240.262C4.44578 215.475 20.0074 198.857 42.4884 198.857C61.9404 198.857 75.5568 211.334 78.7247 231.926H64.1635C61.7458 218.671 54.3541 211.807 42.5161 211.807C27.7604 211.807 19.1182 222.228 19.1182 240.262ZM103.915 197.746V280H89.9652V197.746H103.915ZM115.366 240.624C115.366 226.146 126.37 217.059 144.043 217.059C162.467 217.059 173.472 226.952 173.472 243.653V280H159.522V263.938C156.66 274.942 147.6 281.667 135.151 281.667C122.174 281.667 113.559 274.359 113.559 263.382C113.559 251.989 122.869 245.07 138.236 245.07H159.522V243.653C159.522 234.399 153.547 228.702 143.766 228.702C133.817 228.702 129.288 233.371 129.288 240.624H115.366ZM159.522 254.851H139.042C131.455 254.851 127.454 257.463 127.454 262.438C127.454 267.662 131.9 270.58 139.931 270.58C151.324 270.58 159.522 264.716 159.522 256.602V254.851ZM198.509 250.822V280H184.559V218.726H198.509V239.151C201.038 226.479 208.152 218.726 220.629 218.726H223.852V231.926H219.239C203.455 231.926 198.509 237.984 198.509 250.822ZM247.874 197.746V211.974H233.479V197.746H247.874ZM247.651 218.726V280H233.702V218.726H247.651ZM298.73 279.528C293.756 280.945 289.366 281.64 285.531 281.64C272.665 281.64 265.829 273.887 265.829 258.881V230.064H257.826V218.726H265.829V204.61H279.779V218.726H298.73V230.064H279.779V258.908C279.779 266.495 282.474 269.941 288.588 269.941C291.005 269.941 294.284 269.413 298.73 268.245V279.528ZM354.6 218.726H368.856L344.457 282.807C339.261 296.59 330.591 302.731 316.669 302.731C314.39 302.731 312.056 302.537 309.722 302.175V290.532C311.973 290.838 313.862 290.976 315.585 290.976C322.81 290.976 327.228 288.448 329.813 282.501L329.952 282.084L306.192 218.726H320.781L337.566 268.468L354.6 218.726ZM5.27944 395V315.525H42.5161C59.8007 315.525 71.9443 326.279 71.9443 341.563C71.9443 356.874 59.7451 367.712 42.5161 367.712H19.8962V395H5.27944ZM19.8962 355.04H41.5713C51.2696 355.04 57.3275 349.871 57.3275 341.563C57.3275 333.309 51.3529 328.196 41.7659 328.196H19.8962V355.04ZM96.6422 365.822V395H82.6924V333.726H96.6422V354.151C99.171 341.479 106.285 333.726 118.762 333.726H121.985V346.926H117.373C101.589 346.926 96.6422 352.984 96.6422 365.822ZM128.547 364.349C128.547 344.897 140.913 332.059 159.059 332.059C177.205 332.059 189.571 344.897 189.571 364.349C189.571 383.801 177.177 396.667 159.059 396.667C140.913 396.667 128.547 383.801 128.547 364.349ZM142.552 364.349C142.552 376.854 148.777 384.329 159.087 384.329C169.368 384.329 175.565 376.882 175.565 364.349C175.565 351.817 169.368 344.397 159.087 344.397C148.777 344.397 142.552 351.844 142.552 364.349ZM237.569 394.528C232.595 395.945 228.205 396.64 224.37 396.64C211.504 396.64 204.668 388.887 204.668 373.881V345.064H196.665V333.726H204.668V319.61H218.618V333.726H237.569V345.064H218.618V373.908C218.618 381.495 221.313 384.941 227.427 384.941C229.844 384.941 233.123 384.413 237.569 383.245V394.528ZM244.2 364.349C244.2 344.897 256.566 332.059 274.711 332.059C292.857 332.059 305.223 344.897 305.223 364.349C305.223 383.801 292.83 396.667 274.711 396.667C256.566 396.667 244.2 383.801 244.2 364.349ZM258.205 364.349C258.205 376.854 264.43 384.329 274.739 384.329C285.021 384.329 291.218 376.882 291.218 364.349C291.218 351.817 285.021 344.397 274.739 344.397C264.43 344.397 258.205 351.844 258.205 364.349ZM327.863 364.349C327.863 376.854 334.088 384.329 344.397 384.329C353.262 384.329 357.931 378.716 359.32 371.352H373.242C371.38 385.885 360.793 396.667 344.37 396.667C326.251 396.667 313.858 383.801 313.858 364.349C313.858 344.897 326.224 332.059 344.37 332.059C360.793 332.059 371.38 342.813 373.242 357.374H359.32C357.958 350.01 353.29 344.397 344.397 344.397C334.088 344.397 327.863 351.844 327.863 364.349ZM381.888 364.349C381.888 344.897 394.254 332.059 412.4 332.059C430.546 332.059 442.911 344.897 442.911 364.349C442.911 383.801 430.518 396.667 412.4 396.667C394.254 396.667 381.888 383.801 381.888 364.349ZM395.893 364.349C395.893 376.854 402.118 384.329 412.427 384.329C422.709 384.329 428.906 376.882 428.906 364.349C428.906 351.817 422.709 344.397 412.427 344.397C402.118 344.397 395.893 351.844 395.893 364.349ZM466.83 312.746V395H452.88V312.746H466.83Z"/><defs><radialGradient id="dotGlow"><stop offset="0" stop-color="#F8971F" stop-opacity="1"/><stop offset=".45" stop-color="#F8971F" stop-opacity=".55"/><stop offset="1" stop-color="#F8971F" stop-opacity="0"/></radialGradient></defs><circle class="logo-glow" cx="486.26" cy="386.77" r="60" fill="url(#dotGlow)"/><circle class="logo-dot" cx="486.26" cy="386.77" r="8.6"/></svg></a>
    <nav class="nav" id="nav" aria-label="Main">{links}{button(SITE.get("nav_cta"), "btn btn-light btn-sm")}</nav>
    {button(dict(SITE["nav_cta"], placement="header_mobile"), "btn btn-light btn-sm head-cta") if SITE.get("nav_cta") else ""}
    <button class="nav-toggle" type="button" aria-controls="nav" aria-expanded="false" aria-label="Open menu"><span></span><span></span></button>
  </div>
</header>'''


def credits_html(f):
    """Footer credits; the studio name links to its site (JNPR Club)."""
    if f.get("credits_logo"):
        lg = f["credits_logo"]
        aria = "" if lg.get("text") else ' aria-label="' + E(lg["label"]) + '"'
        txt = ("<span>" + E(lg["text"]) + "</span>") if lg.get("text") else ""
        return (f'<a class="credit-logo" href="{E(lg["href"])}" target="_blank" rel="noopener" data-event="credit_click" data-placement="footer"{aria}>'
                f'<img src="{E(lg["src"])}" alt="" width="57" height="14">{txt}</a> <span class="credit-after">{E(lg["after"])}</span>')
    txt, cl = E(f["credits"]), f.get("credits_link")
    if cl and E(cl["text"]) in txt:
        txt = txt.replace(E(cl["text"]), f'<a class="credit-link" href="{E(cl["href"])}" target="_blank" rel="noopener">{E(cl["text"])}</a>', 1)
    return txt


def footer():
    f = SITE["footer"]
    nav = "".join(f'<a href="{E(n["href"])}">{E(n["label"])}</a>' for n in SITE["nav"])
    return f'''<footer class="site-footer theme-blue">
  <div class="wrap footer-grid">
    <div><svg class="footer-logo logo-anim" role="img" aria-label="The Clarity Protocol" viewBox="0 0 500 500" width="120" height="120"><path fill="currentColor" d="M68.2484 85.5246V98.4185H42.405V165H27.7882V98.4185H1.94481V85.5246H68.2484ZM90.4549 132.348V165H76.5051V82.7458H90.4549V121.789C93.2338 109.284 101.181 102.059 112.602 102.059C126.163 102.059 133.916 112.313 133.916 130.07V165H119.966V131.459C119.966 120.094 115.409 114.397 106.155 114.397C96.2627 114.397 90.4549 120.9 90.4549 132.348ZM189.487 144.464H202.936C199.685 158.303 188.792 166.667 174.175 166.667C155.918 166.667 143.635 153.634 143.635 134.294C143.635 115.008 155.779 102.059 173.842 102.059C191.654 102.059 203.214 114.675 203.214 134.155C203.214 135.6 203.158 137.017 202.992 138.601H157.418C158.586 148.799 164.894 154.913 174.536 154.913C181.845 154.913 186.763 151.384 189.487 144.464ZM157.613 128.597H189.403C187.93 118.899 182.567 113.702 173.897 113.702C165.005 113.702 159.141 119.204 157.613 128.597ZM19.1182 240.262C19.1182 258.297 27.7604 268.718 42.5161 268.718C54.3541 268.718 61.7458 261.854 64.1635 248.599H78.7247C75.5568 269.19 61.9404 281.667 42.4884 281.667C20.0074 281.667 4.44578 265.05 4.44578 240.262C4.44578 215.475 20.0074 198.857 42.4884 198.857C61.9404 198.857 75.5568 211.334 78.7247 231.926H64.1635C61.7458 218.671 54.3541 211.807 42.5161 211.807C27.7604 211.807 19.1182 222.228 19.1182 240.262ZM103.915 197.746V280H89.9652V197.746H103.915ZM115.366 240.624C115.366 226.146 126.37 217.059 144.043 217.059C162.467 217.059 173.472 226.952 173.472 243.653V280H159.522V263.938C156.66 274.942 147.6 281.667 135.151 281.667C122.174 281.667 113.559 274.359 113.559 263.382C113.559 251.989 122.869 245.07 138.236 245.07H159.522V243.653C159.522 234.399 153.547 228.702 143.766 228.702C133.817 228.702 129.288 233.371 129.288 240.624H115.366ZM159.522 254.851H139.042C131.455 254.851 127.454 257.463 127.454 262.438C127.454 267.662 131.9 270.58 139.931 270.58C151.324 270.58 159.522 264.716 159.522 256.602V254.851ZM198.509 250.822V280H184.559V218.726H198.509V239.151C201.038 226.479 208.152 218.726 220.629 218.726H223.852V231.926H219.239C203.455 231.926 198.509 237.984 198.509 250.822ZM247.874 197.746V211.974H233.479V197.746H247.874ZM247.651 218.726V280H233.702V218.726H247.651ZM298.73 279.528C293.756 280.945 289.366 281.64 285.531 281.64C272.665 281.64 265.829 273.887 265.829 258.881V230.064H257.826V218.726H265.829V204.61H279.779V218.726H298.73V230.064H279.779V258.908C279.779 266.495 282.474 269.941 288.588 269.941C291.005 269.941 294.284 269.413 298.73 268.245V279.528ZM354.6 218.726H368.856L344.457 282.807C339.261 296.59 330.591 302.731 316.669 302.731C314.39 302.731 312.056 302.537 309.722 302.175V290.532C311.973 290.838 313.862 290.976 315.585 290.976C322.81 290.976 327.228 288.448 329.813 282.501L329.952 282.084L306.192 218.726H320.781L337.566 268.468L354.6 218.726ZM5.27944 395V315.525H42.5161C59.8007 315.525 71.9443 326.279 71.9443 341.563C71.9443 356.874 59.7451 367.712 42.5161 367.712H19.8962V395H5.27944ZM19.8962 355.04H41.5713C51.2696 355.04 57.3275 349.871 57.3275 341.563C57.3275 333.309 51.3529 328.196 41.7659 328.196H19.8962V355.04ZM96.6422 365.822V395H82.6924V333.726H96.6422V354.151C99.171 341.479 106.285 333.726 118.762 333.726H121.985V346.926H117.373C101.589 346.926 96.6422 352.984 96.6422 365.822ZM128.547 364.349C128.547 344.897 140.913 332.059 159.059 332.059C177.205 332.059 189.571 344.897 189.571 364.349C189.571 383.801 177.177 396.667 159.059 396.667C140.913 396.667 128.547 383.801 128.547 364.349ZM142.552 364.349C142.552 376.854 148.777 384.329 159.087 384.329C169.368 384.329 175.565 376.882 175.565 364.349C175.565 351.817 169.368 344.397 159.087 344.397C148.777 344.397 142.552 351.844 142.552 364.349ZM237.569 394.528C232.595 395.945 228.205 396.64 224.37 396.64C211.504 396.64 204.668 388.887 204.668 373.881V345.064H196.665V333.726H204.668V319.61H218.618V333.726H237.569V345.064H218.618V373.908C218.618 381.495 221.313 384.941 227.427 384.941C229.844 384.941 233.123 384.413 237.569 383.245V394.528ZM244.2 364.349C244.2 344.897 256.566 332.059 274.711 332.059C292.857 332.059 305.223 344.897 305.223 364.349C305.223 383.801 292.83 396.667 274.711 396.667C256.566 396.667 244.2 383.801 244.2 364.349ZM258.205 364.349C258.205 376.854 264.43 384.329 274.739 384.329C285.021 384.329 291.218 376.882 291.218 364.349C291.218 351.817 285.021 344.397 274.739 344.397C264.43 344.397 258.205 351.844 258.205 364.349ZM327.863 364.349C327.863 376.854 334.088 384.329 344.397 384.329C353.262 384.329 357.931 378.716 359.32 371.352H373.242C371.38 385.885 360.793 396.667 344.37 396.667C326.251 396.667 313.858 383.801 313.858 364.349C313.858 344.897 326.224 332.059 344.37 332.059C360.793 332.059 371.38 342.813 373.242 357.374H359.32C357.958 350.01 353.29 344.397 344.397 344.397C334.088 344.397 327.863 351.844 327.863 364.349ZM381.888 364.349C381.888 344.897 394.254 332.059 412.4 332.059C430.546 332.059 442.911 344.897 442.911 364.349C442.911 383.801 430.518 396.667 412.4 396.667C394.254 396.667 381.888 383.801 381.888 364.349ZM395.893 364.349C395.893 376.854 402.118 384.329 412.427 384.329C422.709 384.329 428.906 376.882 428.906 364.349C428.906 351.817 422.709 344.397 412.427 344.397C402.118 344.397 395.893 351.844 395.893 364.349ZM466.83 312.746V395H452.88V312.746H466.83Z"/><defs><radialGradient id="dotGlowF"><stop offset="0" stop-color="#F8971F" stop-opacity="1"/><stop offset=".45" stop-color="#F8971F" stop-opacity=".55"/><stop offset="1" stop-color="#F8971F" stop-opacity="0"/></radialGradient></defs><circle class="logo-glow" cx="486.26" cy="386.77" r="60" fill="url(#dotGlowF)"/><circle class="logo-dot" cx="486.26" cy="386.77" r="8.6"/></svg></div>
    <nav class="footer-nav" aria-label="Footer">{nav}</nav>
    <div class="footer-social">
      <a href="{E(LINKS["linkedin"])}" target="_blank" rel="noopener">LinkedIn</a>
      <a href="{E(LINKS["substack_profile"])}" target="_blank" rel="noopener">Substack</a>
      <a href="{E(LINKS["amazon_author"])}" target="_blank" rel="noopener">Amazon</a>
      <a href="{E(LINKS["goodreads_author"])}" target="_blank" rel="noopener">Goodreads</a>
      <a href="privacy.html">{E(f["privacy_label"])}</a>
    </div>
  </div>
  <div class="wrap footer-bottom"><p>{credits_html(f)}</p><p>{E(f["amazon_note"])}{cookie_link()}</p></div>
</footer><script>(function(){{var l=document.querySelector(".footer-logo.logo-anim");if(!l)return;if(!("IntersectionObserver" in window)){{l.classList.add("play");return}}var t=null;function play(){{l.classList.remove("play");requestAnimationFrame(function(){{requestAnimationFrame(function(){{l.classList.add("play")}})}})}}var io=new IntersectionObserver(function(es){{if(es[0].isIntersecting){{if(!t){{play();t=setInterval(play,5000)}}}}else if(t){{clearInterval(t);t=null}}}},{{threshold:.6}});io.observe(l)}})();</script>{cookie_banner()}'''


# ---------- consent, security and SEO ----------
AN = SITE.get("analytics", {})
TRACKING = bool(AN.get("ga4_id") or AN.get("clarity_id"))
FORM_HOST = "https://api.web3forms.com"
CSP = ("default-src 'self'; "
       "script-src 'self' 'unsafe-inline' https://www.googletagmanager.com https://www.clarity.ms https://*.clarity.ms; "
       "style-src 'self' 'unsafe-inline'; font-src 'self'; "
       "img-src 'self' data: https://*.google-analytics.com https://*.googletagmanager.com https://*.clarity.ms https://c.bing.com; "
       f"connect-src 'self' {FORM_HOST} https://*.google-analytics.com https://*.analytics.google.com https://*.googletagmanager.com https://*.clarity.ms https://c.bing.com; "
       f"form-action 'self' {FORM_HOST}; base-uri 'self'; object-src 'none'; frame-src 'none'; upgrade-insecure-requests")


def cookie_link():
    return f' <button type="button" class="ck-link" data-cookie-settings>{E(SITE["cookie"]["settings"])}</button>' if TRACKING else ""


def cookie_banner():
    if not TRACKING:
        return ""
    c = dict(SITE["cookie"])
    if not AN.get("clarity_id"):
        c["text"] = c.get("text_ga_only", c["text"])  # Clarity not connected yet: don't mention it
    return f'''
<div class="cookie" id="cookie" role="region" aria-label="Cookie notice"><p>{E(c["text"])} <a href="privacy.html">Privacy</a></p>
  <div class="ck-b"><button type="button" class="btn btn-light btn-sm" data-c="no">{E(c["decline"])}</button><button type="button" class="btn btn-light btn-sm" data-c="yes">{E(c["accept"])}</button></div></div>
<script>try{{if(!localStorage.getItem("tcp-consent"))document.getElementById("cookie").classList.add("show")}}catch(e){{}}</script>'''


def json_ld(p):
    pia = {"@type": "Person", "@id": SITE["url"] + "/#pia", "name": "Pia Miriam", "url": SITE["url"] + "/",
           "sameAs": [LINKS["linkedin"], LINKS["substack_profile"], LINKS["substack"], LINKS["goodreads_author"], LINKS["amazon_author"]],
           "jobTitle": "Author and health writer", "image": SITE["url"] + "/assets/img/pia.jpg",
           "description": "Pia Miriam is a health and nutrition writer and the author of The Clarity Protocol. She writes evidence-based, fact-checked articles, newsletters and supplement explainers for brands and publications, and the Substack newsletter Feed Your Brain.",
           "knowsAbout": ["Nutrition", "Brain health", "Gut health", "Blood sugar", "Supplements", "Health writing", "Wellbeing"],
           "hasOccupation": {"@type": "Occupation", "name": "Health and nutrition writer"}}
    graph = [{"@type": "WebSite", "@id": SITE["url"] + "/#site", "name": SITE["name"], "alternateName": "The Clarity Protocol by Pia Miriam", "url": SITE["url"] + "/", "inLanguage": "en-GB", **({"about": {"@id": SITE["url"] + "/#book"}} if p["file"] in ("index.html", "book.html") else {}),
              "description": SITE["description"], "publisher": {"@id": SITE["url"] + "/#pia"}}, pia]
    if p["file"] == "work-with-me.html":  # what Pia can be hired for
        graph.append({"@type": "Service", "name": "Health writing for businesses", "serviceType": "Health and nutrition writing",
                      "provider": {"@id": SITE["url"] + "/#pia"}, "areaServed": "Worldwide", "url": SITE["url"] + "/work-with-me.html",
                      "description": "Researched, fact-checked health and wellbeing writing in plain English, adapted to your brand's voice: articles and blog posts, newsletters, supplement and ingredient explainers, guides and recipes, editing and proofreading."})
    if p["file"] in ("index.html", "book.html"):
        graph.append({"@type": "Book", "@id": SITE["url"] + "/#book", "alternateName": "The Clarity Protocol", "name": "The Clarity Protocol: A Nutrition System for Productivity, Resilience & Longevity",
                      "author": {"@id": SITE["url"] + "/#pia"}, "editor": {"@type": "Person", "name": "Mariana Ortega", "url": "https://jnpr-club.com", "jobTitle": "Editor and designer"}, "url": SITE["url"] + "/book.html", "image": SITE["url"] + "/assets/img/cover-front.jpg",
                      "description": "A practical guide to thinking clearly, sustaining energy and supporting long-term brain performance through simple, effective nutrition. By Pia Miriam.",
                      "inLanguage": "en-GB", "genre": "Health & Nutrition", "sameAs": ["https://www.goodreads.com/book/show/254942907", "https://www.goodreads.com/book/show/254932198"],
                      "workExample": [
                          {"@type": "Book", "bookFormat": "https://schema.org/Hardcover", "url": LINKS["amazon_hardcover"]},
                          {"@type": "Book", "bookFormat": "https://schema.org/EBook", "url": LINKS["amazon_kindle"]}]})
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def web_app_manifest():
    """Lets phones install the site like an app ("Add to Home Screen" / "Install app"): own icon, full screen, brand blue."""
    m = {"name": "The Clarity Protocol", "short_name": "Clarity", "description": SITE["description"],
         "start_url": "/?utm_source=web_app&utm_medium=pwa&utm_campaign=home_screen", "scope": "/", "display": "standalone",
         "background_color": "#0001F1", "theme_color": "#0001F1", "lang": "en-GB",
         "icons": [{"src": "/assets/img/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                   {"src": "/assets/img/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
                   {"src": "/assets/img/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}
    (DIST / "manifest.webmanifest").write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n")


def seo_files(pages):
    urls = [SITE["url"] + "/" + ("" if p["file"] == "index.html" else p["file"].replace("index.html", ""))
            for p in pages if not p.get("noindex")]
    # lastmod: the date a page's rendered HTML last really changed (cache-busting ?v= ignored),
    # kept in content/lastmod.json so it only moves when the page itself changes.
    import hashlib, datetime, re as _re
    lm_path = ROOT / "content" / "lastmod.json"
    lm = json.loads(lm_path.read_text()) if lm_path.exists() else {}
    today = datetime.date.today().isoformat()
    dates = []
    for p in pages:
        if p.get("noindex"):
            continue
        html = (DIST / p["file"]).read_text()
        h = hashlib.sha1(_re.sub(r"\?v=[0-9a-f]+", "", html).encode()).hexdigest()[:12]
        rec = lm.get(p["file"])
        if not rec or rec.get("hash") != h:
            rec = {"hash": h, "date": today}
            lm[p["file"]] = rec
        dates.append(rec["date"])
    lm_path.write_text(json.dumps(lm, indent=2, sort_keys=True) + "\n")
    (DIST / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"  <url><loc>{E(u)}</loc><lastmod>{d}</lastmod></url>\n" for u, d in zip(urls, dates)) + "</urlset>\n")
    # Everyone is welcome, AI search and answer engines included (Pia wants maximum visibility, 2026-11-29)
    bots = ["Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
            "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot", "Applebot-Extended", "DuckDuckBot", "CCBot", "Meta-ExternalAgent"]
    (DIST / "robots.txt").write_text("".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots)
                                     + f"User-agent: *\nAllow: /\n\nSitemap: {SITE['url']}/sitemap.xml\n")
    home = next(p for p in pages if p["file"] == "index.html")
    lines = [f"# {SITE['name']}", "", f"> {SITE['description']}", "",
             home["description"], "",
             "## Pages"]
    lines += [f"- [{p['title'].split(' | ')[0]}]({SITE['url']}/{'' if p['file'] == 'index.html' else p['file'].replace('index.html', '')}): {p.get('description', '')}"
              for p in pages if not p.get("noindex")]
    lines += ["", "## Hire Pia Miriam",
              "Pia Miriam is a health and nutrition writer. She writes researched, fact-checked articles, newsletters, supplement and ingredient explainers, guides and recipes for brands and publications, in plain English and in the brand's voice. She also edits and proofreads health content.",
              f"- Services: {SITE['url']}/work-with-me.html", f"- Contact: {SITE['url']}/contact.html",
              f"- Writing samples (Feed Your Brain on Substack): {LINKS['substack']}"]
    lines += ["", "## Links", f"- Book on Amazon (hardcover): {LINKS['amazon_hardcover']}", f"- Book on Amazon (Kindle): {LINKS['amazon_kindle']}", f"- Pia Miriam's author page on Amazon: {LINKS['amazon_author']}", "- Pia Miriam on Goodreads: " + LINKS["goodreads_author"],
              f"- Substack, Feed Your Brain: {LINKS['substack']}", f"- LinkedIn: {LINKS['linkedin']}", "",
              "Pia Miriam is not a doctor or certified health practitioner. The content is general information, not medical advice."]
    (DIST / "llms.txt").write_text("\n".join(lines) + "\n")


GLOW_POS = {"glow glow-run": ("0.5", "0.86", "0.167"), "glow": ("0.5", "0.3", "0.167"), "glow glow-left": ("0.14", "0.6", "0.167"), "glow glow-right": ("0.86", "0.4", "0.167")}


def add_fx(body):
    def rep(m):
        x, y, sz = GLOW_POS.get(m.group(1), GLOW_POS["glow"])
        return f'<canvas class="fx" data-x="{x}" data-y="{y}" data-size="{sz}" aria-hidden="true"></canvas>' + m.group(0)
    return re.sub(r'<div class="(glow(?: glow-left| glow-right| glow-run)?)" aria-hidden="true"></div>', rep, body)


def asset_version():
    """Short hash of the CSS and JS, added to their URLs so browsers never use an old cached copy."""
    import hashlib
    h = hashlib.sha1()
    for f in ["styles/site.css", "scripts/site.js", "scripts/fx.js", "scripts/analytics.js", "scripts/story.js"]:
        h.update((ROOT / f).read_bytes())
    return h.hexdigest()[:8]


V = None


def page(p, articles):
    def one(s):
        out = s_articles(s, articles) if s["type"] == "articles" else RENDER[s["type"]](s)
        if s.get("run"):  # part of one continuous blue area: its own light is removed
            out = re.sub(r'<div class="glow[^"]*" aria-hidden="true"></div>', "", out)
        return out
    parts, i, S = [], 0, p["sections"]
    while i < len(S):
        if S[i].get("run"):
            j = i
            while j < len(S) and S[j].get("run"):
                j += 1
            # Pia, 2026-11-25: one light ball for the whole blue area, never two or three
            parts.append('<div class="blue-run"><div class="glow glow-run" aria-hidden="true"></div>' + "".join(one(x) for x in S[i:j]) + "</div>")
            i = j
        else:
            parts.append(one(S[i])); i += 1
    body = "".join(parts)
    body = add_fx(body)
    canon = SITE["url"] + "/" + ("" if p["file"] == "index.html" else p["file"].removesuffix("index.html"))
    robots = '<meta name="robots" content="noindex">' if p.get("noindex") else ""
    base = '\n<base href="' + "../" * p["file"].count("/") + '">' if "/" in p["file"] else ""
    if p.get("root_base"):
        base = '\n<base href="/">'  # 404 page: links must work from any missing URL
    return f'''<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="referrer" content="strict-origin-when-cross-origin">{base}
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>(function(d){{d.classList.add("js");addEventListener("load",function(){{if(!window.TCPJS)d.classList.remove("js")}})}})(document.documentElement)</script>
<title>{E(p["title"])}</title>
<meta name="description" content="{E(p.get("description", SITE["description"]))}">
{"" if p.get("root_base") else chr(60)+'link rel="canonical" href="'+E(canon)+'">'}{robots}
<meta property="og:type" content="website"><meta property="og:title" content="{E(p["title"])}">
<meta property="og:description" content="{E(p.get("description", SITE["description"]))}">
<meta property="og:url" content="{E(canon)}"><meta property="og:site_name" content="{E(SITE["name"])}">
<meta property="og:image" content="{E(SITE["url"])}/assets/img/og.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:locale" content="en_GB">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(p["title"])}"><meta name="twitter:description" content="{E(p.get("description", SITE["description"]))}"><meta name="twitter:image" content="{E(SITE["url"])}/assets/img/og.jpg">
{json_ld(p)}
<meta name="theme-color" content="#0001F1">
<link rel="icon" href="assets/img/favicon.svg" type="image/svg+xml"><link rel="icon" href="assets/img/favicon.png" type="image/png" sizes="64x64"><link rel="apple-touch-icon" href="assets/img/apple-touch-icon.png">
<link rel="manifest" href="manifest.webmanifest"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent"><meta name="apple-mobile-web-app-title" content="Clarity">
<link rel="preload" href="assets/fonts/nohemi-500.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="assets/fonts/opensans-var.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="styles/site.css?v={V}">
</head>
<body{' class="light-top"' if p["sections"] and p["sections"][0].get("theme", "blue" if p["sections"][0]["type"] in ("hero", "page-hero") else "cream") != "blue" else ''}>
{header(p["file"])}
<main id="main">
{body}
</main>
{footer()}
<script src="scripts/site.js?v={V}" defer></script>
<script src="scripts/fx.js?v={V}" defer></script>
<script src="scripts/story.js?v={V}" defer></script>
<script src="scripts/analytics.js?v={V}" data-ga="{E(AN.get("ga4_id", ""))}" data-clarity="{E(AN.get("clarity_id", ""))}" defer></script>
</body>
</html>
'''


def main():
    global V
    V = asset_version()
    articles = substack_articles()
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    for d in ("assets", "styles"):
        shutil.copytree(ROOT / d, DIST / d)
    (DIST / "scripts").mkdir()
    for js in ("site.js", "fx.js", "analytics.js", "story.js"):
        shutil.copy(ROOT / "scripts" / js, DIST / "scripts" / js)
    for f in ["CNAME", "favicon.ico", "googlef8ef468d9926e8e1.html", "googlec9d0b7ba115b5def.html"] + [x.name for x in ROOT.glob("*.txt") if len(x.stem) == 32]:
        if (ROOT / f).exists():
            shutil.copy(ROOT / f, DIST / f)
    # 07/12: old links (Substack profile) point to /join-the-waitlist; send them to the real page
    for old, new in {"join-the-waitlist": "/waitlist.html"}.items():
        (DIST / old).mkdir(parents=True, exist_ok=True)
        (DIST / old / "index.html").write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Join the waitlist | The Clarity Protocol</title><meta name="robots" content="noindex"><link rel="canonical" href="{SITE["url"]}{new}"><meta http-equiv="refresh" content="0; url={new}"></head><body><p><a href="{new}">Join the waitlist</a></p></body></html>\n')
    pages = []
    for pf in sorted((CONTENT / "pages").glob("*.json")):
        p = json.loads(pf.read_text())
        pages.append(p)
        out = DIST / p["file"]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(new_tab_notice(page(p, articles)))
        print("  built", p["file"])
    seo_files([p for p in pages if p["file"] != "404.html"])
    web_app_manifest()
    (DIST / ".nojekyll").write_text("")
    print(f"Done: {len(articles)} Substack articles available.")


if __name__ == "__main__":
    main()
