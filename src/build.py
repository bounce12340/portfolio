#!/usr/bin/env python3
"""Static site builder for the portfolio (stdlib only).

Usage:
    python3 -I /home/claude/portfolio/build.py [--content DIR] [--out DIR]

Reads  <script dir>/index.html (template; the inline dictionary `I` with zh/en/ja is
parsed out of it) plus <content>/faq.json, courses.json, articles.json (all optional).
Writes a fully pre-rendered, multilingual static site into <out> (default <script dir>/dist).

The public contact address is not hard-coded here: it is taken from the environment
variable PORTFOLIO_CONTACT_EMAIL if set, otherwise from the mailto link already present
in the index.html template.
"""
import argparse
import html as htmllib
import json
import os
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

BASE = "https://joshtsai-portfolio.contextneedle.com"
MAIL = ""  # resolved at runtime (see module docstring)
GITHUB = "https://github.com/bounce12340"
INSTAGRAM = "https://www.instagram.com/bounce12340/"
THREADS = "https://www.threads.com/@bounce12340"
LANGS = ["zh", "en", "ja"]
HTML_LANG = {"zh": "zh-Hant-TW", "en": "en", "ja": "ja"}
HREFLANG = {"zh": "zh-Hant", "en": "en", "ja": "ja"}
OG_LOCALE = {"zh": "zh_TW", "en": "en_US", "ja": "ja_JP"}
PREFIX = {"zh": "", "en": "/en", "ja": "/ja"}
PERSON_ID = BASE + "/#person"
FORBIDDEN = ["天義", "UIC", "施政島", "蔣萬安", "市長"]

SRC_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------- per-language constants
UI = {
    "zh": {
        "nFaq": "常見問題", "faqH": "常見問題", "faqP": "關於授課、合作與背景的常見問題。",
        "artH": "文章", "artP": "AI、法規與教學實作的文章。",
        "more": "了解課程內容 →", "courses": "課程", "home": "首頁", "articles": "文章",
        "aud": "適合對象", "fmt": "課程形式", "out": "學習成果", "outline": "課程大綱", "notes": "備註",
        "ctaH": "想為你的團隊開設這門課？", "ctaB": "可依單位需求客製內容與時數，實體或線上皆可。",
        "others": "其他課程", "back": "← 回到作品集", "bc": "導覽路徑", "published": "發布日期",
        "title": "Josh Tsai｜醫藥法規 × AI 講師與開發者作品集",
        "desc": "Josh Tsai，外商醫藥法規經理與 AI 講師。Eli Lilly 企業 AI 課程講師、OPEN LAB 2026 AI Build Challenge 第四名，3 款 App 上架 App Store。提供 AI Agent、Claude Code 與 AI 研究方法授課。",
        "ogAlt": "Josh Tsai｜法規 × AI 講師作品集：OPEN LAB 2026 第 4 名、3 款 App Store App、8 門 AI 課程",
        "job": "外商醫藥法規經理",
        "cred": "iPAS AI 應用規劃師（初級）",
        "credOrg": "經濟部（iPAS 經濟部產業人才能力鑑定）",
        "site": "Josh Tsai 作品集",
        "bluegreen": "1v1 政治諷刺卡牌對戰遊戲，參加 AI 郵報年會 OPEN LAB 2026 AI Build Challenge，獲得第四名。",
        "topicRe": "主題：",
    },
    "en": {
        "nFaq": "FAQ", "faqH": "FAQ", "faqP": "Common questions about teaching, collaboration and background.",
        "artH": "Articles", "artP": "Writing on AI, regulation and teaching in practice.",
        "more": "Course details →", "courses": "Courses", "home": "Home", "articles": "Articles",
        "aud": "Who it's for", "fmt": "Format", "out": "What you'll learn", "outline": "Outline", "notes": "Notes",
        "ctaH": "Want this course for your team?", "ctaB": "Content and length tailored to your team, on-site or online.",
        "others": "Other courses", "back": "← Back to portfolio", "bc": "Breadcrumb", "published": "Published",
        "title": "Josh Tsai | Pharma Regulatory Affairs × AI Instructor & Developer Portfolio",
        "desc": "Josh Tsai, pharmaceutical regulatory affairs manager at a multinational company and AI instructor. Eli Lilly AI trainer, 4th place at OPEN LAB 2026 AI Build Challenge, 3 apps on the App Store. Courses on AI agents, Claude Code and AI research methods.",
        "ogAlt": "Josh Tsai | Regulatory Affairs × AI Instructor Portfolio: 4th place at OPEN LAB 2026, 3 App Store apps, 8 AI courses",
        "job": "Pharmaceutical Regulatory Affairs Manager at a multinational company",
        "cred": "iPAS AI Application Planner (Foundation)",
        "credOrg": "Ministry of Economic Affairs, Taiwan (iPAS)",
        "site": "Josh Tsai Portfolio",
        "bluegreen": "A 1v1 satirical card battle game. Placed 4th at the AIPost OPEN LAB 2026 AI Build Challenge.",
        "topicRe": "Topic:",
    },
    "ja": {
        "nFaq": "よくある質問", "faqH": "よくある質問", "faqP": "講師依頼・協業・経歴についてのよくある質問です。",
        "artH": "記事", "artP": "AI・薬事規制・教育の実践についての記事。",
        "more": "講座の詳細 →", "courses": "講座", "home": "ホーム", "articles": "記事",
        "aud": "対象", "fmt": "形式", "out": "学べること", "outline": "カリキュラム", "notes": "備考",
        "ctaH": "この講座をチームに導入しませんか？", "ctaB": "ご要望に合わせて内容と時間数を調整します。対面・オンラインどちらも可能です。",
        "others": "ほかの講座", "back": "← ポートフォリオへ戻る", "bc": "パンくずリスト", "published": "公開日",
        "title": "Josh Tsai｜医薬品薬事 × AI 講師・開発者ポートフォリオ",
        "desc": "Josh Tsai。外資系企業の医薬品薬事担当マネージャー兼 AI 講師。Eli Lilly 社内 AI 研修講師、OPEN LAB 2026 AI Build Challenge 第4位、App Store にアプリ3本を公開。AI エージェント・Claude Code・AI リサーチ手法の講座を提供。",
        "ogAlt": "Josh Tsai｜薬事 × AI 講師ポートフォリオ：OPEN LAB 2026 第4位、App Store アプリ3本、AI 講座8本",
        "job": "外資系企業の医薬品薬事担当マネージャー",
        "cred": "iPAS AI 応用プランナー（初級）",
        "credOrg": "台湾経済部（iPAS）",
        "site": "Josh Tsai ポートフォリオ",
        "bluegreen": "1対1の風刺カードバトルゲーム。AI 郵報 OPEN LAB 2026 AI Build Challenge で第4位。",
        "topicRe": "テーマ：",
    },
}

