import requests
import os
from typing import List, Dict
import re
from bs4 import BeautifulSoup

def fetch_news(keyword, limit=20, cookie=None, render: bool | None = None):
    url = 'https://www.baidu.com/s'
    params = {
        'rtt': '1',
        'bsst': '1',
        'cl': '2',
        'tn': 'news',
        'rsv_dl': 'ns_pc',
        'word': keyword,
    }
    headers = {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Encoding': 'gzip, deflate, br, zstd',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Cache-Control': 'max-age=0',
        'Connection': 'keep-alive',
        'Referer': 'https://news.baidu.com/',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'same-site',
        'Sec-Fetch-User': '?1',
        'Upgrade-Insecure-Requests': '1',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 SLBrowser/9.0.6.8151 SLBChan/111 SLBVPV/64-bit',
    }
    env_cookie = os.environ.get('BAIDU_COOKIE')
    cookie = cookie or env_cookie
    if cookie:
        headers['Cookie'] = cookie
    r = requests.get(url, params=params, headers=headers, timeout=10)
    r.raise_for_status()
    html = r.text
    soup = BeautifulSoup(html, 'html.parser')
    items = []
    blocks = []
    blocks.extend(soup.select('div.result'))
    blocks.extend(soup.select('div.result-op'))
    blocks.extend(soup.select('div.c-container'))
    blocks.extend(soup.select('div.news-item'))
    blocks.extend(soup.select('li.result'))
    if not blocks:
        for h3 in soup.select('h3'):
            blocks.append(h3.parent or h3)
    for div in blocks:
        a = div.select_one('h3.c-title a') or div.select_one('h3 a') or div.select_one('a')
        if not a or not a.get('href'):
            continue
        title = a.get_text(strip=True)
        href = a.get('href')
        orig = _resolve_original(href, headers)
        summary_el = div.select_one('.c-abstract, .c-span, .c-row, .news-summary, .c-summary, p')
        summary = summary_el.get_text(' ', strip=True) if summary_el else ''
        img = div.select_one('img')
        cover = ''
        if img:
            cover = img.get('src') or img.get('data-thumb') or ''
        source_el = div.select_one('.c-author, .news-source, .source')
        source_text = source_el.get_text(' ', strip=True) if source_el else ''
        source = _extract_source_name(source_text)
        items.append({
            'title': title,
            'summary': summary,
            'cover': cover,
            'url': href,
            'original_url': orig,
            'source': source,
        })
        if len(items) >= limit:
            break
    if items:
        return items
    url_ns = 'https://news.baidu.com/ns'
    params_ns = {
        'word': keyword,
        'tn': 'news',
        'from': 'news',
        'cl': '2',
        'ct': '0',
        'rn': str(limit),
        'ie': 'utf-8',
        'pn': '0',
        'rtt': '4',
    }
    r_ns = requests.get(url_ns, params=params_ns, headers=headers, timeout=10)
    if r_ns.status_code == 200:
        soup_ns = BeautifulSoup(r_ns.text, 'html.parser')
        items_ns: List[Dict[str, str]] = []
        blocks_ns: List = []
        blocks_ns.extend(soup_ns.select('div.result'))
        blocks_ns.extend(soup_ns.select('div.c-container'))
        blocks_ns.extend(soup_ns.select('li.result'))
        if not blocks_ns:
            for h3 in soup_ns.select('h3'):
                blocks_ns.append(h3.parent or h3)
        for div in blocks_ns:
            a = div.select_one('h3.c-title a') or div.select_one('h3 a') or div.select_one('a')
            if not a or not a.get('href'):
                continue
            title = a.get_text(strip=True)
            href = a.get('href')
            orig = _resolve_original(href, headers)
            summary_el = div.select_one('.c-abstract, .c-span, .c-row, .news-summary, .c-summary, p')
            summary = summary_el.get_text(' ', strip=True) if summary_el else ''
            img = div.select_one('img')
            cover = ''
            if img:
                cover = img.get('src') or img.get('data-thumb') or ''
            source_el = div.select_one('.c-author, .news-source, .source')
            source_text = source_el.get_text(' ', strip=True) if source_el else ''
            source = _extract_source_name(source_text)
            items_ns.append({'title': title, 'summary': summary, 'cover': cover, 'url': href, 'original_url': orig, 'source': source})
            if len(items_ns) >= limit:
                break
        if items_ns:
            return items_ns
    items3 = []
    for a in soup.select('a'):
        text = a.get_text(strip=True)
        href = a.get('href')
        if not href or not text:
            continue
        dc = a.get('data-click') or ''
        if 'baidu.com/link' in href or 'rsv' in dc or (href.startswith('http') and 'baidu.com' not in href):
            parent = a.find_parent('div') or a.find_parent('li') or soup
            p = parent.select_one('p')
            summary = p.get_text(' ', strip=True) if p else ''
            orig = _resolve_original(href, headers)
            items3.append({'title': text, 'summary': summary, 'cover': '', 'url': href, 'original_url': orig or href, 'source': ''})
            if len(items3) >= limit:
                break
    if items3:
        return items3
    # final: render with headless and parse
    do_render = render if render is not None else os.environ.get('SCRAPE_RENDER', '1') == '1'
    if do_render:
        try:
            return _render_and_parse(url, params, headers, limit)
        except Exception:
            return []
    return []

