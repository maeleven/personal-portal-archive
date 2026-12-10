#!/usr/bin/env python3
"""芯海拾遗（biz=MzY5NTM3MjM5Mg==）：每日增量同步新文章到 GitHub。
发现来源：微信合集 appmsgalbum 接口（带 chksm）+ 已归档文章内嵌的 chksm 链接递归。"""
import os, re, json, html, base64, time, random, hashlib, mimetypes, datetime
from urllib.parse import urlparse
from bs4 import BeautifulSoup
import requests

REPO = 'maeleven/personal-portal-archive'
BRANCH = 'main'
PREFIX = 'wechat-library/xinhai-shiyi'
BIZ = 'MzY5NTM3MjM5Mg=='
ALBUM_ID = '4701665853392502784'
WORK = '/workspace/xhs-daily'
TOKEN = os.environ.get('GITHUB_TOKEN')
if not TOKEN:
    raise SystemExit('GITHUB_TOKEN is required')

UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.40'
S = requests.Session()
S.headers.update({'Authorization': 'Bearer ' + TOKEN, 'Accept': 'application/vnd.github+json', 'User-Agent': 'xhs-daily-sync'})
GH = 'https://api.github.com'

def gh(method, path, **kw):
    r = S.request(method, GH + path, timeout=90, **kw)
    if r.status_code >= 300:
        raise RuntimeError(f'{method} {path}: {r.status_code} {r.text[:500]}')
    return r.json() if r.text else {}

def norm(t): return re.sub(r'\s+', '', t or '')
def key_of(url):
    m = re.search(r'mid=(\d+).*?idx=(\d+).*?sn=([0-9a-f]{32})', url.replace('&amp;','&'))
    return '%s_%s_%s' % m.groups() if m else hashlib.md5(url.encode()).hexdigest()[:12]

def gv(s, k):
    for p in [r'var %s\s*=\s*""\s*\|\|\s*["\']([^"\']*)'%k,
              r'var %s\s*=\s*htmlDecode\(["\']([^"\']*)'%k,
              r'var %s\s*=\s*["\']([^"\']*)'%k,
              r'var %s\s*=\s*(\d+)'%k]:
        m = re.search(p, s)
        if m: return m.group(1)
    return ''

def fetch_album(aid):
    out, begin = [], None
    for _ in range(20):
        p = {'__biz':BIZ,'action':'getalbum','album_id':aid,'f':'json'}
        if begin: p.update(begin)
        try:
            d = requests.get('https://mp.weixin.qq.com/mp/appmsgalbum', params=p,
                             headers={'User-Agent':UA,'Referer':'https://mp.weixin.qq.com/'}, timeout=30).json()
            r = d['getalbum_resp']; L = r.get('article_list') or []
            out += L
            if str(r.get('continue_flag')) != '1' or not L: break
            begin = {'begin_msgid':L[-1]['msgid'],'begin_itemidx':L[-1]['itemidx']}
        except Exception as e:
            print('album fetch err', e, flush=True); break
    return out

def extract_chksm_links(s):
    t = s.replace('\\x26','&').replace('&amp;','&')
    return set(m.group(0).split('#')[0].replace('http://','https://')
               for m in re.finditer(r'https?://mp\.weixin\.qq\.com/s\?__biz='+re.escape(BIZ)+r'[^\s"\'<>]*?chksm=[0-9a-f]+', t))

def fetch_article(url, tries=4):
    for i in range(tries):
        try:
            r = requests.get(url, headers={'User-Agent':UA,'Referer':'https://mp.weixin.qq.com/'}, timeout=45)
            s = r.text
            if 'id="js_content"' in s and len(s) > 100000:
                return s
            time.sleep(1.2 + i)
        except Exception:
            time.sleep(1.5 + i)
    return None