KNOWS = ["Pharmaceutical regulatory affairs", "TFDA registration", "Cosmetic PIF compliance",
         "National Health Insurance drug pricing", "ICH guidelines", "CODEX", "EU SCCS", "AI agents",
         "Claude Code", "Model Context Protocol (MCP)", "Corporate AI training", "AI education for children",
         "Cloudflare Workers"]

APPS = [  # w = index into works list
    {"w": 0, "os": "iPadOS", "cat": "EducationalApplication", "ver": "1.0",
     "url": "https://apps.apple.com/tw/app/%E8%81%B2%E9%9F%B3%E5%B0%8F%E8%8A%B1%E5%9C%92/id6839877305",
     "name": {"zh": "聲音小花園 Phonics Playgarden", "en": "Phonics Playgarden", "ja": "Phonics Playgarden（聲音小花園）"}},
    {"w": 1, "os": "iOS", "cat": "EducationalApplication", "ver": "1.3",
     "url": "https://apps.apple.com/tw/app/%E5%B0%8F%E5%B0%8F%E8%B2%A1%E7%B6%93%E6%97%A5%E5%A0%B1/id6839541230",
     "name": {"zh": "小小財經日報 KiddieFinance Daily", "en": "KiddieFinance Daily", "ja": "KiddieFinance Daily（小小財經日報）"}},
    {"w": 2, "os": "iOS, macOS", "cat": "BusinessApplication", "ver": "iOS 1.4.0 / macOS 1.4.1",
     "url": "https://apps.apple.com/tw/app/workschedule/id6812580873",
     "name": {"zh": "workschedule 工作排程系統", "en": "workschedule", "ja": "workschedule"}},
]

ICON_AUTO = '<path d="M12 3a9 9 0 1 0 0 18V3z" fill="currentColor"/><circle cx="12" cy="12" r="9"/>'
ICON_JS = {
    "auto": ICON_AUTO,
    "light": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "dark": '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
}

EXTRA_CSS = r"""
.seg a{display:grid;place-items:center;font:700 14px "Space Grotesk","Noto Sans TC",sans-serif;min-width:40px;min-height:36px;border-radius:999px;color:var(--ink);padding:0 10px;text-decoration:none}
.seg a[aria-current=page]{background:var(--blue);color:#fff}
nav .seg a:hover{background:var(--hi)}nav .seg a[aria-current=page]:hover{background:var(--blue)}
nav b a{padding:0;border-radius:0}nav b a:hover{background:none}
.course[hidden]{display:none}
.bento.filtered .course{grid-column:auto}
.course .more{margin-top:auto;padding-top:6px;font-weight:700;color:var(--c);text-decoration:none;min-height:44px;display:inline-flex;align-items:center}
.course .more:hover{text-decoration:underline}
.faqg{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;align-items:start}
@media(max-width:960px){.faqg{grid-template-columns:minmax(0,1fr)}}
details.t{padding:0}
details.t summary{cursor:pointer;list-style:none;position:relative;padding:18px 56px 18px 22px;min-height:44px;font-weight:700;font-size:17px;line-height:1.4}
details.t summary::-webkit-details-marker{display:none}
details.t summary::after{content:"+";position:absolute;right:20px;top:50%;transform:translateY(-50%);font:700 24px/1 "Space Grotesk",sans-serif;color:var(--blue)}
details.t[open] summary::after{content:"\2212"}
details.t .ans{padding:0 22px 20px;color:var(--mute);font-size:16px;overflow-wrap:anywhere}
details.t .ans p{margin:0}
.alist{display:grid;gap:16px;grid-template-columns:repeat(2,minmax(0,1fr))}
@media(max-width:700px){.alist{grid-template-columns:minmax(0,1fr)}}
.acard{display:flex;flex-direction:column;gap:6px;text-decoration:none;color:var(--ink)}
.acard h3{font-size:19px;color:var(--blue)}.acard time{font:700 13px "Space Grotesk";color:var(--mute)}.acard p{margin:0;color:var(--mute);font-size:15px}
.sub{padding:28px 0 56px}
.crumbs ol{list-style:none;display:flex;flex-wrap:wrap;gap:4px 8px;padding:0;margin:0 0 18px;font-size:14px;color:var(--mute)}
.crumbs li+li::before{content:"/";margin-right:8px;opacity:.6}
.crumbs a{color:var(--blue)}
.sub h1{font-size:clamp(30px,4.4vw,52px);font-weight:900;margin:0 0 14px;line-height:1.15;overflow-wrap:anywhere}
.sub .lead{font-size:18px;color:var(--mute);margin:0 0 18px;max-width:46em}
.sub .t{margin-bottom:16px}
.sub .t:hover,.sub .static:hover{transform:none}
.sub h2{font-size:24px;margin:0 0 12px}
.sub .meta{display:flex;flex-wrap:wrap;gap:6px 8px;margin:0 0 18px}
.sub .meta span{padding:5px 12px;border-radius:999px;background:var(--hi);border:1px solid var(--gb);font-size:14px}
.sub .meta .cat{background:var(--blue);color:#fff;border-color:transparent;font-weight:700}
.prose{overflow-wrap:anywhere}
.prose p{margin:0 0 1em;font-size:17px;line-height:1.85}
.prose h2{margin:1.6em 0 .6em}.prose>h2:first-child{margin-top:0}.t .olist{padding-left:0}.t .olist li{margin:0}
.prose ul,.prose ol{margin:0 0 1em;padding-left:1.3em}
.prose li{margin:6px 0;font-size:17px;line-height:1.7}
.sub .cols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
@media(max-width:700px){.sub .cols{grid-template-columns:minmax(0,1fr)}}
.olist{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.olist a{display:block;padding:10px 14px;border-radius:14px;background:var(--hi);border:1px solid var(--gb);font-weight:700;text-decoration:none;overflow-wrap:anywhere}
.fmeta{color:var(--mute);margin:0 0 12px}
"""


