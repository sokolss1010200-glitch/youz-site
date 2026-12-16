# Пересобирает страницы сайта на хостинге reg.ru (папка site/) из свежих блоков sborka/zagruzchiki/seo/*.txt.
# Запуск (из корня репозитория, после генераторов — см. .github/workflows/sborka.yml):
#   python3 sborka/zagruzchiki/_sobrat-sait.py .
# Страница перезаписывается, только если поменялось что-то кроме номера коммита в коде (цены, тексты, товары).
# Что делает для каждой страницы seo/<имя>.txt (glavnaya → index):
#   - тело страницы = содержимое блока (картинки с tildacdn скачиваются в site/t/, как при переезде);
#   - title/description/og/canonical — из ../stranicy/seo-stranicy.json, если страница там есть;
#     иначе шапка остаётся как была (инфостраницы, каталог, блог);
#   - новых страниц (их ещё нет в site/) шапку собирает из seo-stranicy.json; без описания — пропускает;
#   - sitemap.xml пересобирается по всем страницам (lastmod = сегодня у изменённых).
# В конце печатает список изменённых файлов site/.
import hashlib, html, json, pathlib, re, subprocess, sys, urllib.request, datetime

HERE = pathlib.Path(__file__).parent
REPO = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.').resolve()
SITE = REPO / 'site'
SEO = {p['slug']: p for p in json.load(open(HERE.parent / 'stranicy' / 'seo-stranicy.json'))}
SKIP = {'404', 'yandex_1435fb25a1123af9', 'otzyv'}  # otzyv — служебная страница для клиентов, не в карту сайта
TCDN = re.compile(r'https://(?:static|thb)\.tildacdn\.(?:com|net)/[^"\'\s)<>]+')
assets = json.load(open(SITE / 't' / 'assets.json'))

def local(url):
    if url not in assets:
        name = url.split('?')[0].rstrip('/').split('/')[-1]
        fn = hashlib.md5(url.encode()).hexdigest()[:8] + '-' + name
        p = SITE / 't' / fn
        if not p.exists():
            p.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read())
        assets[url] = '/t/' + fn
    return assets[url]

def localize(body):
    ABS = lambda m: 'https://youz.store' + local(m.group(0))
    body = re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)',
                  lambda m: m.group(1) + TCDN.sub(ABS, m.group(2)) + m.group(3), body, flags=re.S)
    return TCDN.sub(lambda m: local(m.group(0)), body)

def meta_block(slug, title, descr, og_image=None):
    url = 'https://youz.store/' + ('' if slug == 'index' else slug)
    e = lambda s: html.escape(s, quote=True)
    m = (f'<title>{e(title)}</title> <meta name="description" content="{e(descr)}" /> '
         f'<meta property="og:url" content="{url}" /> <meta property="og:title" content="{e(title)}" /> '
         f'<meta property="og:description" content="{e(descr)}" /> <meta property="og:type" content="website" /> ')
    if og_image:
        m += f'<meta property="og:image" content="{og_image}" /> '
    return m + f'<link rel="canonical" href="{url}">'

sys.path.insert(0, str(HERE))
from _skorost import Skorost
SK = Skorost(REPO, SITE, local)  # шрифты, стили и youz.js со своего домена, миниатюры фото — см. _skorost.py
TEMPLATE = (SITE / 'iphone-18-pro.html').read_text(encoding='utf-8')
HEAD_RE = re.compile(r'(<meta name="viewport"[^>]*>\n)(.*?)(\n<meta name="format-detection")', re.S)
BODY_RE = re.compile(r'(<body>\n)(.*?)(\n<!-- Yandex\.Metrika)', re.S)