def load_manifest():
    os.makedirs(WORK, exist_ok=True)
    fp = os.path.join(WORK, 'manifest.json')
    if os.path.exists(fp):
        return json.load(open(fp, encoding='utf-8'))
    d = gh('GET', f'/repos/{REPO}/contents/{PREFIX}/manifest.json?ref={BRANCH}')
    data = base64.b64decode(d['content']).decode('utf-8')
    open(fp, 'w', encoding='utf-8').write(data)
    return json.loads(data)

CATS = [
    ('光刻 / 刻蚀 / 薄膜工艺', ['光刻','刻蚀','etch','沉积','薄膜','cvd','pvd','ald','离子注入','清洗','cmp','研磨']),
    ('晶体管 / 器件结构', ['finfet','gaa','cfet','晶体管','mosfet','fet','器件','纳米片','ldmos','vdmos','dmos','mos','esd','ggnmos','native','depletion','电容','mim','mom','moscap']),
    ('晶圆制造 / 平台开发', ['晶圆','fab','flow','工艺','制程','pdk','tape out','tapeout','流片','洁净','lota','平台','良率']),
    ('先进封装 / 测试', ['封装','packaging','cowos','chiplet','tsv','键合','die','bump','倒装','测试']),
    ('EDA / 仿真 / 设计', ['eda','仿真','tcad','spice','建模','design','rtl','gds','版图','电路']),
    ('存储 / 内存', ['存储','dram','nand','sram','memory','内存','闪存','rom']),
    ('产业 / 市场 / 职场', ['产业','市场','趋势','格局','投资','供应链','报告','岗位','工程师','职场','国产']),
]
def cat_of(title):
    t = title.lower()
    for name, kws in CATS:
        if any(k in t for k in kws): return name
    return '其他'