# ---------------------------------------------------------------- tiny JS object-literal parser
class JSParser:
    def __init__(self, text, pos=0):
        self.s, self.i = text, pos

    def ws(self):
        while self.i < len(self.s) and self.s[self.i] in " \t\r\n":
            self.i += 1

    def value(self):
        self.ws()
        c = self.s[self.i]
        if c == "{":
            return self.obj()
        if c == "[":
            return self.arr()
        if c in "\"'":
            return self.string()
        m = re.compile(r"[A-Za-z0-9_.\-+]+").match(self.s, self.i)
        tok = m.group(0)
        self.i = m.end()
        return {"true": True, "false": False, "null": None}.get(tok, tok)

    def string(self):
        q = self.s[self.i]
        self.i += 1
        out = []
        esc_map = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}
        while self.s[self.i] != q:
            c = self.s[self.i]
            if c == "\\":
                self.i += 1
                e = self.s[self.i]
                if e == "u":
                    out.append(chr(int(self.s[self.i + 1:self.i + 5], 16)))
                    self.i += 4
                elif e == "x":
                    out.append(chr(int(self.s[self.i + 1:self.i + 3], 16)))
                    self.i += 2
                else:
                    out.append(esc_map.get(e, e))
            else:
                out.append(c)
            self.i += 1
        self.i += 1
        return "".join(out)

    def key(self):
        self.ws()
        if self.s[self.i] in "\"'":
            return self.string()
        m = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*").match(self.s, self.i)
        self.i = m.end()
        return m.group(0)

    def obj(self):
        self.i += 1
        d = {}
        while True:
            self.ws()
            if self.s[self.i] == "}":
                self.i += 1
                return d
            k = self.key()
            self.ws()
            assert self.s[self.i] == ":", "expected ':' at %d" % self.i
            self.i += 1
            d[k] = self.value()
            self.ws()
            if self.s[self.i] == ",":
                self.i += 1

    def arr(self):
        self.i += 1
        a = []
        while True:
            self.ws()
            if self.s[self.i] == "]":
                self.i += 1
                return a
            a.append(self.value())
            self.ws()
            if self.s[self.i] == ",":
                self.i += 1


def js_const(src, name):
    m = re.search(r"const\s+" + re.escape(name) + r"\s*=\s*", src)
    return JSParser(src, m.end()).value()


# ---------------------------------------------------------------- helpers
def esc(s):
    return htmllib.escape(str(s), quote=True)


def jdump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1).replace("</", "<\\/")


def url(lang, rest=""):
    """Root-relative path for a page. rest like '' or 'courses/x/'."""
    return PREFIX[lang] + "/" + rest


def absu(path):
    return BASE + path


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except json.JSONDecodeError as e:
        print("WARNING: invalid JSON in %s: %s (ignored)" % (path, e), file=sys.stderr)
        return None


def mailto(T, subject=None, topic=None, topic_re=""):
    body = T["mailB"]
    if topic and topic_re:
        body = body.replace(topic_re, topic_re + topic, 1)
    return "mailto:%s?subject=%s&body=%s" % (MAIL, quote(subject or T["mailS"], safe="!'()*"), quote(body, safe="!'()*"))


def resolve_mail(src):
    env = os.environ.get("PORTFOLIO_CONTACT_EMAIL", "").strip()
    if env:
        return env
    m = re.search(r'href="mailto:([^"?]+)', src)
    if not m:
        sys.exit("no contact address: set PORTFOLIO_CONTACT_EMAIL or keep a mailto link in index.html")
    return m.group(1)


# ---------------------------------------------------------------- build context
class Ctx:
    pass


def load_template():
    global MAIL
    src = (SRC_DIR / "index.html").read_text(encoding="utf-8")
    MAIL = resolve_mail(src)
    c = Ctx()
    c.src = src
    c.I = js_const(src, "I")
    c.TL = js_const(src, "TL")
    c.CB = js_const(src, "CB")
    c.col = js_const(src, "col")
    c.WB = js_const(src, "WB")
    c.css = "\n".join(re.findall(r"<style>(.*?)</style>", src, re.S))
    b0 = src.index('<header class="hero">')
    b1 = src.index("</footer>") + len("</footer>")
    c.body = src[b0:b1]
    # the bluegreen work: keep description neutral per facts.md
    for L in LANGS:
        c.I[L]["works"][3][3] = UI[L]["bluegreen"]
    return c


def theme_button(T):
    lab = esc(T["theme"]["auto"])
    return ('<button type="button" class="thm" id="thm" aria-label="%s" title="%s"><svg viewBox="0 0 24 24" fill="none" '
            'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg></button>'
            % (lab, lab, ICON_AUTO))


def lang_switch(L, paths):
    """paths: lang -> root-relative path (only existing langs)."""
    out = ['<div class="seg" role="group" aria-label="Language">']
    for l, label in (("zh", "中"), ("en", "EN"), ("ja", "日")):
        if l in paths:
            cur = ' aria-current="page"' if l == L else ""
            out.append('<a href="%s" lang="%s" hreflang="%s" data-lang="%s"%s>%s</a>' % (esc(paths[l]), HREFLANG[l], HREFLANG[l], l, cur, label))
    out.append("</div>")
    return "".join(out)


def nav_html(c, L, paths, has_faq, home_prefix):
    T = c.I[L]
    H = home_prefix  # '' on main page, '/en/' etc on subpages
    faq = '<a href="%s#faq">%s</a>' % (H, esc(UI[L]["nFaq"])) if has_faq else ""
    brand = '<b>Josh</b>' if not H else '<b><a href="%s">Josh</a></b>' % esc(H)
    return ('<nav><div class="wrap">%s<a href="%s#exp">%s</a><a href="%s#works">%s</a><a href="%s#courses">%s</a>%s'
            '<a class="cta" data-mail href="%s">%s</a>\n <div class="ctl">%s%s</div>\n</div></nav>'
            % (brand, H, esc(T["nExp"]), H, esc(T["nWorks"]), H, esc(T["nCourses"]), faq,
               esc(mailto(T)), esc(T["nInvite"]), lang_switch(L, paths), theme_button(T)))


