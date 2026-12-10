#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""芯联汇（原创半导体行业报告芯联汇）公众号增量归档脚本。

数据源：东方财富财富号作者 uid=4952104638997426 的文章列表接口，
        筛选签名「原创半导体行业报告芯联汇」的文章；正文取自镜像文章页。

流程：
  1. 拉取作者文章列表，按签名筛选并按 post_source_id 去重；
  2. 读取仓库 wechat-library/xinlianhui/manifest.json 得到已归档 id；
  3. 对每篇新文章：抓取真实正文 HTML、下载全部图片到本地；
  4. 生成独立 HTML 文章页，更新 index.html 与 manifest.json；
  5. 通过 GitHub Git Data API 原子提交到 main 分支（仅新增，不覆盖已有文章）。

环境变量：
  GITHUB_TOKEN  必需。GitHub Personal Access Token（仅内存使用，绝不写入任何文件）。

可选参数：
  --limit N   本次最多归档多少篇新文章（默认 25，避免单次 tree 过大触发 422）。

输出约定（供定时任务解析）：
  FOUND <n>          发现的新文章数
  NO_NEW_ARTICLES    无新文章（未做任何提交）
  SYNCED <n>         成功归档数
  COMMIT <sha>       提交 sha
  FAILED <id> <reason>  单篇失败（跳过，不影响其他文章）