changed, new, skipped = [], [], []
# Раз в неделю (понедельник) и при ручном запуске (YZ_FULL=1) перезаписываем все страницы, чтобы в них обновился
# снимок кода (коммит S в загрузчике): он нужен, если у посетителя не отвечает GitHub API.
import os
FULL = os.environ.get('YZ_FULL') == '1' or datetime.datetime.utcnow().weekday() == 0
for f in sorted((HERE / 'seo').glob('*.txt')):
    slug = 'index' if f.stem == 'glavnaya' else f.stem
    if slug in SKIP:
        continue
    out = SITE / (slug + '.html')
    body = localize(f.read_text(encoding='utf-8').strip())
    if out.exists():
        page = out.read_text(encoding='utf-8')
    elif slug in SEO:
        page = TEMPLATE
        new.append(slug)
    else:
        skipped.append(slug); continue
    page2 = BODY_RE.sub(lambda m: m.group(1) + body + m.group(3), page, count=1)
    if slug in SEO:
        og = re.search(r'<meta property="og:image" content="([^"]+)"', (SITE / 'index.html').read_text(encoding='utf-8'))
        og = og.group(1) if og else None
        # картинка для соцсетей и поисковиков — фото товара этой страницы (из разметки Product / ItemList), иначе общая
        im = re.search(r'"@type": "(?:Product|ItemList)".*?"image": "(https://[^"]+)"', body, re.S)
        if im:
            og = im.group(1)
        page2 = HEAD_RE.sub(lambda m: m.group(1) + meta_block(slug, SEO[slug]['title'], SEO[slug]['descr'], og) + m.group(3), page2, count=1)
    page2 = SK.page(page2)
    norm = lambda t: re.sub(r'[0-9a-f]{7,40}', '', re.sub(r'\s+', ' ', t))  # без хешей коммитов и переносов
    if slug in new or FULL or norm(page2) != norm(page) or ('youz.js?v=%s"' % SK.jsv) not in page:
        out.write_text(page2, encoding='utf-8')
        changed.append(slug)

# Страницы моделей и вариантов, которых больше нет в прайсе: генератор их не создаёт, но они остаются в поиске.
# Обновляем на них код сайта (иначе работает старый youz.js) и убираем из title/description прежнюю цену.
zhivye = {('index' if f.stem == 'glavnaya' else f.stem) for f in (HERE / 'seo').glob('*.txt')}
starye = []
for out in sorted(SITE.glob('*.html')):
    page = out.read_text(encoding='utf-8')
    if out.stem in zhivye or 'YZ_MODEL=' not in page:
        continue
    page2 = SK.page(page)
    cut = page2.find('</head>')
    head = re.sub(r'(<title>[^<]*?) — цена от [\d\s\u00a0\u202f]+₽', r'\1', page2[:cut])
    head = re.sub(r'(content="[^"]*?) — цена от [\d\s\u00a0\u202f]+₽', r'\1', head)
    page2 = head + page2[cut:]
    if page2 != page:
        out.write_text(page2, encoding='utf-8')
        starye.append(out.stem)
print('нет в прайсе, обновлён код:', len(starye))

json.dump(assets, open(SITE / 't' / 'assets.json', 'w'), indent=1)