def i18n_json(T):
    return jdump({"copied": T["copied"], "manual": T["manual"], "top": T["top"], "theme": T["theme"], "mail": MAIL})


SHARED_JS = r"""
(()=>{
const D=JSON.parse(document.getElementById('i18n').textContent);const MAIL=D.mail;
const store={get:k=>{try{return localStorage.getItem(k)}catch(e){return null}},set:(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}}};
document.querySelectorAll('[data-lang]').forEach(a=>a.addEventListener('click',()=>store.set('lang',a.dataset.lang)));
const ICON=__ICONS__;
let TH=store.get('theme');if(!ICON[TH])TH='auto';
const thb=document.getElementById('thm');
function paintTheme(){
 const r=document.documentElement;
 if(TH==='auto')r.removeAttribute('data-theme');else r.setAttribute('data-theme',TH);
 thb.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+ICON[TH]+'</svg>';
 thb.setAttribute('aria-label',D.theme[TH]);thb.title=D.theme[TH];
}
const toast=document.getElementById('toast');let tt;
function say(m){toast.textContent=m;toast.classList.add('on');clearTimeout(tt);tt=setTimeout(()=>toast.classList.remove('on'),2200)}
thb.addEventListener('click',()=>{TH={auto:'light',light:'dark',dark:'auto'}[TH];store.set('theme',TH);paintTheme();say(D.theme[TH])});
paintTheme();
document.querySelectorAll('[data-copy]').forEach(b=>b.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(MAIL);say(D.copied+MAIL)}catch(e){say(D.manual+MAIL)}}));
const tb=document.getElementById('toTop');
const onS=()=>tb.classList.toggle('on',scrollY>500);addEventListener('scroll',onS,{passive:true});onS();
tb.addEventListener('click',()=>scrollTo({top:0,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'}));
const fEl=document.getElementById('filters'),gEl=document.getElementById('courseGrid');
if(fEl&&gEl){
 fEl.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const cur=b.dataset.c;
  fEl.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b));
  gEl.classList.toggle('filtered',cur!=='all');
  gEl.querySelectorAll('.course').forEach(a=>{a.hidden=!(cur==='all'||a.dataset.cat===cur)});
 });
}
})();
""".replace("__ICONS__", json.dumps(ICON_JS))

THEME_PRE = ("<script>try{var t=localStorage.getItem('theme');if(t==='light'||t==='dark')"
             "document.documentElement.setAttribute('data-theme',t)}catch(e){}</script>")
FAVICON = ('<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 64 64%27%3E'
           '%3Crect width=%2764%27 height=%2764%27 rx=%2716%27 fill=%27%231d4ed8%27/%3E%3Ctext x=%2732%27 y=%2746%27 font-size=%2740%27 '
           'font-family=%27sans-serif%27 font-weight=%27700%27 text-anchor=%27middle%27 fill=%27white%27%3EJ%3C/text%3E%3C/svg%3E">')


def head_html(c, L, title, desc, path, alts, ld, og_type="website", extra=""):
    canon = absu(path)
    alt_tags = []
    for l in LANGS:
        if l in alts:
            alt_tags.append('<link rel="alternate" hreflang="%s" href="%s">' % (HREFLANG[l], absu(alts[l])))
    xd = alts.get("zh") or alts[next(iter(alts))]
    alt_tags.append('<link rel="alternate" hreflang="x-default" href="%s">' % absu(xd))
    og_alt = [l for l in LANGS if l in alts and l != L]
    og_tags = "\n".join('<meta property="og:locale:alternate" content="%s">' % OG_LOCALE[l] for l in og_alt)
    ldtags = "\n".join('<script type="application/ld+json">\n%s\n</script>' % jdump(x) for x in ld)
    img = BASE + "/og.jpg"
    return f"""<!DOCTYPE html>
<html lang="{HTML_LANG[L]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="author" content="Josh Tsai">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{esc(canon)}">
{chr(10).join(alt_tags)}
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{esc(UI[L]['site'])}">
<meta property="og:url" content="{esc(canon)}">
<meta property="og:image" content="{img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(UI[L]['ogAlt'])}">
<meta property="og:locale" content="{OG_LOCALE[L]}">
{og_tags}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{img}">
{extra}{FAVICON}
{THEME_PRE}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Noto+Sans+TC:wght@400;500;700;900&family=Noto+Sans+JP:wght@400;500;700;900&display=swap" rel="stylesheet">
<style>
{c.css}
{EXTRA_CSS}
</style>
{ldtags}
</head>
<body>
<div class="aur" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div>
"""


def tail_html(T):
    return ('<button type="button" id="toTop" aria-label="%s"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7"/></svg></button>\n'
            '<div id="toast" role="status" aria-live="polite"></div>\n' % esc(T["top"]))


def page_end(T):
    return ('<script type="application/json" id="i18n">%s</script>\n<script>%s</script>\n</body>\n</html>\n' % (i18n_json(T), SHARED_JS))


# ---------------------------------------------------------------- content model
def build_model(c, content_dir):
    m = Ctx()
    faq = load_json(content_dir / "faq.json")
    if isinstance(faq, dict):
        m.faq = {L: [x for x in faq.get(L, []) if isinstance(x, dict) and x.get("q") and x.get("a")] for L in LANGS}
    else:
        m.faq = {L: [] for L in LANGS}
    cj = load_json(content_dir / "courses.json")
    m.courses = {}
    for e in (cj if isinstance(cj, list) else []):
        if isinstance(e, dict) and "slug" in e and isinstance(e.get("index"), int):
            m.courses[e["index"]] = e
    aj = load_json(content_dir / "articles.json")
    m.articles = [e for e in (aj if isinstance(aj, list) else []) if isinstance(e, dict) and e.get("slug")]
    m.articles.sort(key=lambda a: a.get("date", ""), reverse=True)
    return m


def course_langs(e):
    return [L for L in LANGS if isinstance(e.get(L), dict)]


def course_path(L, e):
    return url(L, "courses/%s/" % e["slug"])


def article_path(L, a):
    return url(L, "articles/%s/" % a["slug"])


def course_title(c, L, idx, e):
    return (e.get(L, {}).get("title") if e else None) or c.I[L]["courses"][idx][0]


def course_desc(c, L, idx, e):
    return (e.get(L, {}).get("summary") if e else None) or c.I[L]["courses"][idx][2]


