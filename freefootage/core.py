"""Wikimedia Commons provider. Never treat an unknown license as permission."""
import json
import os
import re
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

API = 'https://commons.wikimedia.org/w/api.php'
UA = 'FreeFootage/0.1 (https://github.com/AIPMAndy; license-aware video discovery)'
MAX_DOWNLOAD = 500 * 1024 * 1024

class PlainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)

def plain(value):
    p = PlainText()
    p.feed(str(value or ''))
    return ' '.join(' '.join(p.parts).split())

def safe_media(url):
    try:
        p = urlsplit(url)
        return p.scheme == 'https' and p.netloc == 'upload.wikimedia.org' and p.path.startswith('/wikipedia/commons/')
    except (TypeError, ValueError):
        return False

class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not safe_media(newurl):
            raise ValueError('Unexpected redirect host; download refused')
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def api(params):
    url = API + '?' + urlencode({'action': 'query', 'format': 'json', 'formatversion': 2, **params})
    with build_opener().open(Request(url, headers={'User-Agent': UA}), timeout=25) as response:
        data = json.loads(response.read(10 * 1024 * 1024))
    if 'error' in data:
        raise RuntimeError('Commons API: ' + str(data['error'].get('info', 'unknown error')))
    return data.get('query', {}).get('pages', [])

INFO = {'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata', 'iiextmetadatafilter': 'LicenseShortName|LicenseUrl|Artist|Credit|AttributionRequired|Restrictions|ObjectName', 'iiextmetadatalanguage': 'en'}

def license_status(name, url, restrictions, author):
    """Conservative machine-readable classification, not legal clearance."""
    if restrictions:
        return 'review', 'Additional restrictions are listed; inspect original file page.'
    try:
        u = urlsplit(url)
    except ValueError:
        return 'review', 'Malformed license URL.'
    if u.scheme not in ('https', 'http') or u.netloc not in ('creativecommons.org', 'www.creativecommons.org'):
        return 'review', 'No recognized Creative Commons license URL.'
    path = u.path.rstrip('/')
    n = name.upper().strip()
    if re.fullmatch(r'/publicdomain/zero/1\.0', path) and n == 'CC0 1.0':
        return 'candidate', 'CC0; check privacy, publicity, trademarks and source.'
    if re.fullmatch(r'/publicdomain/mark/1\.0', path) and n in ('PUBLIC DOMAIN', 'PDM 1.0', 'PUBLIC DOMAIN MARK 1.0'):
        return 'review', 'Public domain mark is not a license; verify jurisdiction.'
    m = re.fullmatch(r'/licenses/(by|by-sa)/(1\.0|2\.0|2\.5|3\.0|4\.0)(?:/[a-z]{2})?', path)
    if m and author:
        expected = 'CC ' + m[1].upper() + ' ' + m[2]
        if n == expected:
            if m[1] == 'by-sa':
                return 'review', 'CC BY-SA: verify share-alike obligations before use.'
            return 'candidate', 'CC BY: attribution, license link and modification notice required.'
    return 'review', 'License/attribution incomplete, ambiguous or not supported.'

def normalize(page):
    info = (page.get('imageinfo') or [{}])[0]
    mime = info.get('mime', '')
    if not mime.startswith('video/') or not safe_media(info.get('url', '')):
        return None
    meta = info.get('extmetadata') or {}
    def val(k): return plain((meta.get(k) or {}).get('value', ''))
    author = val('Artist')
    name, license_url, restrictions = val('LicenseShortName'), val('LicenseUrl'), val('Restrictions')
    status, note = license_status(name, license_url, restrictions, author)
    title = page.get('title', '')
    return {'id': str(page['pageid']), 'provider': 'wikimedia_commons', 'title': val('ObjectName') or title.removeprefix('File:'),
            'file_name': title.removeprefix('File:'), 'source_url': info.get('descriptionurl'), 'preview_url': info['url'],
            'preview_note': 'Original video URL; may be large and may require WebM playback support.',
            'mime': mime, 'width': info.get('width') or 0, 'height': info.get('height') or 0,
            'duration_seconds': info.get('duration'), 'bytes': info.get('size'), 'author': author, 'credit': val('Credit'),
            'license': name, 'license_url': license_url, 'restrictions': restrictions,
            'attribution_required': val('AttributionRequired'), 'reuse_status': status, 'license_note': note}