# товарный фид для Яндекс Товаров на нашем домене (raw.githubusercontent отдаёт text/plain — Товары его не принимают).
# Ссылки /model?m=<модель>&mem=… меняем на постоянные страницы моделей: /<страница>?mem=…
FEED = REPO / 'data' / 'feed.yml'
if FEED.exists():
    murl = {}
    for e in SEO.values():
        if e.get('kind') == 'model' and e.get('model') and e['model'] not in murl:
            murl[e['model']] = e['slug']
    def fix(m):
        url = html.unescape(m.group(1))
        mm = re.match(r'https://youz\.store/model\?m=([^&]+)(.*)$', url)
        if mm:
            from urllib.parse import unquote
            page = murl.get(unquote(mm.group(1)))
            if page and (SITE / (page + '.html')).exists():
                rest = mm.group(2).lstrip('&')
                url = 'https://youz.store/%s%s' % (page, ('?' + rest) if rest else '')
        return '<url>%s</url>' % html.escape(url, quote=False)
    feed = re.sub(r'<url>([^<]*)</url>', fix, FEED.read_text(encoding='utf-8'))
    # картинки с Тильды — на свои копии в site/t/ (после отключения Тильды её CDN может пропасть)
    feed = re.sub(r'<picture>([^<]+)</picture>',
                  lambda m: '<picture>%s</picture>' % (('https://youz.store' + local(html.unescape(m.group(1))))
                                                       if TCDN.fullmatch(html.unescape(m.group(1))) else m.group(1)), feed)
    json.dump(assets, open(SITE / 't' / 'assets.json', 'w'), indent=1)
    old_feed = (SITE / 'feed.xml').read_text(encoding='utf-8') if (SITE / 'feed.xml').exists() else ''
    if feed != old_feed:
        (SITE / 'feed.xml').write_text(feed, encoding='utf-8')
    print('фид: предложений', feed.count('<offer '), '| ссылок на /model осталось', feed.count('youz.store/model?'))

    # тот же каталог для Google Merchant Center (формат RSS 2.0 + g:) — https://youz.store/google-feed.xml
    # Картинки — копии на нашем домене (site/g/): jsDelivr иногда отвечает Google ошибкой, и товар отклоняют.
    # Вместо уменьшенных копий с Тильды (yz-aNNN) — оригиналы в высоком разрешении (img/yz-hNNN); узкие фото — квадратная копия img/<имя>-sq.webp.
    gx = lambda s: html.escape(html.unescape(s or ''), quote=False)
    import shutil
    from urllib.parse import urlparse, parse_qs, unquote
    GDIR = SITE / 'g'; GDIR.mkdir(exist_ok=True)
    def gimg(u):
        u = html.unescape(u or '')
        src = None
        m = re.search(r'yz-a(\d{3})\.webp', u)
        if m and (REPO / 'img' / ('yz-h%s.webp' % m.group(1))).exists():
            src = REPO / 'img' / ('yz-h%s.webp' % m.group(1))
        m = re.search(r'(?:jsdelivr\.net/gh/[^/]+/[^@]+@[^/]+|youz\.store)/(img/[^?#]+)', u)
        if not src and m and (REPO / m.group(1)).exists():
            src = REPO / m.group(1)
        if not src and u.startswith('https://youz.store/t/') and (SITE / u[len('https://youz.store/'):]).exists():
            src = SITE / u[len('https://youz.store/'):]
        if not src:
            return u
        sq = src.with_name(src.stem + '-sq' + src.suffix)
        if (REPO / 'img' / sq.name).exists():
            src = REPO / 'img' / sq.name
        # Google: с 2027 г. фото меньше 500x500 отклоняются — маленькие кладём на белый квадрат 500x500 (или по большей стороне)
        try:
            from PIL import Image
            im = Image.open(src); w, h = im.size
        except Exception:
            Image = None; w = h = 10 ** 4
        if Image is not None and min(w, h) < 500:
            import hashlib
            name = '%s-p%s.webp' % (src.stem, hashlib.md5(src.read_bytes()).hexdigest()[:6])
            out = GDIR / name
            if not out.exists():
                side = max(500, w, h)
                k = max(1.0, side * 0.9 / max(w, h))
                im = im.convert('RGBA')
                if k > 1:
                    im = im.resize((round(w * k), round(h * k)), Image.LANCZOS)
                bg = Image.new('RGB', (side, side), (255, 255, 255))
                bg.paste(im, ((side - im.size[0]) // 2, (side - im.size[1]) // 2), im)
                bg.save(out, 'WEBP', quality=88, method=4)
            return 'https://youz.store/g/' + name
        out = GDIR / src.name
        if not out.exists() or out.stat().st_size != src.stat().st_size:
            shutil.copyfile(src, out)
        return 'https://youz.store/g/' + src.name
    GCAT = {'iPhone': '267', 'Samsung': '267', 'Android': '267', 'iPad': '4745'}
    cats = dict(re.findall(r'<category id="(\d+)">([^<]+)</category>', feed))
    items = []
    for o in re.finditer(r'<offer id="([^"]+)" available="([^"]+)">(.*?)</offer>', feed, re.S):
        oid, av, body = o.groups()
        g = lambda tag: (re.search(r'<%s>(.*?)</%s>' % (tag, tag), body, re.S) or [None, ''])[1]
        if not g('price') or not g('picture'):
            continue
        name, cat, url = html.unescape(g('name')), cats.get(g('categoryId'), ''), html.unescape(g('url'))
        q = parse_qs(urlparse(url).query)
        extra = ''
        gc = GCAT.get(cat)
        if gc and re.search(r'\b(tab|pad|watch|buds|fit|ring)\b', name, re.I) and cat != 'iPad':
            gc = None  # планшеты/часы/наушники Samsung — не телефоны
        if gc:
            extra += '<g:google_product_category>%s</g:google_product_category>\n' % gc
        if q.get('c'):
            extra += '<g:color>%s</g:color>\n' % gx(q['c'][0])
        if q.get('mem') and re.search(r'[ГТ]Б', q['mem'][0]):
            extra += ('<g:product_detail><g:section_name>Память</g:section_name><g:attribute_name>Объём памяти</g:attribute_name>'
                      '<g:attribute_value>%s</g:attribute_value></g:product_detail>\n') % gx(q['mem'][0])
        if q and urlparse(url).path.strip('/') and urlparse(url).path.strip('/') != 'model':
            extra += '<g:item_group_id>%s</g:item_group_id>\n' % gx(urlparse(url).path.strip('/'))
        items.append('<item>\n<g:id>%s</g:id>\n<g:title>%s</g:title>\n<g:description>%s</g:description>\n'
                     '<g:link>%s</g:link>\n<g:image_link>%s</g:image_link>\n<g:price>%s RUB</g:price>\n'
                     '<g:availability>%s</g:availability>\n<g:condition>new</g:condition>\n<g:brand>%s</g:brand>\n'
                     '<g:identifier_exists>no</g:identifier_exists>\n<g:product_type>%s</g:product_type>\n%s</item>' % (
                         oid, gx(g('name'))[:150], gx(g('description'))[:5000], gx(g('url')), gx(gimg(g('picture'))), g('price'),
                         'in_stock' if av == 'true' else 'out_of_stock', gx(g('vendor')) or 'ЮZ Store', gx(cat), extra))
    gfeed = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0">\n<channel>\n'
             '<title>ЮZ Store</title>\n<link>https://youz.store</link>\n<description>Магазин техники ЮZ, Ханты-Мансийск</description>\n'
             + '\n'.join(items) + '\n</channel>\n</rss>\n')
    gp = SITE / 'google-feed.xml'
    if not gp.exists() or gp.read_text(encoding='utf-8') != gfeed:
        gp.write_text(gfeed, encoding='utf-8')
    print('фид Google: товаров', len(items))

# Страницы без своего блока в seo/ (выкуп, отзыв): старый загрузчик подменял их текст содержимым pages/trade-in.html — оставляем их текст, код берём с нашего домена
for f in SITE.glob('*.html'):
    t = f.read_text(encoding='utf-8')
    if "K='yz-ref'" in t or (FULL and f.stem in ('otzyv', 'vykup-iphone')):
        n = SK.page(t)
        if n != t:
            f.write_text(n, encoding='utf-8')
            if f.stem not in SKIP:
                changed.append(f.stem)

# Фото и файлы — на нашем хостинге: img/ и docs/ из корня копируем в site/, ссылки на jsDelivr (отказывает репозиториям > 50 МБ) меняем на свои
import shutil as _sh
for d in ('img', 'docs'):
    (SITE / d).mkdir(exist_ok=True)
    for f in (REPO / d).iterdir():
        o = SITE / d / f.name
        if f.is_file() and (not o.exists() or o.read_bytes() != f.read_bytes()):
            _sh.copyfile(f, o)
_JD = re.compile(r"https://cdn\.jsdelivr\.net/gh/sokolss1010200-glitch/youz-site@\w+/(?=img/|docs/|';)")
for f in [*SITE.glob('*.html'), *SITE.glob('*.xml')]:
    t = f.read_text(encoding='utf-8')
    n = _JD.sub('https://youz.store/', t)
    if n != t:
        f.write_text(n, encoding='utf-8')

# sitemap: все страницы, lastmod — из старой карты, у изменённых сегодня
old = dict(re.findall(r'<loc>https://youz\.store/?([^<]*)</loc>\s*<lastmod>([^<]+)</lastmod>', (SITE / 'sitemap.xml').read_text()))
now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S+00:00')
slugs = sorted(p.stem for p in SITE.glob('*.html') if p.stem not in SKIP)
rows = []
for s in slugs:
    loc = '' if s == 'index' else s
    lm = now if s in changed else old.get(loc, now)
    rows.append(f'\t<url>\n\t\t<loc>https://youz.store/{loc}</loc>\n\t\t<lastmod>{lm}</lastmod>\n\t</url>')
(SITE / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + '\n'.join(rows) + '\n</urlset>\n')

st = subprocess.run(['git', '-C', str(REPO), 'status', '--short', '--', 'site'], capture_output=True, text=True).stdout
files = [l[3:] for l in st.splitlines()]
print('страниц обновлено:', len(changed), '| новых:', len(new), new, '| без описания (пропущены):', skipped)
print('файлов site/ к заливке в main:', len(files))
for x in files:
    print(' ', x)