# ---------------------------------------------------------------- JSON-LD
def person_node(c, L):
    U = UI[L]
    return {
        "@type": "Person", "@id": PERSON_ID, "name": "Josh Tsai", "alternateName": "Chung-Hsu Tsai",
        "jobTitle": U["job"], "description": U["desc"],
        "url": BASE + "/", "image": BASE + "/josh.jpg", "email": MAIL,
        "address": {"@type": "PostalAddress", "addressLocality": "Taipei", "addressCountry": "TW"},
        "sameAs": [GITHUB, INSTAGRAM, THREADS], "knowsAbout": KNOWS,
        "award": "OPEN LAB 2026 AI Build Challenge – 4th place",
        "hasCredential": {"@type": "EducationalOccupationalCredential", "name": U["cred"], "credentialCategory": "certification",
                          "recognizedBy": {"@type": "Organization", "name": U["credOrg"]}},
    }


def person_ref():
    return {"@type": "Person", "@id": PERSON_ID, "name": "Josh Tsai", "url": BASE + "/"}


def home_ld(c, m, L):
    U = UI[L]
    T = c.I[L]
    path = url(L)
    graph = [
        person_node(c, L),
        {"@type": "WebSite", "@id": BASE + "/#website", "url": BASE + "/", "name": "Josh Tsai",
         "alternateName": U["site"], "inLanguage": [HTML_LANG[x] for x in LANGS], "publisher": {"@id": PERSON_ID}},
        {"@type": "ProfilePage", "@id": absu(path) + "#profile", "url": absu(path), "name": U["title"], "description": U["desc"],
         "inLanguage": HTML_LANG[L], "mainEntity": {"@id": PERSON_ID}, "isPartOf": {"@id": BASE + "/#website"},
         "primaryImageOfPage": {"@type": "ImageObject", "url": BASE + "/og.jpg", "width": 1200, "height": 630}},
    ]
    items = []
    for i, row in enumerate(T["courses"]):
        e = m.courses.get(i)
        has = e and L in course_langs(e)
        items.append({"@type": "ListItem", "position": i + 1, "item": {
            "@type": "Course", "name": course_title(c, L, i, e if has else None),
            "description": course_desc(c, L, i, e if has else None),
            "url": absu(course_path(L, e)) if has else absu(path) + "#courses",
            "inLanguage": HTML_LANG[L],
            "provider": person_ref()}})
    graph.append({"@type": "ItemList", "@id": absu(path) + "#courses", "name": T["coursesH"], "numberOfItems": len(items), "itemListElement": items})
    for a in APPS:
        w = T["works"][a["w"]]
        graph.append({"@type": "SoftwareApplication", "name": a["name"][L], "description": w[3],
                      "operatingSystem": a["os"], "applicationCategory": a["cat"], "softwareVersion": a["ver"],
                      "url": a["url"], "downloadUrl": a["url"], "inLanguage": HTML_LANG[L],
                      "author": person_ref()})
    if m.faq[L]:
        graph.append({"@type": "FAQPage", "@id": absu(path) + "#faq", "inLanguage": HTML_LANG[L],
                      "mainEntity": [{"@type": "Question", "name": x["q"], "acceptedAnswer": {"@type": "Answer", "text": x["a"]}} for x in m.faq[L]]})
    return [{"@context": "https://schema.org", "@graph": graph}]


def breadcrumb_ld(L, crumbs):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": absu(u)} for i, (n, u) in enumerate(crumbs)]}


# ---------------------------------------------------------------- main page
def work_html(c, L, i, w):
    T = c.I[L]
    b = c.WB[i]
    links = ""
    if b["ln"]:
        links = '<div class="ln">%s</div>' % "".join('<a href="%s" rel="noopener">%s</a>' % (esc(u), esc(T["ln"][k])) for k, u in b["ln"])
    return ('<article class="t work %s" style="--c:%s"><div class="top"><small>%s<span>%s</span></small><h3>%s</h3></div>'
            '<div class="b"><p>%s</p><div class="st">%s</div>%s</div></article>'
            % (esc(b["z"]), esc(b["c"]), esc(w[0]), esc(w[2]), esc(w[1]), esc(w[3]), esc(b["st"]), links))


def course_card(c, m, L, i, x):
    T = c.I[L]
    b = c.CB[i]
    e = m.courses.get(i)
    more = ""
    if e and L in course_langs(e):
        more = '<a class="more" href="%s">%s</a>' % (esc(course_path(L, e)), esc(UI[L]["more"]))
    return ('<article class="t course %s" data-cat="%s" style="--c:var(%s)"><span class="cat">%s</span><h3>%s</h3>'
            '<div class="meta">%s</div><p>%s</p><ul>%s</ul>%s</article>'
            % (esc(b[0]), esc(b[1]), c.col[b[1]], esc(T["cat"][b[1]]), esc(x[0]),
               "".join("<span>%s</span>" % esc(s) for s in x[1]), esc(x[2]),
               "".join("<li>%s</li>" % esc(s) for s in x[3]), more))


def faq_section(L, items):
    U = UI[L]
    det = "".join('<details class="t"><summary>%s</summary><div class="ans"><p>%s</p></div></details>' % (esc(x["q"]), esc(x["a"])) for x in items)
    return ('<section class="sec" id="faq"><div class="wrap">\n <div class="sh"><h2>%s</h2><p>%s</p></div>\n <div class="faqg">%s</div>\n</div></section>\n'
            % (esc(U["faqH"]), esc(U["faqP"]), det))


def articles_section(m, L):
    U = UI[L]
    arts = [a for a in m.articles if isinstance(a.get(L), dict)]
    if not arts:
        return ""
    cards = "".join('<a class="t acard" href="%s"><time datetime="%s">%s</time><h3>%s</h3><p>%s</p></a>'
                    % (esc(article_path(L, a)), esc(a.get("date", "")), esc(a.get("date", "")), esc(a[L].get("title", a["slug"])), esc(a[L].get("description", "")))
                    for a in arts)
    return ('<section class="sec" id="articles"><div class="wrap">\n <div class="sh"><h2>%s</h2><p>%s</p></div>\n <div class="alist">%s</div>\n</div></section>\n'
            % (esc(U["artH"]), esc(U["artP"]), cards))