def _render_and_parse(url: str, params: Dict[str, str], headers: Dict[str, str], limit: int) -> List[Dict[str, str]]:
    try:
        from requests_html import HTMLSession
    except Exception:
        return []
    session = HTMLSession()
    r = session.get(url, params=params, headers=headers)
    try:
        r.html.render(timeout=30, sleep=2)
    except Exception:
        return []
    html = r.html.html
    soup = BeautifulSoup(html, 'html.parser')
    items: List[Dict[str, str]] = []
    blocks: List = []
    blocks.extend(soup.select('div.result'))
    blocks.extend(soup.select('div.result-op'))
    blocks.extend(soup.select('div.c-container'))
    blocks.extend(soup.select('div.news-item'))
    if not blocks:
        blocks.extend(soup.select('h3'))
    for div in blocks:
        a = div.select_one('h3.c-title a') or div.select_one('h3 a') or div.select_one('a')
        if not a or not a.get('href'):
            continue
        title = a.get_text(strip=True)
        href = a.get('href')
        orig = _resolve_original(href, headers)
        summary_el = div.select_one('.c-abstract, .c-span, .c-row, .news-summary, .c-summary, p')
        summary = summary_el.get_text(' ', strip=True) if summary_el else ''
        img = div.select_one('img')
        cover = img.get('src') if img and img.get('src') else ''
        source_el = div.select_one('.c-author, .news-source, .source')
        source_text = source_el.get_text(' ', strip=True) if source_el else ''
        source = _extract_source_name(source_text)
        items.append({'title': title, 'summary': summary, 'cover': cover, 'url': href, 'original_url': orig, 'source': source})
        if len(items) >= limit:
            break
    return items

def fetch_debug(keyword, cookie=None):
    url = 'https://www.baidu.com/s'
    params = {'rtt': '1', 'bsst': '1', 'cl': '2', 'tn': 'news', 'rsv_dl': 'ns_pc', 'word': keyword}
    headers = {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Encoding': 'gzip, deflate, br, zstd',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Cache-Control': 'max-age=0',
        'Connection': 'keep-alive',
        'Host': 'www.baidu.com',
        'Referer': 'https://news.baidu.com/',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'same-site',
        'Sec-Fetch-User': '?1',
        'Upgrade-Insecure-Requests': '1',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 SLBrowser/9.0.6.8151 SLBChan/111 SLBVPV/64-bit',
    }
    env_cookie = os.environ.get('BAIDU_COOKIE')
    cookie = cookie or env_cookie
    if cookie:
        headers['Cookie'] = cookie
    r = requests.get(url, params=params, headers=headers, timeout=10)
    html = r.text
    soup = BeautifulSoup(html, 'html.parser')
    counts = {
        'div.result': len(soup.select('div.result')),
        'div.result-op': len(soup.select('div.result-op')),
        'div.c-container': len(soup.select('div.c-container')),
        'div.news-item': len(soup.select('div.news-item')),
        'li.result': len(soup.select('li.result')),
        'h3.c-title a': len(soup.select('h3.c-title a')),
        'h3 a': len(soup.select('h3 a')),
        'a[href]': len(soup.select('a[href]')),
    }
    return {'url': r.url, 'status': r.status_code, 'length': len(html), 'counts': counts}
    return items