def search(query, resolution='any', aspect='any', limit=10, candidates_only=True):
    """Search Commons video files, with post-filtering (results may be fewer than limit)."""
    if not isinstance(query, str) or not query.strip() or len(query) > 200:
        raise ValueError('query must contain 1–200 characters')
    if type(limit) is not int or not 1 <= limit <= 30: raise ValueError('limit must be 1–30')
    if resolution not in ('any', '1080p', '2k', '4k'): raise ValueError('Unsupported resolution')
    if aspect not in ('any', '16:9', '9:16', '1:1', '4:3'): raise ValueError('Unsupported aspect')
    if type(candidates_only) is not bool: raise ValueError('candidates_only must be boolean')
    pages = api({**INFO, 'generator': 'search', 'gsrsearch': 'filetype:video ' + query.strip(), 'gsrnamespace': 6, 'gsrlimit': min(50, limit * 4)})
    results = []
    for page in sorted(pages, key=lambda p: p.get('index', 999)):
        item = normalize(page)
        if not item or candidates_only and item['reuse_status'] != 'candidate': continue
        w, h = item['width'], item['height']
        minimum = {'any': (0, 0), '1080p': (1920, 1080), '2k': (2560, 1440), '4k': (3840, 2160)}[resolution]
        if max(w,h) < minimum[0] or min(w,h) < minimum[1]: continue
        if aspect != 'any':
            a,b = map(int, aspect.split(':'))
            if not h or abs(w/h/(a/b) - 1) > .05: continue
        results.append(item)
        if len(results) == limit: break
    return {'query': query, 'results': results, 'searched_count': len(pages), 'coverage': 'First Commons search page only; no guarantee of matches or 4K availability.', 'notice': 'Candidate means license evidence detected, not legal clearance. Review source and other rights before publishing.'}

def get_asset(asset_id):
    if not isinstance(asset_id, str) or not re.fullmatch(r'[1-9]\d{0,15}', asset_id): raise ValueError('Use a numeric Commons page ID from search')
    pages = api({**INFO, 'pageids': asset_id})
    item = normalize(pages[0]) if pages else None
    if not item: raise ValueError('No supported video found for that ID')
    return item

def attribution(item, modified=False):
    parts = [item['title'], 'by ' + item['author'] if item['author'] else '', item['license'], item['license_url'], item['source_url'], 'Modified from original' if modified else 'Unmodified original']
    return ' | '.join(p for p in parts if p)

def download(asset_id, confirmed=False, output_dir=None):
    """Only an explicitly confirmed candidate. Refresh metadata before transfer."""
    if confirmed is not True: raise ValueError('Explicit user confirmation required')
    item = get_asset(asset_id)
    if item['reuse_status'] != 'candidate': raise ValueError('License requires manual review; refusing automated download')
    url = item['preview_url']
    if not safe_media(url): raise ValueError('Untrusted media URL')
    if item.get('bytes') and item['bytes'] > MAX_DOWNLOAD: raise ValueError('File exceeds 500 MiB limit')
    root = Path(output_dir or os.environ.get('FREEFOOTAGE_DIR', 'footage')).resolve()
    root.mkdir(parents=True, exist_ok=True)
    ext = {'video/webm': '.webm', 'video/ogg': '.ogv', 'video/mpeg': '.mpeg', 'video/mp4': '.mp4'}.get(item['mime'])
    if ext is None: raise ValueError('Unsupported video format')
    dest = root / (asset_id + ext)
    sidecar = root / (asset_id + '.license.json')
    if dest.exists() or sidecar.exists(): raise FileExistsError('Asset already exists; no overwrite')
    tmp = None
    written = []
    try:
        with build_opener(SafeRedirect()).open(Request(url, headers={'User-Agent': UA}), timeout=30) as response:
            if not safe_media(response.geturl()) or not response.headers.get_content_type().startswith('video/'):
                raise ValueError('Unexpected response type or URL')
            length = response.headers.get('Content-Length')
            if length and int(length) > MAX_DOWNLOAD: raise ValueError('File exceeds 500 MiB limit')
            with tempfile.NamedTemporaryFile(dir=root, delete=False) as f:
                tmp = Path(f.name)
                total = 0
                while chunk := response.read(1024 * 1024):
                    total += len(chunk)
                    if total > MAX_DOWNLOAD: raise ValueError('File exceeds 500 MiB limit')
                    f.write(chunk)
                if total == 0 or (length and total != int(length)): raise ValueError('Empty or incomplete download')
        with sidecar.open('x', encoding='utf-8') as f:
            written.append(sidecar)
            json.dump({**item, 'suggested_attribution': attribution(item)}, f, ensure_ascii=False, indent=2)
        os.link(tmp, dest)
        return {'path': str(dest), 'license_record': str(sidecar), 'bytes': total, 'attribution': attribution(item)}
    except Exception:
        for p in written: p.unlink(missing_ok=True)
        raise
    finally:
        if tmp: tmp.unlink(missing_ok=True)