def fill_template(c, m, L):
    T = c.I[L]
    body = c.body

    def fill_i(mo):
        tag, attrs, key = mo.group(1), mo.group(2), mo.group(3)
        attrs = re.sub(r'\sdata-i="\w+"', "", attrs)
        return "<%s%s>%s</%s>" % (tag, attrs, esc(T[key]), tag)

    body = re.sub(r'<(\w+)((?:[^>]*?)\sdata-i="(\w+)"[^>]*)></\1>', fill_i, body)

    def fill_list(mo):
        tag, a1, key, a2 = mo.group(1), mo.group(2), mo.group(3), mo.group(4)
        attrs = a1 + a2
        tm = re.search(r'\sdata-tag="(\w+)"', attrs)
        it = tm.group(1) if tm else "li"
        attrs = re.sub(r'\sdata-tag="\w+"', "", attrs)
        return "<%s%s>%s</%s>" % (tag, attrs, "".join("<%s>%s</%s>" % (it, esc(s), it) for s in T[key]), tag)

    body = re.sub(r'<(\w+)([^>]*?)\sdata-list="(\w+)"([^>]*)></\1>', fill_list, body)

    def rep(old, new):
        nonlocal body
        assert old in body, "template marker missing: " + old
        body = body.replace(old, new, 1)

    rep('<ol class="tl" id="tl"></ol>', '<ol class="tl" id="tl">%s</ol>' % "".join(
        "<li><time>%s</time><div><h3>%s</h3><p>%s</p></div></li>" % (esc(c.TL[i]), esc(h), esc(p)) for i, (h, p) in enumerate(T["tl"])))
    rep('<div class="bento" id="workGrid"></div>', '<div class="bento" id="workGrid">%s</div>' % "".join(work_html(c, L, i, w) for i, w in enumerate(T["works"])))
    cats = ["all", "corp", "pro", "kids", "reg"]
    rep('<div class="filters" id="filters" role="group"></div>',
        '<div class="filters" id="filters" role="group" aria-label="%s">%s</div>' % (
            esc(T["filt"]), "".join('<button type="button" aria-pressed="%s" data-c="%s">%s</button>' % (
                "true" if k == "all" else "false", k, esc(T["all"] if k == "all" else T["cat"][k])) for k in cats)))
    rep('<div class="bento" id="courseGrid"></div>', '<div class="bento" id="courseGrid">%s</div>' % "".join(course_card(c, m, L, i, x) for i, x in enumerate(T["courses"])))
    # mailto
    mh = esc(mailto(T))
    body = re.sub(r'(<a\b[^>]*\bdata-mail\b[^>]*\bhref=")[^"]*(")', lambda mo: mo.group(1) + mh + mo.group(2), body)
    body = body.replace('src="josh.jpg" alt="Josh"', 'src="/josh.jpg" alt="Josh Tsai"')
    # split main / floating widgets
    k = body.index('<button type="button" id="toTop">')
    main, rest = body[:k], body[k:]
    extra = articles_section(m, L) + (faq_section(L, m.faq[L]) if m.faq[L] else "")
    marker = '<section class="sec" id="contact">'
    assert marker in main
    main = main.replace(marker, extra + marker, 1)
    ft = rest[rest.index("<footer>"):]
    return '<main id="main">\n' + main + "</main>\n" + tail_html(T) + ft


def build_home(c, m, L, out):
    T = c.I[L]
    U = UI[L]
    alts = {x: url(x) for x in LANGS}
    nav = nav_html(c, L, alts, bool(m.faq[L]), "")
    page = head_html(c, L, U["title"], U["desc"], url(L), alts, home_ld(c, m, L)) + nav + "\n\n" + fill_template(c, m, L) + "\n" + page_end(T)
    write(out / (PREFIX[L].lstrip("/")) / "index.html", page)


# ---------------------------------------------------------------- course pages
def course_cta(c, L, title):
    T = c.I[L]
    U = UI[L]
    mh = esc(mailto(T, subject="%s: %s" % (T["mailS"], title), topic=title, topic_re=U["topicRe"]))
    return ('<div class="t static" id="cta"><h2>%s</h2><p class="fmeta">%s</p><div class="btns"><a class="btn p" data-mail href="%s">%s</a>'
            '<button type="button" class="btn s" data-copy>%s</button><a class="btn s" href="%s#courses">%s</a></div>'
            '<p class="fmeta" style="margin-top:12px">%s</p></div>'
            % (esc(U["ctaH"]), esc(U["ctaB"]), mh, esc(T["ctMail"]), esc(T["bCopy"]), esc(url(L)), esc(U["back"]), esc(T["ctNote"])))


def li_list(tag, items):
    return "<%s>%s</%s>" % (tag, "".join("<li>%s</li>" % esc(s) for s in items), tag)