_re_source_split = re.compile(r"\s+|\u3000")

def _extract_source_name(text: str) -> str:
    if not text:
        return ''
    parts = _re_source_split.split(text)
    return parts[0] if parts else text

def _resolve_original(href: str, headers: Dict[str, str]) -> str:
    if not href:
        return ''
    if 'baidu.com/link' in href:
        try:
            rr = requests.head(href, headers=headers, allow_redirects=True, timeout=8)
            return rr.url or href
        except Exception:
            try:
                rr2 = requests.get(href, headers=headers, allow_redirects=True, timeout=8)
                return rr2.url or href
            except Exception:
                return href
    return href


def fetch_sohu(keyword: str, limit: int = 20, cookie: str | None = None, render: bool | None = None) -> List[Dict[str, str]]:
    url = 'https://search.sohu.com/'
    params = {
        'keyword': keyword,
        'type': '10002',
        'ie': 'utf8',
        'queryType': 'edit',
        'spm': 'smpc.csrpage.0.0.1764838851350ksETw3K',
    }
    headers = {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Encoding': 'gzip, deflate, br, zstd',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Cache-Control': 'max-age=0',
        'Connection': 'keep-alive',
        'Referer': 'https://news.sohu.com/',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'same-site',
        'Sec-Fetch-User': '?1',
        'Upgrade-Insecure-Requests': '1',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 SLBrowser/9.0.6.8151 SLBChan/111 SLBVPV/64-bit',
    }
    env_cookie = os.environ.get('SOHU_COOKIE')
    cookie = cookie or env_cookie
    if cookie:
        headers['Cookie'] = cookie
    # try API endpoints first for reliability
    api_items = _fetch_sohu_api(keyword, headers, cookie, limit)
    if api_items:
        return api_items
    try:
        r = requests.get(url, params=params, headers=headers, timeout=20)
        try:
            r.encoding = 'utf-8'
        except Exception:
            pass
        html = r.text
    except Exception:
        html = ''
    soup = BeautifulSoup(html, 'html.parser')
    items: List[Dict[str, str]] = []
    blocks: List = []
    blocks.extend(soup.select('div.news-box .news'))
    blocks.extend(soup.select('div.list-box .news'))
    blocks.extend(soup.select('div.article-box'))
    blocks.extend(soup.select('div.news'))
    blocks.extend(soup.select('li'))
    if not blocks:
        blocks.extend(soup.select('h3'))
    for div in blocks:
        a = div.select_one('a[href]')
        if not a or not a.get('href'):
            # try data attributes
            ah = a.get('data-href') or a.get('data-url') or a.get('data-link')
            if not ah:
                continue
            a.attrs['href'] = ah
        href = a.get('href')
        if href and href.startswith('/'):
            href = urljoin('https://www.sohu.com', href)
        if not href:
            continue
        if not _is_sohu_article_url(href):
            continue
        title = a.get_text(strip=True)
        if not title:
            continue
        summary_el = div.select_one('.txt-info, .summary, .content, p')
        summary = summary_el.get_text(' ', strip=True) if summary_el else ''
        img = div.select_one('img')
        cover = ''
        if img:
            cover = img.get('src') or img.get('data-original') or img.get('data-src') or ''
        source_el = div.select_one('.from, .author, .src, .tag')
        source_text = source_el.get_text(' ', strip=True) if source_el else ''
        source = _extract_source_name(source_text)
        items.append({'title': title, 'summary': summary, 'cover': cover, 'url': href, 'original_url': href, 'source': source})
        if len(items) >= limit:
            break
    if items:
        return items
    # fallback: scan all anchors for sohu domains
    items2: List[Dict[str, str]] = []
    for a in soup.select('a[href], a[data-href], a[data-url], a[data-link]'):
        href = a.get('href')
        if not href:
            href = a.get('data-href') or a.get('data-url') or a.get('data-link')
        if href and href.startswith('/'):
            href = urljoin('https://www.sohu.com', href)
        if not href:
            continue
        if _is_sohu_article_url(href):
            title = a.get_text(strip=True)
            if not title:
                continue
            parent = a.find_parent('div') or a.find_parent('li') or soup
            p = parent.select_one('p')
            summary = p.get_text(' ', strip=True) if p else ''
            img = parent.select_one('img')
            cover = img.get('src') if img and img.get('src') else ''
            items2.append({'title': title, 'summary': summary, 'cover': cover, 'url': href, 'original_url': href, 'source': ''})
            if len(items2) >= limit:
                break
    if items2:
        return items2
    # fallback to mobile search (server-side rendered)
    url_m = 'https://m.sohu.com/search'
    params_m = {'keyword': keyword}
    try:
        rm = requests.get(url_m, params=params_m, headers=headers, timeout=20)
        try:
            rm.encoding = 'utf-8'
        except Exception:
            pass
        status_m = rm.status_code
        text_m = rm.text
    except Exception:
        status_m, text_m = 0, ''
    if status_m == 200:
        soup_m = BeautifulSoup(text_m, 'html.parser')
        items_m: List[Dict[str, str]] = []
        for art in soup_m.select('article, section, div.list, div.news, ul.news-list li, ul.list li, div.result-list li, li'):
            a = art.select_one('a[href]')
            if not a:
                continue
            href = a.get('href') or a.get('data-href') or a.get('data-url') or a.get('data-link')
            if href and href.startswith('/'):
                href = urljoin('https://m.sohu.com', href)
            if not _is_sohu_article_url(href):
                continue
            title = a.get_text(strip=True)
            if not title:
                continue
            p = art.select_one('p')
            summary = p.get_text(' ', strip=True) if p else ''
            img = art.select_one('img')
            cover = img.get('src') if img and img.get('src') else ''
            source_el = art.select_one('.from, .author, .src, .tag')
            source_text = source_el.get_text(' ', strip=True) if source_el else ''
            source = _extract_source_name(source_text)
            items_m.append({'title': title, 'summary': summary, 'cover': cover, 'url': href, 'original_url': href, 'source': source})
            if len(items_m) >= limit:
                break
        if items_m:
            return items_m
    # fallback to v2.sohu.com search page
    url_v2 = 'https://v2.sohu.com/search'
    params_v2 = {'keyword': keyword}
    try:
        rv2 = requests.get(url_v2, params=params_v2, headers=headers, timeout=20)
        try:
            rv2.encoding = 'utf-8'
        except Exception:
            pass
        status_v2 = rv2.status_code
        text_v2 = rv2.text
    except Exception:
        status_v2, text_v2 = 0, ''
    if status_v2 == 200:
        soup_v2 = BeautifulSoup(text_v2, 'html.parser')
        items_v2: List[Dict[str, str]] = []
        for node in soup_v2.select('a[href], li a, div a'):
            href = node.get('href') or node.get('data-href')
            if href and href.startswith('/'):
                href = urljoin('https://v2.sohu.com', href)
            if not href:
                continue
            if not _is_sohu_article_url(href):
                continue
            title = node.get_text(strip=True)
            if not title:
                continue
            parent = node.find_parent('div') or node.find_parent('li') or soup_v2
            p = parent.select_one('p')
            summary = p.get_text(' ', strip=True) if p else ''
            img = parent.select_one('img')
            cover = img.get('src') if img and img.get('src') else ''
            items_v2.append({'title': title, 'summary': summary, 'cover': cover, 'url': href, 'original_url': href, 'source': ''})
            if len(items_v2) >= limit:
                break
        if items_v2:
            return items_v2
    # final: render
    do_render = render if render is not None else os.environ.get('SCRAPE_RENDER', '1') == '1'
    if do_render:
        try:
            return _render_and_parse_sohu(url, params, headers, limit)
        except Exception:
            return []
    return []

