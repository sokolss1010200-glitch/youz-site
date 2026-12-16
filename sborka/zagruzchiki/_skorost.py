# Ускорение страниц youz.store (PageSpeed). Вызывается из _sobrat-sait.py для каждой страницы.
#   - шрифты Onest/Unbounded лежат у нас (site/fonts/), без запросов к Google Fonts;
#   - youz.css встраивается в <head> (нет запроса, блокирующего отрисовку);
#   - youz.js отдаётся с нашего домена (site/youz.js?v=<хеш>), без запроса к GitHub API и повторной загрузки стилей;
#   - картинки tildacdn в youz.js заменяются на локальные /t/…;
#   - для фото в карточках и плитках — уменьшенные копии site/s/ (до 500 px), большие остаются для страниц товара;
#   - главное фото первого экрана (fetchpriority="high") загружается заранее (preload).
import hashlib, json, pathlib, re

BOX = 500  # максимальная сторона уменьшенной копии
# ширина главного фото на экране: телефон — высота 290 px (≈241 px в ширину; ставим 236, чтобы при плотности 1,75 бралась копия 415w), компьютер — до 540 px в высоту (≈448 px)
HERO_SIZES = '(max-width: 960px) 236px, 448px'

class Skorost:
    def __init__(self, repo, site, local):
        self.repo, self.site = repo, site
        self.fonts = (site / 'fonts' / 'fonts.css').read_text(encoding='utf-8').strip()
        css = (repo / 'youz.css').read_text(encoding='utf-8')
        css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
        self.css = re.sub(r'\n\s*', '\n', css).strip().replace('</', '<\\/')
        js = (repo / 'youz.js').read_text(encoding='utf-8')
        js = re.sub(r'https://static\.tildacdn\.(?:com|net)/[^"\'\s)<>]+', lambda m: self._loc(local, m.group(0)), js)
        self.jsv = hashlib.md5(js.encode()).hexdigest()[:10]
        p = site / 'youz.js'
        if not p.exists() or p.read_text(encoding='utf-8') != js:
            p.write_text(js, encoding='utf-8')
        self.thumbs = self._miniatury()

    @staticmethod
    def _loc(local, u):
        try:
            return local(u)
        except Exception:
            return u

    def _miniatury(self):
        out = self.site / 's'
        out.mkdir(exist_ok=True)
        idx_p = out / 'index.json'
        idx = json.loads(idx_p.read_text()) if idx_p.exists() else {}
        try:
            from PIL import Image
        except Exception:
            Image = None
        src = [(p, p.name) for p in sorted((self.repo / 'img').glob('*.webp'))]
        src += [(p, 't-' + p.name) for p in sorted((self.site / 't').glob('*.webp'))]
        for p, name in src:
            h = hashlib.md5(p.read_bytes()).hexdigest()[:10]
            dst = out / name
            if idx.get(name) == h and dst.exists():
                continue
            if Image is None:
                continue
            try:
                im = Image.open(p)
                if max(im.size) <= BOX:
                    dst.write_bytes(p.read_bytes())
                else:
                    im.thumbnail((BOX, BOX), Image.LANCZOS)
                    im.save(dst, 'WEBP', quality=78, method=4)
                idx[name] = h
            except Exception as e:
                print('миниатюра не сделана', name, e)
        idx_p.write_text(json.dumps(idx, ensure_ascii=False, indent=0, sort_keys=True))
        return {n for n in idx if (out / n).exists()}

    def _srcset(self, u):
        """srcset «миниатюра 500w, оригинал Nw» для локального фото /t/…; None, если нет миниатюры или Pillow."""
        m = re.match(r'(?:https://youz\.store)?/t/([\w.-]+\.webp)$', u)
        if not m or 't-' + m.group(1) not in self.thumbs:
            return None
        try:
            from PIL import Image
            w0 = Image.open(self.site / 't' / m.group(1)).size[0]
            w1 = Image.open(self.site / 's' / ('t-' + m.group(1))).size[0]
        except Exception:
            return None
        if w1 >= w0:
            return None
        return '/s/t-%s %dw, /t/%s %dw' % (m.group(1), w1, m.group(1), w0)

    def _thumb(self, u):
        m = re.search(r'/img/([\w.-]+\.webp)$', u) if 'jsdelivr.net/gh/' in u or u.startswith('https://youz.store/img/') else None
        if m and m.group(1) in self.thumbs:
            return '/s/' + m.group(1)
        m = re.match(r'(?:https://youz\.store)?/t/([\w.-]+\.webp)$', u)
        if m and 't-' + m.group(1) in self.thumbs:
            return '/s/t-' + m.group(1)
        return None

    def page(self, page):
        # 1) убрать из тела шрифты Google, preconnect и внешний youz.css
        page = re.sub(r'<link rel="preconnect" href="https://(?:fonts\.googleapis\.com|fonts\.gstatic\.com|cdn\.jsdelivr\.net)"[^>]*>\n?', '', page)
        page = re.sub(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com/[^"]*">\n?', '', page)
        page = re.sub(r'<link id="yz-css0" rel="stylesheet" href="[^"]*">\n?', '', page)
        # 2) загрузчик → прямое подключение youz.js с нашего домена
        def loader(m):
            model, repo, sha = m.group(1), m.group(2), m.group(3)
            return ('<script>%swindow.YZ_BASE=\'https://youz.store/\';</script>\n'
                    '<script src="/youz.js?v=%s" defer></script>' % (model, self.jsv))
        page = re.sub(r"<script>\n\(function\(\)\{(.*?)var R='([^']+)',P='[^']*',K='yz-ref',S='([0-9a-f]{40})'.*?\n\}\)\(\);\n</script>",
                      loader, page, count=1, flags=re.S)
        page = re.sub(r'<script src="/youz\.js\?v=[0-9a-f]+" defer>', '<script src="/youz.js?v=%s" defer>' % self.jsv, page)
        # 3) уменьшенные копии для ленивых картинок (карточки, плитки)
        def img(m):
            tag = m.group(0)
            if 'loading="lazy"' not in tag:
                return tag
            s = re.search(r'src="([^"]+)"', tag)
            t = s and self._thumb(s.group(1))
            return tag.replace(s.group(0), 'src="%s"' % t) if t else tag
        page = re.sub(r'<img\b[^>]*>', img, page)
        # 3б) Метрика: запуск после полной загрузки страницы + 1,5 с (раньше — через 2 с после разбора HTML,
        #     и на медленном мобильном её tag.js 70 КБ делил канал с главным фото). Визиты и Вебвизор считаются как раньше.
        page = re.sub(r'(<!-- Yandex\.Metrika counter \d+ -->\n<script>)setTimeout\(function\(\)\{(.*?)\},2000\);(</script>)',
                      lambda m: m.group(1) + "(function(f){function g(){setTimeout(f,1500)}if(document.readyState==='complete')g();else addEventListener('load',g)})(function(){"
                      + m.group(2) + '});' + m.group(3), page, count=1, flags=re.S)
        # 4) главное фото первого экрана: телефонам — уменьшенная копия (srcset), и её же грузим заранее (preload).
        #    Шрифт заранее не грузим: на медленной сети он отбирал канал у фото (LCP).
        pre = ''
        hm = re.search(r'<img\b[^>]*fetchpriority="high"[^>]*>', page)
        if hm:
            tag = hm.group(0)
            src = re.search(r'src="([^"]+)"', tag).group(1)
            ss = self._srcset(src)
            if ss and 'srcset=' not in tag:
                page = page.replace(tag, tag.replace('<img ', '<img srcset="%s" sizes="%s" ' % (ss, HERO_SIZES), 1), 1)
            pre = ('<link rel="preload" as="image" imagesrcset="%s" imagesizes="%s" fetchpriority="high">\n' % (ss, HERO_SIZES) if ss
                   else '<link rel="preload" as="image" href="%s" fetchpriority="high">\n' % src)
        # предзагрузка страницы, когда посетитель навёл курсор на ссылку (или коснулся её) — переход почти мгновенный.
        # Только prefetch (HTML), без prerender: скрипты и Метрика не запускаются заранее.
        spec = ('<script type="speculationrules">{"prefetch":[{"where":{"and":[{"href_matches":"/*"},'
                '{"not":{"href_matches":"/*.php"}},{"not":{"selector_matches":"[target=_blank],[download]"}}]},'
                '"eagerness":"moderate"}]}</script>\n')
        block = ('<!--yz-speed-->\n' + pre + spec
                 + '<style id="yz-fonts">%s</style>\n<style id="yz-css0">\n%s\n</style>\n<!--/yz-speed-->\n' % (self.fonts, self.css))
        page = re.sub(r'<!--yz-speed-->.*?<!--/yz-speed-->\n', '', page, flags=re.S)
        return page.replace('</head>', block + '</head>', 1)