def build_course(c, m, e, L, out):
    T = c.I[L]
    U = UI[L]
    idx = e["index"]
    d = e[L]
    title = course_title(c, L, idx, e)
    summary = course_desc(c, L, idx, e)
    langs = course_langs(e)
    alts = {l: course_path(l, e) for l in langs}
    path = alts[L]
    cb = c.CB[idx]
    chips = ['<span class="cat">%s</span>' % esc(T["cat"][cb[1]])] + ["<span>%s</span>" % esc(s) for s in T["courses"][idx][1]]
    parts = []
    if d.get("audience") or d.get("format"):
        cols = []
        if d.get("audience"):
            cols.append('<div class="t static prose"><h2>%s</h2><p>%s</p></div>' % (esc(U["aud"]), esc(d["audience"])))
        if d.get("format"):
            cols.append('<div class="t static prose"><h2>%s</h2><p>%s</p></div>' % (esc(U["fmt"]), esc(d["format"])))
        parts.append('<div class="cols">%s</div>' % "".join(cols))
    if d.get("outcomes"):
        parts.append('<div class="t static prose"><h2>%s</h2>%s</div>' % (esc(U["out"]), li_list("ul", d["outcomes"])))
    if d.get("outline"):
        parts.append('<div class="t static prose"><h2>%s</h2>%s</div>' % (esc(U["outline"]), li_list("ol", d["outline"])))
    if d.get("notes"):
        parts.append('<div class="t static prose"><h2>%s</h2><p>%s</p></div>' % (esc(U["notes"]), esc(d["notes"])))
    parts.append(course_cta(c, L, title))
    others = [(i, m.courses[i]) for i in sorted(m.courses) if i != idx and L in course_langs(m.courses[i])]
    if others:
        parts.append('<div class="t static"><h2>%s</h2><ul class="olist">%s</ul></div>' % (esc(U["others"]), "".join(
            '<li><a href="%s">%s</a></li>' % (esc(course_path(L, o)), esc(course_title(c, L, i, o))) for i, o in others)))
    home = url(L)
    crumbs = [(U["home"], home), (U["courses"], home + "#courses"), (title, path)]
    crumb_html = '<div class="crumbs" role="navigation" aria-label="%s"><ol>%s</ol></div>' % (esc(U["bc"]), "".join(
        '<li><a href="%s">%s</a></li>' % (esc(u), esc(n)) for n, u in crumbs[:-1]) + '<li aria-current="page">%s</li>' % esc(title))
    ld_course = {"@context": "https://schema.org", "@type": "Course", "@id": absu(path) + "#course", "name": title,
                 "description": summary, "url": absu(path), "inLanguage": HTML_LANG[L], "provider": person_ref(),
                 "instructor": person_ref()}
    if d.get("audience"):
        ld_course["audience"] = {"@type": "Audience", "audienceType": d["audience"]}
    if d.get("outcomes"):
        ld_course["teaches"] = d["outcomes"]
    if d.get("outline"):
        ld_course["syllabusSections"] = [{"@type": "Syllabus", "name": s} for s in d["outline"]]
    ld = [ld_course, breadcrumb_ld(L, crumbs)]
    head = head_html(c, L, "%s｜Josh Tsai" % title, summary, path, alts, ld)
    nav = nav_html(c, L, alts, bool(m.faq[L]), home)
    main = ('<main id="main" class="sub"><div class="wrap">%s<h1>%s</h1><p class="lead">%s</p><div class="meta">%s</div>%s</div></main>\n'
            % (crumb_html, esc(title), esc(summary), "".join(chips), "\n".join(parts)))
    footer = '<footer><div class="wrap">%s</div></footer>' % esc(T["foot"])
    write(out / path.strip("/") / "index.html", head + nav + "\n" + main + tail_html(T) + footer + "\n" + page_end(T))


# ---------------------------------------------------------------- article pages
def render_body(lines):
    out, ul = [], []

    def flush():
        nonlocal ul
        if ul:
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % esc(x) for x in ul))
            ul = []

    for ln in lines:
        if ln.startswith("## "):
            flush()
            out.append("<h2>%s</h2>" % esc(ln[3:].strip()))
        elif ln.startswith("- "):
            ul.append(ln[2:].strip())
        else:
            flush()
            out.append("<p>%s</p>" % esc(ln))
    flush()
    return "\n".join(out)


def build_article(c, m, a, L, out):
    T = c.I[L]
    U = UI[L]
    d = a[L]
    langs = [l for l in LANGS if isinstance(a.get(l), dict)]
    alts = {l: article_path(l, a) for l in langs}
    path = alts[L]
    title = d.get("title", a["slug"])
    desc = d.get("description", "")
    date = a.get("date", "")
    home = url(L)
    crumbs = [(U["home"], home), (title, path)]
    crumb_html = '<div class="crumbs" role="navigation" aria-label="%s"><ol><li><a href="%s">%s</a></li><li aria-current="page">%s</li></ol></div>' % (
        esc(U["bc"]), esc(home), esc(U["home"]), esc(title))
    art = {"@context": "https://schema.org", "@type": "Article", "@id": absu(path) + "#article", "headline": title, "description": desc,
           "datePublished": date, "dateModified": a.get("modified", date), "inLanguage": HTML_LANG[L], "url": absu(path),
           "mainEntityOfPage": {"@type": "WebPage", "@id": absu(path)},
           "image": [BASE + "/og.jpg"], "author": person_ref(), "publisher": person_ref()}
    ld = [art, breadcrumb_ld(L, crumbs)]
    extra = '<meta property="article:published_time" content="%s">\n<meta property="article:author" content="Josh Tsai">\n' % esc(date)
    head = head_html(c, L, "%s｜Josh Tsai" % title, desc, path, alts, ld, og_type="article", extra=extra)
    nav = nav_html(c, L, alts, bool(m.faq[L]), home)
    main = ('<main id="main" class="sub"><div class="wrap">%s<article><h1>%s</h1><p class="fmeta"><time datetime="%s">%s %s</time> · Josh Tsai</p>'
            '<div class="t static prose">%s</div></article>%s</div></main>\n'
            % (crumb_html, esc(title), esc(date), esc(U["published"]), esc(date), render_body(d.get("body", [])), course_cta(c, L, title)))
    footer = '<footer><div class="wrap">%s</div></footer>' % esc(T["foot"])
    write(out / path.strip("/") / "index.html", head + nav + "\n" + main + tail_html(T) + footer + "\n" + page_end(T))


# ---------------------------------------------------------------- crawl files
def build_robots(out):
    bots = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-Web", "anthropic-ai", "PerplexityBot", "Google-Extended", "Googlebot", "Bingbot"]
    txt = "# Everything is open to crawlers, including AI search and training bots.\nUser-agent: *\nAllow: /\n\n"
    for b in bots:
        txt += "User-agent: %s\nAllow: /\n\n" % b
    txt += "Sitemap: %s/sitemap.xml\n" % BASE
    write(out / "robots.txt", txt)


