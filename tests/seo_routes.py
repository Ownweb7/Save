"""Run offline with python tests/seo_routes.py. Add --live after release to test production."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, build_opener
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://www.allcreatormind.com'


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links = []
        self.canonicals = []
        self.options = []
        self.selected = []
        self.in_head = False
        self.in_picker = False
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'head':
            self.in_head = True
        if tag == 'a' and 'href' in attrs:
            self.links.append(attrs['href'])
        if tag == 'link' and 'canonical' in attrs.get('rel', '').lower().split():
            assert self.in_head, 'Canonical outside head'
            self.canonicals.append(attrs['href'])
        if tag == 'select':
            self.in_picker = attrs.get('id') == 'policy-select'
        if self.in_picker and tag == 'option':
            self.options.append(attrs['value'])
            if 'selected' in attrs:
                self.selected.append(attrs['value'])

    def handle_endtag(self, tag):
        if tag == 'head':
            self.in_head = False
        if tag == 'select':
            self.in_picker = False


def sitemap_urls(xml):
    return [e.text for e in ET.fromstring(xml).findall('{*}url/{*}loc')]


def check_local():
    pages = {('/' if f.stem == 'index' else '/' + f.stem): Page(f.read_text())
             for f in ROOT.glob('*.html')}
    expected = sorted(ORIGIN + path for path in pages)
    assert sorted(sitemap_urls((ROOT / 'sitemap.xml').read_bytes())) == expected
    assert f'Sitemap: {ORIGIN}/sitemap.xml' in (ROOT / 'robots.txt').read_text().splitlines()

    config = json.loads((ROOT / 'vercel.json').read_text())
    assert config['cleanUrls'] is True and config['trailingSlash'] is False
    redirects = {r['source']: r for r in config['redirects']}
    aliases = {}
    for part in ('', '-privacy', '-terms'):
        target = '/offwave-player' + part
        for suffix in ('', '.html'):
            source = '/acm-player' + part + suffix
            r = redirects[source]
            assert r['permanent'] is True and r['destination'] == target, source
            assert source not in pages and target in pages, (source, target)
            aliases[source] = target

    for path, page in pages.items():
        assert path not in redirects, path
        assert page.canonicals == [ORIGIN + path], path
        for href in page.links:
            url = urlsplit(urljoin(ORIGIN + path, href))
            if url.hostname not in ('www.allcreatormind.com', 'allcreatormind.com'):
                continue
            assert url.scheme == 'https' and url.netloc == 'www.allcreatormind.com', (path, href)
            target = unquote(url.path) or '/'
            if Path(target).suffix and not target.lower().endswith('.html'):
                assert (ROOT / target.lstrip('/')).is_file(), (path, href)
            else:
                assert target in pages, (path, href)

    catalog = json.loads((ROOT / 'apps.js').read_text().split('=', 1)[1].strip().rstrip(';'))
    policies = ['privacy-policies', *[app['policy'] for app in catalog]]
    for policy in policies:
        page = pages['/' + policy]
        assert sorted(page.options) == sorted(policies), policy
        assert page.selected == [policy], policy
    for app in catalog:
        assert app['page'] in pages['/apps'].links, app['name']
        page = pages['/' + app['page']]
        legal_pages = [app['policy']]
        if app.get('terms'):
            legal_pages.append(app['terms'])
        for legal in legal_pages:
            assert legal in page.links and '/' + legal in pages, (app['name'], legal)
    print(f'{len(pages)} pages, {len(policies)} policy selectors and {len(aliases)} legacy rules passed.')
    return expected, aliases


class PermanentRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        assert code in (301, 308), (req.full_url, code)
        assert urlsplit(newurl).netloc == urlsplit(ORIGIN).netloc, newurl
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check_live(expected, aliases):
    def fetch(url):
        return build_opener(PermanentRedirects()).open(url, timeout=20)

    with fetch(ORIGIN + '/sitemap.xml') as response:
        assert response.url == ORIGIN + '/sitemap.xml'
        assert sorted(sitemap_urls(response.read())) == expected

    def check_page(url):
        with fetch(url) as response:
            assert response.status == 200 and response.url == url, (url, response.url)
            assert Page(response.read().decode()).canonicals == [url], url

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(check_page, expected))
    for url in expected:
        path = urlsplit(url).path
        aliases['/index.html' if path == '/' else path + '.html'] = path
    for source, target in aliases.items():
        with fetch(ORIGIN + source) as response:
            assert response.status == 200 and response.url == ORIGIN + target, source
    print('Production sitemap, HTTP status, canonical tags and permanent redirects passed.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    urls, legacy = check_local()
    if args.live:
        check_live(urls, legacy)