CSS = '''
:root{color-scheme:light dark;--bg:#f6f7f9;--card:#fff;--fg:#1f2328;--muted:#57606a;--line:#d0d7de;--accent:#0969da;--code:#f6f8fa}@media(prefers-color-scheme:dark){:root{--bg:#0d1117;--card:#161b22;--fg:#e6edf3;--muted:#8b949e;--line:#30363d;--accent:#58a6ff;--code:#0d1117}}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;line-height:1.75}.wrap{max-width:960px;margin:0 auto;padding:24px 16px 80px}.top a,.meta a{color:var(--accent);text-decoration:none}.title{font-size:26px;margin:8px 0 12px}.meta{color:var(--muted);font-size:14px;margin-bottom:20px}.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:22px 24px}.content img{max-width:100%;height:auto;display:block;margin:18px auto}.content pre{background:var(--code);border:1px solid var(--line);border-radius:8px;padding:14px;overflow:auto}.content table{max-width:100%;border-collapse:collapse}.content td,.content th{border:1px solid var(--line);padding:6px 10px}#topBtn{position:fixed;right:22px;bottom:22px;width:42px;height:42px;border-radius:50%;border:1px solid var(--line);background:var(--card);color:var(--fg);display:none;cursor:pointer}#topBtn.show{display:block}@media(max-width:640px){.card{padding:16px 14px}.title{font-size:21px}}
'''
def render(title, date, url, content):
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title><style>{CSS}</style></head><body><div class="wrap"><div class="top"><a href="../index.html">← 芯海拾遗归档总目录</a> · 芯海拾遗</div><h1 class="title">{html.escape(title)}</h1><div class="meta">日期：{html.escape(date)}　来源：<a href="{html.escape(url, quote=True)}" target="_blank">微信原文</a></div><div class="card content">{content}</div></div><button id="topBtn">↑</button><script>var b=document.getElementById('topBtn');onscroll=function(){{b.classList.toggle('show',scrollY>500)}};b.onclick=function(){{scrollTo({{top:0,behavior:'smooth'}})}};</script></body></html>'''

KW = ['点击上方','长按识别','扫码关注','关注我们','欢迎关注','点个在看','点击在看','星标','商务合作','免责声明','版权归原作者','转载请','点击阅读原文','往期精彩','相关阅读','推荐阅读','喜欢此内容的人还喜欢']

def build_article(s, aid):
    sp = BeautifulSoup(s, 'html.parser')
    node = sp.find(id='js_content')
    if node is None: return None
    for sel in ['.mp-common-profile','.mp-common-card','.mp_common_widgets','#js_pc_qr_code','.qr_code_pc','.rich_media_zone','.mp-common-app','.reward_area','script','style']:
        for el in node.select(sel): el.decompose()
    for p in node.find_all(['p','section','div']):
        t = p.get_text(' ', strip=True)
        if len(t) < 120 and any(k in t for k in KW): p.decompose()
    for el in node.select('a[href^="javascript:"]'): el['href'] = '#'
    imgs = []
    for i, im in enumerate(node.find_all('img'), 1):
        u = im.get('data-src') or im.get('src') or ''
        if u.startswith('//'): u = 'https:' + u
        if not u or u.startswith('data:'): continue
        ext = mimetypes.guess_extension(urlparse(u).path) or '.jpg'
        if ext.lower() in ('.jpeg','.jpe','.jpe?g'): ext = '.jpg'
        key = hashlib.md5((aid+u).encode()).hexdigest()[:12]
        fn = f"{aid}_{i:03d}_{key}{ext}"
        fp = os.path.join(WORK, 'images', fn)
        im['src'] = 'images/' + fn; im['data-src'] = 'images/' + fn; im['loading'] = 'lazy'
        for a in ['srcset','data-srcset','data-original']:
            if im.has_attr(a): del im[a]
        imgs.append((u, fp))
    return node, imgs

def download_images(tasks, url):
    def dl(t):
        u, fp = t
        if os.path.exists(fp) and os.path.getsize(fp) > 50: return True
        try:
            rr = requests.get(u, headers={'User-Agent':'Mozilla/5.0','Referer':url}, timeout=40)
            if rr.status_code == 200 and len(rr.content) > 50:
                os.makedirs(os.path.dirname(fp), exist_ok=True); open(fp,'wb').write(rr.content); return True
        except Exception: pass
        return False
    from concurrent.futures import ThreadPoolExecutor, as_completed
    with ThreadPoolExecutor(max_workers=12) as ex:
        return sum(1 for f in as_completed([ex.submit(dl,t) for t in tasks]) if f.result())

def blob(data):
    return gh('POST', f'/repos/{REPO}/git/blobs', json={'content':base64.b64encode(data).decode(),'encoding':'base64'})['sha']

def upload(paths):
    head = gh('GET', f'/repos/{REPO}/git/ref/heads/{BRANCH}')['object']['sha']
    base = gh('GET', f'/repos/{REPO}/git/commits/{head}')['tree']['sha']
    entries = [{'path':rem,'mode':'100644','type':'blob','sha':blob(open(loc,'rb').read())} for loc,rem in paths]
    cur = base
    for i in range(0, len(entries), 400):
        cur = gh('POST', f'/repos/{REPO}/git/trees', json={'base_tree':cur,'tree':entries[i:i+400]})['sha']
    commit = gh('POST', f'/repos/{REPO}/git/commits', json={'message':'Sync new 芯海拾遗 articles','tree':cur,'parents':[head]})['sha']
    gh('PATCH', f'/repos/{REPO}/git/refs/heads/{BRANCH}', json={'sha':commit,'force':False})
    return commit

def main():
    manifest = load_manifest()
    existing = {norm(x['title']) for x in manifest} | {x.get('id','') for x in manifest}
    # 发现候选：合集接口
    cand = {}
    for x in fetch_album(ALBUM_ID):
        u = (x.get('url') or '').split('#')[0].replace('http://','https://')
        if u and 'chksm=' in u: cand[key_of(u)] = {'url':u,'title':x.get('title',''),'ct':x.get('create_time','')}
    # 补充：从最近 3 篇已归档文章内嵌链接发现合集外新文
    recent = sorted(manifest, key=lambda x:x.get('date',''), reverse=True)[:3]
    for r in recent:
        su = r.get('source_url')
        if not su: continue
        s = fetch_article(su, tries=1)
        if s:
            for lu in extract_chksm_links(s):
                cand.setdefault(key_of(lu), {'url':lu,'title':'','ct':''})
    new = [(k,v) for k,v in cand.items() if k not in existing and norm(v['title']) not in existing]
    print(json.dumps({'candidates':len(cand),'new':len(new)}, ensure_ascii=False), flush=True)
    if not new:
        print('NO_NEW_ARTICLES'); return

    paths = []
    for aid, c in new:
        s = fetch_article(c['url'])
        if not s:
            print('SKIP_FETCH', aid, flush=True); continue
        title = gv(s,'msg_title') or c['title']
        if not title:
            print('SKIP_NO_TITLE', aid, flush=True); continue
        ct = gv(s,'ct') or c['ct']
        try: date = datetime.datetime.fromtimestamp(int(ct), datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d')
        except Exception: date = ''
        result = build_article(s, aid)
        if not result:
            print('SKIP_NO_CONTENT', aid, flush=True); continue
        node, imgs = result
        download_images(imgs, c['url'])
        cat = cat_of(title); slug = re.sub(r'[^A-Za-z0-9\u4e00-\u9fa5]+','-',cat).strip('-') or 'other'
        outdir = os.path.join(WORK,'docs',slug); os.makedirs(outdir, exist_ok=True)
        out = os.path.join(outdir, aid + '.html')
        open(out,'w',encoding='utf-8').write(render(title, date, c['url'], str(node)))
        paths.append((out, f'{PREFIX}/docs/{slug}/{aid}.html'))
        for _, fp in imgs:
            if os.path.exists(fp): paths.append((fp, f'{PREFIX}/images/{os.path.basename(fp)}'))
        manifest.append({'id':aid,'title':title,'date':date,'category':cat,'slug':slug,
                         'file':os.path.relpath(out,WORK),'source_type':'mp','source_url':c['url'],
                         'images':len(imgs),'code_blocks':len(node.find_all('pre'))})
        print('NEW', aid, title, flush=True)
        time.sleep(random.uniform(0.6,1.3))

    # 重建总目录
    groups = {}
    for x in manifest: groups.setdefault(x['category'], []).append(x)
    import html as _html
    parts = ['<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>芯海拾遗 文章归档</title><style>'+CSS+'</style></head><body><div class="wrap"><h1>芯海拾遗 文章归档</h1><div class="meta">共 '+str(len(manifest))+' 篇文章，来源：微信公众号「芯海拾遗」（biz='+BIZ+'）。</div></div>']
    for c in sorted(groups):
        parts.append(f'<section><h2>{_html.escape(c)} ({len(groups[c])})</h2><ul>')
        for x in groups[c]:
            parts.append(f'<li data-t="{_html.escape(x["title"].lower())}"><a href="docs/{x["slug"]}/{os.path.basename(x["file"])}"><span class="date">{_html.escape(x.get("date",""))}</span> {_html.escape(x["title"])}</a></li>')
        parts.append('</ul></section>')
    parts.append('</div></body></html>')
    idx = os.path.join(WORK,'index_root.html'); open(idx,'w',encoding='utf-8').write('\n'.join(parts))
    mf = os.path.join(WORK,'manifest.json'); open(mf,'w',encoding='utf-8').write(json.dumps(manifest,ensure_ascii=False,indent=2))
    paths.append((idx, f'{PREFIX}/index.html'))
    paths.append((mf, f'{PREFIX}/manifest.json'))
    sha = upload(paths)
    print('COMMIT', sha); print('SYNCED', len(new))

if __name__ == '__main__':
    main()