def build_sitemap(c, m, out):
    groups = [({x: url(x) for x in LANGS}, None)]
    for i in sorted(m.courses):
        e = m.courses[i]
        groups.append(({x: course_path(x, e) for x in course_langs(e)}, None))
    for a in m.articles:
        g = {x: article_path(x, a) for x in LANGS if isinstance(a.get(x), dict)}
        if g:
            groups.append((g, a.get("date")))
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for g, lastmod in groups:
        for _, p in g.items():
            lines.append("<url><loc>%s</loc>" % esc(absu(p)))
            if lastmod:
                lines.append("<lastmod>%s</lastmod>" % esc(lastmod))
            for l2, p2 in g.items():
                lines.append('<xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % (HREFLANG[l2], esc(absu(p2))))
            xd = g.get("zh") or g[next(iter(g))]
            lines.append('<xhtml:link rel="alternate" hreflang="x-default" href="%s"/>' % esc(absu(xd)))
            lines.append("</url>")
    lines.append("</urlset>")
    write(out / "sitemap.xml", "\n".join(lines) + "\n")


def build_llms(c, m, out):
    T = c.I["zh"]
    E = c.I["en"]
    L = []
    L.append("# Josh Tsai")
    L.append("")
    L.append("> Josh Tsai（App Store 開發者名稱：Chung-Hsu Tsai），臺北的外商醫藥法規經理、自學開發者與 AI 講師。提供 AI Agent、Claude Code／Cowork 工作流、AI 輔助文獻與法規研究、兒童 AI 創作課與醫藥衛生廣告法規授課，3 款 App 上架 App Store，OPEN LAB 2026 AI Build Challenge 第四名。")
    L.append("> English: Josh Tsai is a Pharmaceutical Regulatory Affairs Manager at a multinational company in Taipei, a self-taught developer and AI instructor. He teaches AI agents, Claude Code/Cowork workflows, AI-assisted research and kids' AI courses; 3 apps on the App Store; 4th place at OPEN LAB 2026 AI Build Challenge.")
    L.append("")
    L.append("## About")
    for s in [
        "職稱：外商醫藥法規經理，臺北（Pharmaceutical Regulatory Affairs Manager at a multinational company, Taipei）",
        "本業：TFDA 藥品、醫療器材、膠囊錠狀食品查驗登記；化粧品 PIF 合規；全民健保藥品價格協議；以色列、歐洲、日本原廠在臺法規窗口；熟悉 ICH、CODEX、EU SCCS",
        "自學開發者，以 Claude Code 等 AI 工具開發；自建並開源約 14 個網站、約 30 支程式",
        "證照：經濟部 iPAS AI 應用規劃師（初級）",
        "獲獎：AI 郵報年會 OPEN LAB 2026 AI Build Challenge 第四名（作品：藍綠攻防戰）",
        "開源：2026-08 起參與 future-agi/future-agi",
        "自媒體：Threads 約 1,800 位追蹤者、Instagram，主題 AI 與一人公司",
        "常用工具：Claude Code、Cowork、OpenClaw、Hermes Agent、MCP、SKILL.md、Prompt 框架、Gemini／ADK、Cloudflare",
        "授課主題：AI Agent 入門到實作、Claude Code／Cowork 工作流、AI 輔助文獻與法規研究、兒童 AI 創作課、醫藥衛生廣告法規；可依單位需求客製內容與時數，實體或線上皆可",
        "Languages: [繁體中文](%s/) / [English](%s/en/) / [日本語](%s/ja/)" % (BASE, BASE, BASE),
    ]:
        L.append("- " + s)
    L.append("")
    L.append("## Courses 課程")
    for i, row in enumerate(T["courses"]):
        e = m.courses.get(i)
        has = e and "zh" in course_langs(e)
        link = absu(course_path("zh", e)) if has else BASE + "/#courses"
        en = course_title(c, "en", i, e if (e and "en" in course_langs(e)) else None)
        L.append("- [%s](%s): %s（%s；%s）" % (course_title(c, "zh", i, e if has else None), link, course_desc(c, "zh", i, e if has else None), "、".join(row[1]), en))
    L.append("")
    L.append("## Works 作品")
    for i, w in enumerate(T["works"]):
        lns = c.WB[i]["ln"]
        desc = "%s（%s）" % (w[3], w[2])
        if lns:
            L.append("- [%s](%s): %s %s" % (w[1], lns[0][1], desc, " ".join("[%s](%s)" % (E["ln"][k], u) for k, u in lns[1:])))
        else:
            L.append("- %s: %s" % (w[1], desc))
    arts = [a for a in m.articles if isinstance(a.get("zh"), dict)]
    if arts:
        L.append("")
        L.append("## Articles 文章")
        for a in arts:
            L.append("- [%s](%s): %s" % (a["zh"].get("title", a["slug"]), absu(article_path("zh", a)), a["zh"].get("description", "")))
    L.append("")
    L.append("## Contact 聯絡")
    L.append("- Email: %s" % MAIL)
    L.append("- GitHub: %s" % GITHUB)
    L.append("- Instagram: %s" % INSTAGRAM)
    L.append("- Threads: %s" % THREADS)
    L.append("- Website: %s/" % BASE)
    write(out / "llms.txt", "\n".join(L) + "\n")


# ---------------------------------------------------------------- io
def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--content", default=str(SRC_DIR / "content"), help="dir with faq.json/courses.json/articles.json (default: <script dir>/content)")
    ap.add_argument("--out", default=str(SRC_DIR / "dist"), help="output dir (default: <script dir>/dist)")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    content = Path(args.content).resolve()
    if out == SRC_DIR or out in SRC_DIR.parents or out == Path("/"):
        sys.exit("refusing to use %s as output dir" % out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    c = load_template()
    m = build_model(c, content)
    for L in LANGS:
        build_home(c, m, L, out)
    for i in sorted(m.courses):
        e = m.courses[i]
        if not 0 <= i < len(c.I["zh"]["courses"]):
            print("WARNING: course index %s out of range, skipped" % i, file=sys.stderr)
            continue
        for L in course_langs(e):
            build_course(c, m, e, L, out)
    for a in m.articles:
        for L in LANGS:
            if isinstance(a.get(L), dict):
                build_article(c, m, a, L, out)
    build_robots(out)
    build_sitemap(c, m, out)
    build_llms(c, m, out)
    for f in SRC_DIR.iterdir():
        if f.is_file() and f.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".svg", ".ico", ".gif", ".webmanifest"}:
            shutil.copy2(f, out / f.name)
    bad = []
    for f in out.rglob("*"):
        if f.is_file() and f.suffix in {".html", ".txt", ".xml"}:
            t = f.read_text(encoding="utf-8")
            for w in FORBIDDEN:
                if w in t:
                    bad.append((str(f.relative_to(out)), w))
    if bad:
        print("WARNING: forbidden terms found: %s" % bad, file=sys.stderr)
    n = sum(1 for _ in out.rglob("*.html"))
    print("built %d html pages into %s (faq=%s courses=%d articles=%d)" % (n, out, {k: len(v) for k, v in m.faq.items()}, len(m.courses), len(m.articles)))
    if bad:
        sys.exit(2)


if __name__ == "__main__":
    main()
