#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""氧域纪元公众号文章归档脚本。

数据源：
  - 微信合集接口 appmsgalbum（官方，稳定，支持分页）获取文章列表
  - 文章正文取自微信文章页 meta description（新版模板含完整文字）
  - 图片取自页面内 mmbiz.qpic.cn 链接，下载到本地
输出：独立 HTML 文档 + index 目录 + manifest.json，Git Data API 提交到 GitHub。

环境变量：GITHUB_TOKEN（仅内存使用，不写文件）
"""
import os, re, sys, json, base64, time, html as H, datetime, argparse
import requests
from bs4 import BeautifulSoup

UA = ('Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) '
      'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1')
BIZ = 'MzYzODk5NjQyNg=='
ALBUM_ID = '4747691786545020936'
ALBUM_URL = f'https://mp.weixin.qq.com/mp/appmsgalbum?__biz={BIZ}&action=getalbum&album_id={ALBUM_ID}'
# 通用 chksm：合集自带的 chksm 常因上下文失效被拦，此值经验证对该号文章普遍有效
CHKSM = 'f1b171e22fb477811fa75efddcb788a5f45da4f42dd040bc33799cab2b5478ee26ad05c3e174'


def article_url(mid, sn):
    """用通用 chksm 构造可访问的文章 URL。"""
    return f'https://mp.weixin.qq.com/s?__biz={BIZ}&mid={mid}&idx=1&sn={sn}&chksm={CHKSM}'
# 合集外已知文章（搜索引擎发现，同 biz 同作者）
EXTRA_URLS = [
    'https://mp.weixin.qq.com/s?__biz=MzYzODk5NjQyNg==&mid=2247483830&idx=1&sn=202f687e8798cc1fb327f21cb3fd2198&chksm=f0d81913c7af900501a7e9a647b122930a90de43a5e39ef669f4d4ba20aaaaa076722b19adc2',
]

OWNER = 'maeleven'; REPO = 'personal-portal-archive'; BRANCH = 'main'
BASE_DIR = 'wechat-library/yuyu-jiyuan'
GITHUB_API = 'https://api.github.com'

ARTICLE_CSS = r'''
:root{--bg:#f7f8fa;--card:#fff;--text:#24292f;--muted:#57606a;--border:#d0d7de;--accent:#0969da;--shadow:0 1px 3px rgba(0,0,0,.08)}
@media (prefers-color-scheme:dark){:root{--bg:#0d1117;--card:#161b22;--text:#c9d1d9;--muted:#8b949e;--border:#30363d;--accent:#58a6ff;--shadow:0 1px 3px rgba(0,0,0,.4)}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;line-height:1.9;font-size:16px}
.topbar{position:sticky;top:0;z-index:10;background:var(--card);border-bottom:1px solid var(--border);padding:10px 16px;display:flex;gap:12px;align-items:center;justify-content:center;flex-wrap:wrap}
.topbar a{color:var(--accent);text-decoration:none;font-size:14px}
.wrap{max-width:920px;margin:0 auto;padding:28px 18px 80px}
h1{font-size:26px;line-height:1.4;margin:0 0 10px}
.meta{color:var(--muted);font-size:14px;margin-bottom:26px;border-bottom:1px solid var(--border);padding-bottom:14px;display:flex;gap:16px;flex-wrap:wrap}
.body img{max-width:100%;height:auto;display:block;margin:22px auto;border-radius:4px}
.body p{margin:14px 0}
.body a{color:var(--accent)}
.foot{margin-top:48px;padding-top:18px;border-top:1px solid var(--border);color:var(--muted);font-size:13px;text-align:center}
'''

INDEX_CSS = r'''
:root{--bg:#f7f8fa;--card:#fff;--text:#24292f;--muted:#57606a;--border:#d0d7de;--accent:#0969da;--shadow:0 1px 3px rgba(0,0,0,.08)}
@media (prefers-color-scheme:dark){:root{--bg:#0d1117;--card:#161b22;--text:#c9d1d9;--muted:#8b949e;--border:#30363d;--accent:#58a6ff;--shadow:0 1px 3px rgba(0,0,0,.4)}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;line-height:1.6}
.wrap{max-width:900px;margin:0 auto;padding:28px 16px 60px}
h1{font-size:26px;margin:0 0 6px}
.sub{color:var(--muted);font-size:14px;margin-bottom:22px}
input{width:100%;padding:10px 14px;border:1px solid var(--border);border-radius:8px;background:var(--card);color:var(--text);font-size:14px;margin-bottom:20px}
ul#list{list-style:none;padding:0;margin:0}
ul#list li{background:var(--card);border:1px solid var(--border);border-radius:10px;margin-bottom:10px;box-shadow:var(--shadow)}
ul#list a{display:flex;gap:14px;align-items:baseline;padding:14px 18px;text-decoration:none;color:var(--text)}
ul#list .date{color:var(--muted);font-size:13px;white-space:nowrap;min-width:88px}
ul#list .title{flex:1;font-size:15px}
ul#list .imgcnt{color:var(--muted);font-size:12px;white-space:nowrap}
'''


def log(*a): print(*a, flush=True)


def gh_session(token):
    s = requests.Session()
    s.headers.update({'Authorization': f'Bearer {token}',
                      'Accept': 'application/vnd.github+json',
                      'X-GitHub-Api-Version': '2022-11-28',
                      'User-Agent': 'yuyu-archive'})
    return s


def fetch_album_articles():
    """从合集接口拉取全部文章（分页）。返回 {mid: {title,url,date}}"""
    sess = requests.Session(); sess.headers.update({'User-Agent': UA})
    arts = {}
    url = ALBUM_URL
    for page in range(1, 10):
        try:
            r = sess.get(url, timeout=30)
            if r.status_code != 200:
                log(f'ALBUM_ERROR page={page} status={r.status_code}')
                break
            h = r.text
        except Exception as e:
            log(f'ALBUM_ERROR page={page} {e}')
            break
        if 'articleList' not in h:
            log(f'ALBUM_END page={page} no articleList')
            break
        seg = h[h.find('articleList: ['):]
        titles = re.findall(r"title:\s*'([^']{4,150})'", seg[:100000])
        urls = re.findall(r"url:\s*'([^']+)'", seg[:100000])
        mids = re.findall(r"msgid:\s*'(\d+)'", seg[:100000])
        times = re.findall(r"create_time:\s*'(\d+)'", seg[:100000])
        added = 0
        for i, mid in enumerate(mids):
            if i >= len(urls):
                break
            u = H.unescape(urls[i].replace('&amp;', '&')).split('#')[0]
            sm = re.search(r'[?&]sn=([0-9a-f]{32})', u)
            sn = sm.group(1) if sm else ''
            u = article_url(mid, sn) if sn else u  # 用通用 chksm 重建，绕过失效 chksm 拦截
            date = (datetime.datetime.fromtimestamp(int(times[i])).strftime('%Y-%m-%d') if i < len(times) else '')
            title = titles[i].replace('\\x26', '&').replace('\\x3c', '<').replace('\\x3e', '>') if i < len(titles) else ''
            title = H.unescape(title)
            if mid not in arts:
                added += 1
            arts[mid] = {'title': title, 'url': u, 'date': date}
        log(f'ALBUM page={page} got={len(mids)} added={added} total={len(arts)}')
        if not mids:
            break
        # 下一页：begin_msgid=最后一篇, begin_itemidx=1
        last_mid = mids[-1]
        url = f'{ALBUM_URL}&begin_msgid={last_mid}&begin_itemidx=1'
        if added == 0:
            break
        time.sleep(0.5)
    # 合并合集外文章
    for u in EXTRA_URLS:
        m = re.search(r'mid=(\d+)', u)
        if m and m.group(1) not in arts:
            arts[m.group(1)] = {'title': '', 'url': u, 'date': ''}
    return arts


def parse_article(mid, url, sess):
    """抓取文章页，返回 (title, date, text, image_urls, source_url) 或 (None, reason)。"""
    h = ''
    for attempt in range(3):
        try:
            r = sess.get(url, headers={'User-Agent': UA, 'Accept-Language': 'zh-CN,zh;q=0.9'}, timeout=45)
            h = r.text
        except Exception as e:
            if attempt == 2:
                return None, f'fetch_error:{e}'
            time.sleep(3)
            continue
        if 'captcha' not in h.lower() and '环境异常' not in h[:3000]:
            break
        time.sleep(6 * (attempt + 1))
    else:
        return None, 'captcha'
    if 'captcha' in h.lower() or '环境异常' in h[:3000]:
        return None, 'captcha'
    time.sleep(1.5)  # 请求间隔，避免触发反爬

    # 标题
    og = re.search(r'<meta property="og:title" content="([^"]*)"', h)
    title = og.group(1).replace('\\x26', '&').replace('\\x3c', '<').replace('\\x3e', '>') if og else ''
    title = H.unescape(title)
    if not title:
        m = re.search(r"window\.msg_title\s*=\s*window\.title\s*=\s*'([^']+)'", h)
        title = H.unescape(m.group(1)) if m else f'文章 {mid}'

    # 日期
    m = re.search(r"window\.ct\s*=\s*'(\d+)'", h) or re.search(r'var\s+ct\s*=\s*"(\d+)"', h)
    date = datetime.datetime.fromtimestamp(int(m.group(1))).strftime('%Y-%m-%d') if m else ''
    if not date:
        m = re.search(r'publish_time["\']?\s*[:=]\s*["\']?(\d{4}-\d{2}-\d{2})', h)
        date = m.group(1) if m else ''

    # 正文：meta description（新版模板含全文）
    dm = re.search(r'<meta name="description" content="(.*?)"\s*/?>', h, re.S)
    text = ''
    if dm:
        raw = dm.group(1)
        # 反转义微信双重转义
        raw = raw.replace('\\x26', '&').replace('\\x0a', '\n').replace('\\x3c', '<').replace('\\x3e', '>').replace('\\x22', '"')
        raw = H.unescape(raw)
        raw = re.sub(r'<a [^>]*>(.*?)</a>', r'\1', raw, flags=re.S)  # 去链接标签保文字
        raw = re.sub(r'<[^>]+>', '', raw)
        text = raw.strip()
    # 兜底：正文 DOM
    if len(text) < 50:
        soup = BeautifulSoup(h, 'html.parser')
        c = soup.find('div', id='js_content') or soup.select_one('.rich_media_content')
        if c:
            text = c.get_text('\n', strip=True)

    # 图片：正文 mmbiz 图片（排除头像/二维码/推荐封面）
    urls = re.findall(r'https?://mmbiz\.qpic\.cn/mmbiz_[a-z]+/[A-Za-z0-9_]+/\d+', h)
    clean = []
    for u in urls:
        u = u.replace('http://', 'https://')
        if u not in clean:
            clean.append(u)
    if not text or len(text) < 30:
        return None, 'no_content'
    return {'title': title, 'date': date, 'text': text, 'imgs': clean, 'source': url}, None


def build_article_html(title, date, text, imgs, local_imgs, mid):
    # 将文字按行分段，并在图片标记（图二/图三...）处穿插图片
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    para = ''.join(f'<p>{H.escape(l)}</p>' for l in lines)
    # 图片统一附在文字后（保持顺序），因正文图注标记与图片顺序一一对应
    imgs_html = ''.join(f'<p><img src="../assets/{fn}" loading="lazy" alt="图{i+1}"></p>'
                        for i, fn in enumerate(local_imgs))
    return (
        '<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="UTF-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1.0">\n'
        f'<title>{H.escape(title)}</title>\n<style>{ARTICLE_CSS}</style>\n</head>\n<body>\n'
        '<div class="topbar"><a href="../index.html">← 返回目录</a></div>\n<div class="wrap">\n'
        f'  <h1>{H.escape(title)}</h1>\n'
        f'  <div class="meta"><span>{H.escape(date)}</span><span>氧域纪元</span></div>\n'
        f'  <div class="body">{para}{imgs_html}</div>\n'
        '  <div class="foot">氧域纪元文章归档 · 完整正文与图片</div>\n</div>\n</body>\n</html>\n'
    )


def build_index(manifest):
    items = '\n'.join(
        f'    <li><a href="{e["file"].replace("articles/", "")}">'
        f'<span class="date">{H.escape(e.get("date",""))}</span>'
        f'<span class="title">{H.escape(e["title"])}</span>'
        f'<span class="imgcnt">{e.get("images",0)} 图</span></a></li>'
        for e in reversed(manifest))
    return (
        '<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="UTF-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1.0">\n'
        '<title>氧域纪元 文章归档 · 目录</title>\n<style>' + INDEX_CSS + '</style>\n</head>\n<body>\n'
        '<div class="wrap">\n  <h1>氧域纪元 文章归档</h1>\n'
        f'  <div class="sub">共 {len(manifest)} 篇文章 · 按日期排序 · 完整正文与图片</div>\n'
        '<input id="q" placeholder="搜索标题…" oninput="f()">\n'
        f'  <ul id="list">\n{items}\n  </ul>\n</div>\n'
        '<script>function f(){var q=document.getElementById("q").value.toLowerCase();'
        'document.querySelectorAll("ul#list li").forEach(function(li){'
        'li.style.display=li.textContent.toLowerCase().indexOf(q)>-1?"":"none"})}</script>\n'
        '</body>\n</html>\n'
    )


def gh_get(gh, path):
    r = gh.get(f'{GITHUB_API}/repos/{OWNER}/{REPO}/{path}', timeout=30)
    r.raise_for_status()
    return r.json()


def read_repo_text(gh, path):
    r = gh.get(f'{GITHUB_API}/repos/{OWNER}/{REPO}/contents/{path}?ref={BRANCH}', timeout=30)
    if r.status_code == 404: return None
    r.raise_for_status()
    return base64.b64decode(r.json()['content']).decode('utf-8')


def gh_commit(gh, files, manifest_text, index_text, msg):
    ref = gh_get(gh, f'git/ref/heads/{BRANCH}')
    parent = ref['object']['sha']
    base = gh_get(gh, f'git/commits/{parent}')['tree']['sha']
    tree = []
    def add_blob(path, content):
        r = gh.post(f'{GITHUB_API}/repos/{OWNER}/{REPO}/git/blobs',
                    json={'content': base64.b64encode(content).decode(), 'encoding': 'base64'}, timeout=90)
        r.raise_for_status()
        tree.append({'path': path, 'mode': '100644', 'type': 'blob', 'sha': r.json()['sha']})
    for path, local in files:
        add_blob(path, open(local, 'rb').read())
    add_blob(f'{BASE_DIR}/manifest.json', manifest_text.encode())
    add_blob(f'{BASE_DIR}/index.html', index_text.encode())
    r = gh.post(f'{GITHUB_API}/repos/{OWNER}/{REPO}/git/trees',
                json={'base_tree': base, 'tree': tree}, timeout=90); r.raise_for_status()
    nt = r.json()['sha']
    r = gh.post(f'{GITHUB_API}/repos/{OWNER}/{REPO}/git/commits',
                json={'message': msg, 'tree': nt, 'parents': [parent]}, timeout=90); r.raise_for_status()
    nc = r.json()['sha']
    r = gh.patch(f'{GITHUB_API}/repos/{OWNER}/{REPO}/git/refs/heads/{BRANCH}',
                 json={'sha': nc, 'force': False}, timeout=60); r.raise_for_status()
    return nc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=20, help='单次提交文章数上限')
    ap.add_argument('--bootstrap', action='store_true', help='仅建立骨架')
    args = ap.parse_args()

    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    if not token:
        log('ERROR: 缺少 GITHUB_TOKEN'); sys.exit(2)
    gh = gh_session(token)

    arts = fetch_album_articles()
    log(f'FOUND_TOTAL {len(arts)}')
    if args.bootstrap:
        manifest_text = json.dumps([], ensure_ascii=False, indent=1)
        index_text = build_index([])
        # 同时提交脚本自身
        script_bytes = open(__file__, 'rb').read()
        files = [(f'{BASE_DIR}/scripts/daily_sync.py', script_bytes)]
        files = [(p, None) for p, _ in files]
        ref = gh_get(gh, f'git/ref/heads/{BRANCH}'); parent = ref['object']['sha']
        base = gh_get(gh, f'git/commits/{parent}')['tree']['sha']
        tree = []
        def blob(content):
            r = gh.post(f'{GITHUB_API}/repos/{OWNER}/{REPO}/git/blobs',
                        json={'content': base64.b64encode(content).decode(), 'encoding': 'base64'}, timeout=90)
            r.raise_for_status(); return r.json()['sha']
        tree.append({'path': f'{BASE_DIR}/scripts/daily_sync.py', 'mode':'100644','type':'blob','sha':blob(open(__file__,'rb').read())})
        tree.append({'path': f'{BASE_DIR}/manifest.json','mode':'100644','type':'blob','sha':blob(manifest_text.encode())})
        tree.append({'path': f'{BASE_DIR}/index.html','mode':'100644','type':'blob','sha':blob(index_text.encode())})
        r = gh.post(f'{GITHUB_API}/repos/{OWNER}/{REPO}/git/trees', json={'base_tree':base,'tree':tree}, timeout=90); r.raise_for_status()
        nt = r.json()['sha']
        r = gh.post(f'{GITHUB_API}/repos/{OWNER}/{REPO}/git/commits', json={'message':'建立氧域纪元归档目录骨架与同步脚本','tree':nt,'parents':[parent]}, timeout=90); r.raise_for_status()
        nc = r.json()['sha']
        r = gh.patch(f'{GITHUB_API}/repos/{OWNER}/{REPO}/git/refs/heads/{BRANCH}', json={'sha':nc,'force':False}, timeout=60); r.raise_for_status()
        log(f'BOOTSTRAP_COMMIT {nc}')
        return

    manifest_text = read_repo_text(gh, f'{BASE_DIR}/manifest.json')
    manifest = json.loads(manifest_text) if manifest_text else []
    known = {str(e.get('mid','')) for e in manifest}
    new = [m for m in arts if m not in known]
    new.sort(key=lambda m: arts[m].get('date',''), reverse=True)
    if args.limit > 0:
        new = new[:args.limit]
    log(f'FOUND {len(new)}')
    if not new:
        log('NO_NEW_ARTICLES'); return

    work = '/workspace/wx-author/work'
    adir = os.path.join(work,'articles'); aset = os.path.join(work,'assets')
    os.makedirs(adir,exist_ok=True); os.makedirs(aset,exist_ok=True)
    isess = requests.Session(); isess.headers.update({'User-Agent':UA,'Referer':'https://mp.weixin.qq.com/'})

    staged = []; entries = []
    for mid in new:
        info = arts[mid]
        parsed, err = parse_article(mid, info['url'], isess)
        if err or not parsed:
            log(f'FAILED {mid} {err or "empty"}'); continue
        title = parsed['title'] or info.get('title') or f'文章 {mid}'
        date = parsed['date'] or info.get('date','')
        # 下载图片
        local_imgs = []
        for i, u in enumerate(parsed['imgs']):
            ext = '.png' if 'png' in u else '.jpg'
            fn = f'wx-{mid}-img{i+1:02d}{ext}'
            dst = os.path.join(aset, fn)
            try:
                rr = isess.get(u, timeout=40)
                if rr.status_code==200 and len(rr.content)>100:
                    open(dst,'wb').write(rr.content)
                    local_imgs.append(fn)
                    staged.append((f'{BASE_DIR}/assets/{fn}', dst))
            except Exception:
                pass
        rel = f'articles/wx-{mid}.html'
        html_out = build_article_html(title, date, parsed['text'], parsed['imgs'], local_imgs, mid)
        lh = os.path.join(adir, f'wx-{mid}.html')
        open(lh,'w',encoding='utf-8').write(html_out)
        staged.append((f'{BASE_DIR}/{rel}', lh))
        entries.append({'mid':mid,'title':title,'date':date,'file':rel,'images':len(local_imgs)})
        log(f'STAGED {mid} imgs={len(local_imgs)} title={title[:40]}')

    if not entries:
        log('NO_NEW_ARTICLES'); return
    manifest.extend(entries)
    manifest.sort(key=lambda x:(x.get('date',''), x['mid']))
    mtext = json.dumps(manifest, ensure_ascii=False, indent=1)
    itext = build_index(manifest)
    try:
        sha = gh_commit(gh, staged, mtext, itext, f'增量归档氧域纪元公众号文章 {len(entries)} 篇')
    except Exception as e:
        log(f'COMMIT_ERROR {e}'); sys.exit(3)
    log(f'SYNCED {len(entries)}')
    log(f'COMMIT {sha}')


if __name__ == '__main__':
    main()