def _render_and_parse_sohu(url: str, params: Dict[str, str], headers: Dict[str, str], limit: int) -> List[Dict[str, str]]:
    try:
        from requests_html import AsyncHTMLSession
    except Exception:
        return []
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    except Exception:
        loop = asyncio.get_event_loop()
    asession = AsyncHTMLSession()
    async def _go():
        r = await asession.get(url, params=params, headers=headers)
        await r.html.arender(timeout=60, sleep=3, scrolldown=5, keep_page=True)
        return r
    try:
        r = loop.run_until_complete(_go())
    except Exception:
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            r = loop.run_until_complete(_go())
        except Exception:
            return []
    try:
        loop.run_until_complete(asession.close())
    except Exception:
        pass
    html = r.html.html
    soup = BeautifulSoup(html, 'html.parser')
    items: List[Dict[str, str]] = []
    blocks: List = []
    blocks.extend(soup.select('div.news-box .news'))
    blocks.extend(soup.select('div.news-box li'))
    blocks.extend(soup.select('div.list-box .news'))
    blocks.extend(soup.select('div.list-box li'))
    blocks.extend(soup.select('ul.news-list li'))
    blocks.extend(soup.select('div.article-box'))
    if not blocks:
        blocks.extend(soup.select('a[href]'))
    for div in blocks:
        a = div.select_one('a[href]') if hasattr(div, 'select_one') else div
        if not a or not a.get('href'):
            continue
        href = a.get('href')
        if 'sohu.com' not in href and 'mp.sohu.com' not in href:
            continue
        title = a.get_text(strip=True)
        if not title:
            continue
        summary_el = div.select_one('.txt-info, .summary, .content, p') if hasattr(div, 'select_one') else None
        summary = summary_el.get_text(' ', strip=True) if summary_el else ''
        img = div.select_one('img') if hasattr(div, 'select_one') else None
        cover = img.get('src') if img and img.get('src') else ''
        source_el = div.select_one('.from, .author, .src, .tag') if hasattr(div, 'select_one') else None
        source_text = source_el.get_text(' ', strip=True) if source_el else ''
        source = _extract_source_name(source_text)
        items.append({'title': title, 'summary': summary, 'cover': cover, 'url': href, 'original_url': href, 'source': source})
        if len(items) >= limit:
            break
    return items

