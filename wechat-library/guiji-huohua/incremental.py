#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""硅基火花公众号增量归档脚本。

输入：微信文章 URL 列表（来自合集页内链发现 / 搜索引擎发现）。
输出：增量生成本地 HTML + 图片，更新 manifest.json / index.html，
      并写 incremental_report.json 供自动化任务提交推送。

用法：
  python3 incremental.py --repo /path/to/repo --urls URL1 URL2 ...
  python3 incremental.py --repo /path/to/repo --files /path/to/urls.txt
"""
import argparse, json, os, re, sys, html as H, concurrent.futures, datetime
import requests, urllib3
from bs4 import BeautifulSoup
urllib3.disable_warnings()

BIZ = 'MzI1MTI5OTI0OA=='
CHKSMS = [
    'e8c5149ecdb29d8a3f9a1b0c2d3e4f50a1b2c3d4e5f60718293a4b5c6d7e8f90',
    'e831d4c903a60ea63c9da2f78d9ac19f210fd20fa0f4cf1f9973f3ce50af4aa986f5830ebf5b',
]
UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1'


def parse_url(url):
    """从微信文章 URL 解析 (mid, idx, sn)。"""
    url = H.unescape(url.replace('\\x26', '&').replace('\\u0026', '&'))
    m = re.search(r'mid=(\d+)', url)
    i = re.search(r'idx=(\d+)', url)
    s = re.search(r'sn=([0-9a-f]{32})', url)
    if m and s:
        return m.group(1), (i.group(1) if i else '1'), s.group(1)
    return None


def fetch(mid, idx, sn):
    for chk in CHKSMS:
        url = f'https://mp.weixin.qq.com/s?__biz={BIZ}&mid={mid}&idx={idx}&sn={sn}&chksm={chk}&scene=21'
        try:
            r = requests.get(url, headers={'User-Agent': UA, 'Accept-Language': 'zh-CN,zh;q=0.9'},
                             verify=False, timeout=30)
            if 'captcha' not in r.url.lower() and 'js_content' in r.text:
                return r.text
        except Exception:
            pass
    return None


def clean(html, mid):
    soup = BeautifulSoup(html, 'html.parser')
    content = soup.find('div', id='js_content')
    if not content:
        return None
    for el in content.find_all(['script', 'style', 'iframe', 'form', 'noscript']):
        el.decompose()
    for a in content.find_all('a'):
        a.replace_with(*a.contents) if a.contents else a.decompose()
    imgs, n = [], 0
    for im in content.find_all('img'):
        src = im.get('data-src') or im.get('src') or ''
        if not src.startswith('http'):
            im.decompose(); continue
        n += 1
        m = re.search(r'\.([a-zA-Z0-9]+)(?:\?|$)', src)
        ext = '.' + m.group(1).lower() if m else '.png'
        fname = f'{mid}_img{n:02d}{ext}'
        imgs.append((fname, src))
        im['src'] = '../assets/' + fname
        im['loading'] = 'lazy'
        for k in list(im.attrs):
            if k not in ('src', 'alt', 'loading'):
                del im[k]
    for el in list(content.find_all(['span', 'section'])):
        if not el.find('img') and not el.get_text(strip=True):
            el.decompose()
    t = soup.find('h1', class_='rich_media_title') or soup.find('h1')
    title = re.sub(r'\s+', ' ', t.get_text(' ', strip=True)) if t else f'文章 {mid}'
    ct = re.search(r'var\s+ct\s*=\s*"(\d+)"', html)
    date = datetime.datetime.fromtimestamp(int(ct.group(1))).strftime('%Y-%m-%d') if ct else ''
    return str(content), imgs, title, date


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True)
    ap.add_argument('--urls', nargs='*', default=[])
    ap.add_argument('--files', nargs='*', default=[])
    args = ap.parse_args()

    dest = os.path.join(args.repo, 'wechat-library', 'guiji-huohua')
    art = os.path.join(dest, 'articles')
    asset = os.path.join(dest, 'assets')
    mf_path = os.path.join(dest, 'manifest.json')
    manifest = json.load(open(mf_path, encoding='utf-8')) if os.path.exists(mf_path) else []
    known = {e['mid'] for e in manifest}

    urls = list(args.urls)
    for f in args.files:
        urls += [x.strip() for x in open(f, encoding='utf-8') if x.strip()]

    parsed = {}
    for u in urls:
        p = parse_url(u)
        if p and p[0] not in known:
            parsed[p[0]] = (p[1], p[2])
    print(f'已知 {len(known)} 篇，待处理新文章 {len(parsed)} 篇')

    details, new_entries = [], []
    # 用现有任意文章页作为模板骨架
    sample = os.path.join(art, 'spc-2247485610.html')
    if not os.path.exists(sample):
        sample = next((os.path.join(art, f) for f in os.listdir(art)), None)
    tmpl = open(sample, encoding='utf-8').read() if sample else ''
    m = re.search(r'(<div class="article">\n)(.*?)(\n  </div>\n  <div class="foot">)', tmpl, re.S)
    head, tail = (tmpl[:m.start(2)], tmpl[m.end(2):]) if m else ('<h1>', '</h1>')

    for mid, (idx, sn) in sorted(parsed.items()):
        html = fetch(mid, idx, sn)
        if not html:
            details.append({'mid': mid, 'status': 'fetch_failed'}); continue
        res = clean(html, mid)
        if not res:
            details.append({'mid': mid, 'status': 'no_content'}); continue
        body, imgs, title, date = res
        out = head + body + tail
        out = re.sub(r'<h1[^>]*>[^<]*</h1>', f'<h1>{title}</h1>', out, count=1)
        out = re.sub(r'<div class="date">[^<]*</div>', f'<div class="date">{date}</div>', out, count=1)
        out = re.sub(r'<div class="foot">[^<]*</div>', '<div class="foot">文章归档</div>', out, count=1)
        open(os.path.join(art, f'spc-{mid}.html'), 'w', encoding='utf-8').write(out)

        sess = requests.Session()
        sess.headers.update({'User-Agent': UA, 'Referer': 'https://mp.weixin.qq.com/'})
        for fname, url in imgs:
            p = os.path.join(asset, fname)
            if os.path.exists(p) and os.path.getsize(p) > 0:
                continue
            try:
                r = sess.get(url, verify=False, timeout=30)
                if r.status_code == 200 and len(r.content) > 50:
                    open(p, 'wb').write(r.content)
            except Exception:
                pass
        new_entries.append({'mid': mid, 'title': title, 'date': date,
                            'file': f'articles/spc-{mid}.html', 'images': len(imgs)})
        details.append({'mid': mid, 'status': 'ok', 'title': title, 'images': len(imgs)})

    manifest.extend(new_entries)
    manifest.sort(key=lambda x: (x.get('date', ''), x['mid']))
    with open(mf_path, 'w', encoding='utf-8') as fp:
        json.dump(manifest, fp, ensure_ascii=False, indent=1)

    # 重建 index 列表（保留模板其余部分）
    items = '\n'.join(
        f'    <li><a href="{e["file"].replace("articles/", "")}"><span class="date">{e.get("date","")}</span><span class="title">{H.escape(e["title"])}</span><span class="imgcnt">{e["images"]} 图</span></a></li>'
        for e in reversed(manifest))
    idx_path = os.path.join(dest, 'index.html')
    idx = open(idx_path, encoding='utf-8').read()
    idx = re.sub(r'(<ul id="list">\n).*?(\n  </ul>)', lambda mm: mm.group(1) + items + mm.group(2), idx, flags=re.S)
    idx = re.sub(r'共 \d+ 篇文章', f'共 {len(manifest)} 篇文章', idx)
    open(idx_path, 'w', encoding='utf-8').write(idx)

    with open(os.path.join(args.repo, 'incremental_report.json'), 'w', encoding='utf-8') as fp:
        json.dump({'new': len(new_entries), 'new_ids': [e['mid'] for e in new_entries],
                   'details': details}, fp, ensure_ascii=False, indent=2)
    print(f'NEW_ARTICLES_ARCHIVED: {len(new_entries)}')


if __name__ == '__main__':
    main()