"""
import os
import sys
import re
import json
import base64
import time
import html as H
import datetime
import argparse
import urllib.parse

import requests
from bs4 import BeautifulSoup

# ---------------- 常量 ----------------
AUTHOR_UID = '4952104638997426'
SIGNATURE = '原创半导体行业报告芯联汇'
LIST_API = 'https://caifuhao.eastmoney.com/gbapi/AuthorCFHList'
ARTICLE_URL = 'https://caifuhao.eastmoney.com/news/{artcode}'

OWNER = 'maeleven'
REPO = 'personal-portal-archive'
BRANCH = 'main'
BASE_DIR = 'wechat-library/xinlianhui'
MANIFEST_PATH = f'{BASE_DIR}/manifest.json'
INDEX_PATH = f'{BASE_DIR}/index.html'

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/124.0 Safari/537.36')

GITHUB_API = 'https://api.github.com'

ARTICLE_CSS = r'''
:root{--bg:#f7f8fa;--card:#fff;--text:#24292f;--muted:#57606a;--border:#d0d7de;--accent:#0969da;--code-bg:#f6f8fa;--shadow:0 1px 3px rgba(0,0,0,.08)}
@media (prefers-color-scheme:dark){:root{--bg:#0d1117;--card:#161b22;--text:#c9d1d9;--muted:#8b949e;--border:#30363d;--accent:#58a6ff;--code-bg:#0d1117;--shadow:0 1px 3px rgba(0,0,0,.4)}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;line-height:1.85;font-size:16px}
.topbar{position:sticky;top:0;z-index:10;background:var(--card);border-bottom:1px solid var(--border);padding:10px 16px;display:flex;gap:12px;align-items:center;justify-content:center;flex-wrap:wrap}
.topbar a{color:var(--accent);text-decoration:none;font-size:14px}
.topbar button{background:var(--card);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:6px 12px;cursor:pointer;font-size:14px}
.wrap{max-width:920px;margin:0 auto;padding:28px 18px 80px}
h1{font-size:26px;line-height:1.4;margin:0 0 10px}
.date{color:var(--muted);font-size:14px;margin-bottom:26px;border-bottom:1px solid var(--border);padding-bottom:14px}
.article img{max-width:100%;height:auto;display:block;margin:18px auto;border-radius:4px}
.article p{margin:14px 0}
.article section,.article div{max-width:100%}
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
.toolbar{display:flex;gap:10px;margin-bottom:20px;flex-wrap:wrap}
input{flex:1;min-width:200px;padding:10px 14px;border:1px solid var(--border);border-radius:8px;background:var(--card);color:var(--text);font-size:14px}
button{background:var(--card);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:8px 14px;cursor:pointer;font-size:14px}
ul#list{list-style:none;padding:0;margin:0}
ul#list li{background:var(--card);border:1px solid var(--border);border-radius:10px;margin-bottom:10px;box-shadow:var(--shadow);transition:transform .1s}
ul#list li:hover{transform:translateY(-1px)}
ul#list a{display:flex;gap:14px;align-items:baseline;padding:14px 18px;text-decoration:none;color:var(--text)}
ul#list .date{color:var(--muted);font-size:13px;white-space:nowrap;min-width:88px}
ul#list .title{flex:1;font-size:15px}
ul#list .imgcnt{color:var(--muted);font-size:12px;white-space:nowrap}
.foot{margin-top:40px;text-align:center;color:var(--muted);font-size:13px}
'''


def log(*args):
    print(*args, flush=True)


def gh_session(token):
    s = requests.Session()
    s.headers.update({
        'Authorization': f'Bearer {token}',
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': 'xlh-daily-sync',
    })
    return s


def fetch_candidates(max_pages=8, page_size=100):
    """拉取作者文章列表，筛选签名。返回 {artcode: {title, date}}。"""
    sess = requests.Session()
    sess.headers.update({'User-Agent': UA, 'Referer': 'https://caifuhao.eastmoney.com/'})
    found = {}
    for p in range(1, max_pages + 1):
        params = {'listName': 'web', 'ps': page_size, 'p': p, 'uid': AUTHOR_UID}
        try:
            r = sess.get(LIST_API, params=params, timeout=30)
            data = r.json()
        except Exception as e:
            log(f'LIST_ERROR page={p} {e}')
            break
        rows = data.get('re') or []
        if not rows:
            break
        for row in rows:
            content = (row.get('post_content') or '')
            if SIGNATURE not in content:
                continue
            code = str(row.get('post_source_id') or '').strip()
            if not code:
                continue
            title = re.sub(r'\s+', ' ', (row.get('post_title') or '')).strip()
            date = (row.get('post_publish_time') or '')[:10]
            found[code] = {'title': title, 'date': date}
        log(f'LIST page={p} rows={len(rows)} cumulative_xlh={len(found)}')
        if len(rows) < page_size:
            break
        time.sleep(0.3)
    return found


def gh_get_json(sess, path, raw=False):
    url = f'{GITHUB_API}/repos/{OWNER}/{REPO}/{path}'
    r = sess.get(url, timeout=30)
    r.raise_for_status()
    return r.json()


def read_repo_file(sess, path):
    """读取仓库文本文件；不存在返回 None。"""
    url = f'{GITHUB_API}/repos/{OWNER}/{REPO}/contents/{path}?ref={BRANCH}'
    r = sess.get(url, timeout=30)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    data = r.json()
    return base64.b64decode(data['content']).decode('utf-8')


def parse_article(artcode, sess):
    """抓取文章页，返回 (title, date, body_html, [(fname, url)]) 或 None。"""
    url = ARTICLE_URL.format(artcode=artcode)
    try:
        r = sess.get(url, timeout=40, headers={'User-Agent': UA, 'Referer': 'https://caifuhao.eastmoney.com/'})
        html = r.text
    except Exception as e:
        return None, f'fetch_error:{e}'

    soup = BeautifulSoup(html, 'html.parser')
    content = soup.select_one('div.xeditor_content') or soup.select_one('.article-body')
    if not content:
        return None, 'no_content'

    # 标题
    t = soup.select_one('h1.article-title') or soup.select_one('.article-title') or soup.find('h1')
    title = re.sub(r'\s+', ' ', t.get_text(' ', strip=True)) if t else ''
    if not title:
        og = soup.find('meta', property='og:title')
        title = og.get('content', '').strip() if og else f'文章 {artcode}'

    # 日期：优先 post_publish_time 变量，其次页面时间文本
    date = ''
    m = re.search(r'post_publish_time?\s*[:=]\s*["\']?(\d{4}-\d{2}-\d{2})', html)
    if m:
        date = m.group(1)
    else:
        m = re.search(r'(\d{4})年(\d{1,2})月(\d{1,2})日', content.get_text(' '))
        if m:
            date = f'{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}'
    if not date:
        date = datetime.date.today().isoformat()

    # 清理正文：移除脚本/样式/iframe
    for el in content.find_all(['script', 'style', 'iframe', 'form', 'noscript']):
        el.decompose()

    # 图片：收集 URL 并改为本地引用
    imgs = []
    n = 0
    for im in content.find_all('img'):
        src = im.get('src') or im.get('data-src') or im.get('data-original') or ''
        if src.startswith('//'):
            src = 'https:' + src
        if not src.startswith('http'):
            im.decompose()
            continue
        n += 1
        ext = '.png'
        em = re.search(r'\.(jpg|jpeg|png|gif|webp|bmp)(?:\?|$)', src, re.I)
        if em:
            ext = '.' + em.group(1).lower()
        fname = f'xlh-{artcode}-img{n:02d}{ext}'
        imgs.append((fname, src))
        im['src'] = '../assets/' + fname
        im['loading'] = 'lazy'
        for k in list(im.attrs):
            if k not in ('src', 'alt', 'loading', 'style'):
                del im[k]

    body = str(content)
    # 移除首部重复的签名行（正文里常有居中的标题+签名），保留可读性故只在纯签名段落时去除
    body = re.sub(r'<p[^>]*>\s*<strong>\s*原创半导体行业报告芯联汇\d{4}年\d{1,2}月\d{1,2}日[^<]*</strong>\s*</p>', '', body)
    return {'title': title, 'date': date, 'body': body, 'imgs': imgs}, None


def download_image(sess, url, dest_path):
    try:
        r = sess.get(url, timeout=40, headers={'User-Agent': UA, 'Referer': 'https://caifuhao.eastmoney.com/'})
        if r.status_code == 200 and len(r.content) > 50:
            with open(dest_path, 'wb') as f:
                f.write(r.content)
            return True
    except Exception:
        pass
    return False


def build_article_html(title, date, body, total, idx):
    return (
        '<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="UTF-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        f'<title>{H.escape(title)}</title>\n<style>{ARTICLE_CSS}</style>\n</head>\n<body>\n'
        '<div class="topbar"><a href="../index.html">← 返回目录</a>'
        '<button onclick="toggleTheme()">切换主题</button></div>\n<div class="wrap">\n'
        f'  <h1>{H.escape(title)}</h1>\n  <div class="date">{H.escape(date)}</div>\n'
        f'  <div class="article">\n{body}\n  </div>\n'
        f'  <div class="foot">芯联汇文章归档 · 第 {idx} / {total} 篇</div>\n</div>\n'
        '<script>function toggleTheme(){var b=document.body;var c=b.dataset.theme==="dark"?"light":"dark";'
        'b.dataset.theme=c;localStorage.setItem("xlh-theme",c)}'
        '(function(){var t=localStorage.getItem("xlh-theme");if(t)document.body.dataset.theme=t})()</script>\n'
        '</body>\n</html>\n'
    )


def build_index_html(manifest):
    items = '\n'.join(
        f'    <li><a href="{e["file"].replace("articles/", "")}">'
        f'<span class="date">{H.escape(e.get("date", ""))}</span>'
        f'<span class="title">{H.escape(e["title"])}</span>'
        f'<span class="imgcnt">{e.get("images", 0)} 图</span></a></li>'
        for e in reversed(manifest)
    )
    total = len(manifest)
    return (
        '<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="UTF-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        '<title>芯联汇 文章归档 · 目录</title>\n<style>' + INDEX_CSS + '</style>\n</head>\n<body>\n'
        '<div class="wrap">\n  <h1>芯联汇 文章归档</h1>\n'
        f'  <div class="sub">共 {total} 篇文章 · 按日期排序 · 完整正文与图片</div>\n'
        '  <div class="toolbar"><input id="q" placeholder="搜索标题…" oninput="f()">'
        '<button onclick="toggleTheme()">切换主题</button></div>\n'
        f'  <ul id="list">\n{items}\n  </ul>\n'
        '  <div class="foot">数据来源：芯联汇（原创半导体行业报告）· 东方财富财富号镜像</div>\n</div>\n'
        '<script>function f(){var q=document.getElementById("q").value.toLowerCase();'
        'document.querySelectorAll("ul#list li").forEach(function(li){'
        'li.style.display=li.textContent.toLowerCase().indexOf(q)>-1?"":"none"})}'
        'function toggleTheme(){var b=document.body;var c=b.dataset.theme==="dark"?"light":"dark";'
        'b.dataset.theme=c;localStorage.setItem("xlh-theme",c)}'
        '(function(){var t=localStorage.getItem("xlh-theme");if(t)document.body.dataset.theme=t})()</script>\n'
        '</body>\n</html>\n'
    )


def git_commit(sess, files, manifest_text, index_text, commit_msg):
    """通过 Git Data API 提交。files: [(repo_path, local_path)]。"""
    # 当前 main commit 与 tree
    ref = gh_get_json(sess, f'git/ref/heads/{BRANCH}')
    parent_sha = ref['object']['sha']
    commit = gh_get_json(sess, f'git/commits/{parent_sha}')
    base_tree_sha = commit['tree']['sha']

    tree = []

    def add_blob(repo_path, content_bytes):
        url = f'{GITHUB_API}/repos/{OWNER}/{REPO}/git/blobs'
        r = sess.post(url, json={'content': base64.b64encode(content_bytes).decode('ascii'),
                                 'encoding': 'base64'}, timeout=60)
        r.raise_for_status()
        sha = r.json()['sha']
        tree.append({'path': repo_path, 'mode': '100644', 'type': 'blob', 'sha': sha})

    # 新文章与图片
    for repo_path, local_path in files:
        with open(local_path, 'rb') as f:
            add_blob(repo_path, f.read())

    # manifest 与 index
    add_blob(MANIFEST_PATH, manifest_text.encode('utf-8'))
    add_blob(INDEX_PATH, index_text.encode('utf-8'))

    # 创建 tree
    r = sess.post(f'{GITHUB_API}/repos/{OWNER}/{REPO}/git/trees',
                  json={'base_tree': base_tree_sha, 'tree': tree}, timeout=60)
    r.raise_for_status()
    new_tree_sha = r.json()['sha']

    # 创建 commit
    r = sess.post(f'{GITHUB_API}/repos/{OWNER}/{REPO}/git/commits',
                  json={'message': commit_msg, 'tree': new_tree_sha,
                        'parents': [parent_sha]}, timeout=60)
    r.raise_for_status()
    new_commit_sha = r.json()['sha']

    # 更新 ref
    r = sess.patch(f'{GITHUB_API}/repos/{OWNER}/{REPO}/git/refs/heads/{BRANCH}',
                   json={'sha': new_commit_sha, 'force': False}, timeout=60)
    r.raise_for_status()
    return new_commit_sha


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=25, help='本次最多归档篇数（默认25，0=不限）')
    args = ap.parse_args()

    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    if not token:
        log('ERROR: 缺少环境变量 GITHUB_TOKEN')
        sys.exit(2)

    gh = gh_session(token)

    # 1. 发现候选文章
    candidates = fetch_candidates()
    log(f'FOUND_TOTAL {len(candidates)}')

    # 2. 读取 manifest 去重
    manifest_text = read_repo_file(gh, MANIFEST_PATH)
    manifest = json.loads(manifest_text) if manifest_text else []
    known = {str(e.get('mid', '')) for e in manifest}
    new_codes = [c for c in candidates if c not in known]
    # 按发布日期倒序，最新的优先
    new_codes.sort(key=lambda c: candidates[c].get('date', ''), reverse=True)
    if args.limit > 0:
        new_codes = new_codes[:args.limit]

    log(f'FOUND {len(new_codes)}')
    if not new_codes:
        log('NO_NEW_ARTICLES')
        return

    # 3. 抓取正文、下载图片、生成 HTML
    workdir = '/workspace/xlh-daily/work'
    art_dir = os.path.join(workdir, 'articles')
    asset_dir = os.path.join(workdir, 'assets')
    os.makedirs(art_dir, exist_ok=True)
    os.makedirs(asset_dir, exist_ok=True)

    img_sess = requests.Session()
    img_sess.headers.update({'User-Agent': UA, 'Referer': 'https://caifuhao.eastmoney.com/'})

    staged = []       # (repo_path, local_path)
    new_entries = []
    for code in new_codes:
        meta = candidates[code]
        parsed, err = parse_article(code, img_sess)
        if err or not parsed:
            log(f'FAILED {code} {err or "empty"}')
            continue

        ok_imgs = 0
        for fname, url in parsed['imgs']:
            dest = os.path.join(asset_dir, fname)
            if download_image(img_sess, url, dest):
                ok_imgs += 1
                staged.append((f'{BASE_DIR}/assets/{fname}', dest))

        rel = f'articles/xlh-{code}.html'
        total = len(manifest) + len(new_entries) + 1
        idx = len(manifest) + len(new_entries) + 1
        html_out = build_article_html(parsed['title'], parsed['date'], parsed['body'], total, idx)
        local_html = os.path.join(art_dir, f'xlh-{code}.html')
        with open(local_html, 'w', encoding='utf-8') as f:
            f.write(html_out)
        staged.append((f'{BASE_DIR}/{rel}', local_html))

        new_entries.append({
            'mid': code,
            'title': parsed['title'],
            'date': parsed['date'],
            'file': rel,
            'images': ok_imgs,
        })
        log(f'STAGED {code} imgs={ok_imgs}/{len(parsed["imgs"])} title={parsed["title"][:40]}')

    if not new_entries:
        log('NO_NEW_ARTICLES')
        return

    # 4. 更新 manifest / index
    manifest.extend(new_entries)
    manifest.sort(key=lambda x: (x.get('date', ''), x['mid']))
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=1)
    index_text = build_index_html(manifest)

    # 5. 提交
    msg = f'增量归档芯联汇公众号新文章 {len(new_entries)} 篇'
    try:
        sha = git_commit(gh, staged, manifest_text, index_text, msg)
    except Exception as e:
        log(f'COMMIT_ERROR {e}')
        sys.exit(3)

    log(f'SYNCED {len(new_entries)}')
    log(f'COMMIT {sha}')


if __name__ == '__main__':
    main()