def _fetch_sohu_api(keyword: str, headers: Dict[str, str], cookie: str | None, limit: int) -> List[Dict[str, str]]:
    items: List[Dict[str, str]] = []
    base_headers = dict(headers)
    base_headers['Accept'] = 'application/json, text/plain, */*'
    base_headers['X-Requested-With'] = 'XMLHttpRequest'
    if cookie:
        base_headers['Cookie'] = cookie
    # candidate endpoints observed in pc search
    endpoints = [
        ('https://search.sohu.com/search/meta', {'keyword': keyword, 'type': '10002', 'ie': 'utf8'}),
        ('https://search.sohu.com/api/search/meta', {'keyword': keyword, 'type': '10002', 'ie': 'utf8'}),
        ('https://search.sohu.com/api/search', {'keyword': keyword, 'type': '10002'}),
        ('https://search.sohu.com/api/pc/search', {'keyword': keyword, 'type': '10002'}),
    ]
    for ep, p in endpoints:
        try:
            r = requests.get(ep, params=p, headers=base_headers, timeout=12)
            if r.status_code != 200 or not r.text:
                continue
            data = None
            try:
                data = r.json()
            except Exception:
                # sometimes wrapped in callback or JS, attempt regex extraction
                m = re.search(r'(\{\s*"data"[\s\S]*?\})', r.text)
                if m:
                    try:
                        data = requests.utils.json.loads(m.group(1))
                    except Exception:
                        data = None
            if not data:
                continue
            # normalize different shapes
            records = None
            if isinstance(data, dict):
                for key in ('data', 'list', 'items', 'result', 'results'):
                    if key in data and isinstance(data[key], list):
                        records = data[key]
                        break
                if records is None and isinstance(data.get('data'), dict):
                    for key in ('list', 'items', 'result'):
                        if key in data['data'] and isinstance(data['data'][key], list):
                            records = data['data'][key]
                            break
            elif isinstance(data, list):
                records = data
            if not records:
                continue
            for rec in records:
                if not isinstance(rec, dict):
                    continue
                title = rec.get('title') or rec.get('docTitle') or rec.get('t') or ''
                href = rec.get('url') or rec.get('link') or rec.get('href') or ''
                if not title or not href:
                    continue
                if not _is_sohu_article_url(href):
                    continue
                summary = rec.get('summary') or rec.get('digest') or rec.get('intro') or rec.get('desc') or ''
                cover = rec.get('cover') or rec.get('image') or rec.get('img') or ''
                source = rec.get('source') or rec.get('author') or rec.get('from') or ''
                items.append({'title': title, 'summary': summary, 'cover': cover, 'url': href, 'original_url': href, 'source': source})
                if len(items) >= limit:
                    return items
        except Exception:
            continue
    return items

def fetch_sohu_debug(keyword: str, cookie: str | None = None, render: bool | None = None):
    url = 'https://search.sohu.com/'
    params = {'keyword': keyword, 'type': '10002', 'ie': 'utf8', 'queryType': 'edit'}
    headers = {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Encoding': 'gzip, deflate, br, zstd',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Cache-Control': 'max-age=0',
        'Connection': 'keep-alive',
        'Referer': 'https://news.sohu.com/',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'same-site',
        'Sec-Fetch-User': '?1',
        'Upgrade-Insecure-Requests': '1',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 SLBrowser/9.0.6.8151 SLBChan/111 SLBVPV/64-bit',
    }
    env_cookie = os.environ.get('SOHU_COOKIE')
    cookie = cookie or env_cookie
    if cookie:
        headers['Cookie'] = cookie
    r = requests.get(url, params=params, headers=headers, timeout=12)
    html = r.text
    soup = BeautifulSoup(html, 'html.parser')
    counts = {
        'div.news-box .news': len(soup.select('div.news-box .news')),
        'div.list-box .news': len(soup.select('div.list-box .news')),
        'ul.news-list li': len(soup.select('ul.news-list li')),
        'a[href]': len(soup.select('a[href]')),
    }
    info = {'url': r.url, 'status': r.status_code, 'length': len(html), 'counts': counts}
    do_render = render if render is not None else os.environ.get('SCRAPE_RENDER', '1') == '1'
    if do_render:
        try:
            from requests_html import AsyncHTMLSession
            import asyncio as _aio
            loop = _aio.new_event_loop()
            _aio.set_event_loop(loop)
            asession = AsyncHTMLSession()
            async def _go():
                r = await asession.get(url, params=params, headers=headers)
                await r.html.arender(timeout=60, sleep=3, scrolldown=5, keep_page=True)
                return r
            rr = loop.run_until_complete(_go())
            html2 = rr.html.html
            soup2 = BeautifulSoup(html2, 'html.parser')
            counts2 = {
                'div.news-box .news': len(soup2.select('div.news-box .news')),
                'div.list-box .news': len(soup2.select('div.list-box .news')),
                'ul.news-list li': len(soup2.select('ul.news-list li')),
                'a[href]': len(soup2.select('a[href]')),
            }
            info['render'] = {'length': len(html2), 'counts': counts2}
            try:
                loop.run_until_complete(asession.close())
            except Exception:
                pass
        except Exception as e:
            info['render_error'] = str(e)
    return info
