# Дополнительные товары: позиции прайса поставщика, которые не распознаёт скрипт Google-таблицы
# (пылесосы Dyson, очки Ray-Ban Meta Gen 3, Яндекс Мини 3 Про, Logitech, Samsung S25 Edge, Galaxy Fit3, MagSafe Duo).
# Вызывается из _sobrat-zagruzchiki-seo.py в начале «Сборки сайта»:
#   1) читает прайс поставщика (публичная выгрузка CSV);
#   2) цена = закупка × (1 + наценка) с округлением вверх до …990 — как в таблице (лист «Наценки»: Samsung 12 %, Dyson 10 %, остальное 10 %);
#   3) пишет site/dop-tovary.csv (его подмешивает youz.js и fid.py) и дописывает строки в data/products.csv рабочей копии,
#      чтобы генераторы сделали страницы моделей. data/products.csv сборка не коммитит — снимок прайса не меняется.
# Если поставщик недоступен — берётся прошлый site/dop-tovary.csv.
import csv, io, math, re, urllib.request, pathlib

SUP = 'https://docs.google.com/spreadsheets/d/1h-eY6WcRq8rK9G-ctf6VsbskHPnfsvBrV_vEDRM0eLg/export?format=csv&gid=0'
HEAD = ['Категория', 'Группа', 'Модель', 'Память', 'Опция', 'Цвет', 'Код цвета', 'Цена', 'Старая цена', 'Наличие', 'Бейдж', 'Фото',
        'Главная', 'Состояние', 'Цена по карте', 'Видео']
PCT = {'Samsung': 12, 'Dyson': 10}


def price(cost, cat):
    p = cost * (1 + PCT.get(cat, 10) / 100)
    return math.ceil((p + 10) / 1000) * 1000 - 10


def opts(rest):
    o = []
    if re.search(r'\(RU вилка\)', rest, re.I):
        o.append('RU вилка')
    return ' '.join(o)


def parse(brand, name):
    n = name.strip()
    m = re.match(r'^(Робот-пылесос|Пылесос) (Dyson .+?) \(([^)]*)\)(.*)$', n)
    if m:
        col = m.group(3).replace('\\', '/')
        rest = m.group(4)
        if col.lower() == 'ru вилка':
            col, rest = '', '(RU вилка)' + rest
        return dict(cat='Dyson', grp='Пылесосы', model=m.group(1) + ' ' + m.group(2).strip(), mem='', opt=opts(rest), col=col)
    m = re.match(r'^(Wayfarer|Aviator|Zena|Skyler|Headliner) Gen3(?:, (S|M|L))? \(([^)]*)\)', n)
    if m:
        return dict(cat='Умные очки', grp='Ray-Ban Meta', model='Ray-Ban Meta %s Gen 3' % m.group(1),
                    mem=('размер ' + m.group(2)) if m.group(2) else '', opt='', col=m.group(3))
    m = re.match(r'^Яндекс Мини 3 Про \(([^)]*)\)', n)
    if m:
        return dict(cat='Аудио', grp='Яндекс', model='Яндекс Станция Мини 3 Про', mem='', opt='', col=m.group(1))
    m = re.match(r'^S25 Edge (\d+)/(\d+) (.+)$', n)
    if m:
        return dict(cat='Samsung', grp='Galaxy S', model='Samsung Galaxy S25 Edge', mem='%s/%s ГБ' % (m.group(1), m.group(2)), opt='',
                    col=m.group(3).strip())
    m = re.match(r'^Galaxy Fit3 (.+)$', n)
    if m:
        return dict(cat='Умные часы', grp='Samsung', model='Samsung Galaxy Fit3', mem='', opt='', col=m.group(1).strip())
    if re.match(r'^МКПП Logitech Driving Force Shifter', n):
        return dict(cat='Консоли', grp='Logitech', model='Logitech Driving Force Shifter', mem='', opt='', col='')
    if n == 'Apple MagSafe Duo':
        return dict(cat='Аксессуары', grp='Apple', model='MagSafe Duo', mem='', opt='', col='')
    return None


def build(repo):
    repo = pathlib.Path(repo)
    out = repo / 'site' / 'dop-tovary.csv'
    try:
        txt = urllib.request.urlopen(SUP, timeout=60).read().decode('utf-8')
        rows = list(csv.reader(io.StringIO(txt)))[1:]
    except Exception as e:
        print('dop-tovary: поставщик недоступен (%s), оставляю прошлый файл' % e)
        rows = None
    if rows is not None:
        have = set()
        p = repo / 'data' / 'products.csv'
        for r in csv.DictReader(open(p, encoding='utf-8')):
            have.add((r['Модель'], r['Память'], r['Опция'], r['Цвет']))
        best = {}
        for r in rows:
            if len(r) < 3:
                continue
            cost = int(re.sub(r'\D', '', r[2]) or 0)
            it = parse(r[0], r[1]) if cost else None
            if not it:
                continue
            k = (it['model'], it['mem'], it['opt'], it['col'])
            if k in have or (k in best and best[k][0] <= cost):
                continue
            best[k] = (cost, it)
        res = []
        for k, (cost, it) in best.items():
            res.append([it['cat'], it['grp'], it['model'], it['mem'], it['opt'], it['col'], '', str(price(cost, it['cat'])), '', 'да',
                        '', '', '', '', '', ''])
        res.sort(key=lambda x: (x[0], x[2], x[3], x[5]))
        out.parent.mkdir(exist_ok=True)
        buf = io.StringIO(); csv.writer(buf, lineterminator='\n').writerows([HEAD] + res)
        out.write_text(buf.getvalue(), encoding='utf-8')
        print('dop-tovary: %d позиций' % len(res))
    # подмешиваем в рабочую копию снимка (один раз), чтобы генераторы увидели модели
    if out.exists():
        p = repo / 'data' / 'products.csv'
        base = p.read_text(encoding='utf-8')
        mark = repo / 'data' / '.dop-tovary-merged'
        if not mark.exists() and len(base) > 100:
            extra = list(csv.reader(io.StringIO(out.read_text(encoding='utf-8'))))[1:]
            if extra:
                buf = io.StringIO(); csv.writer(buf, lineterminator='\n').writerows(extra)
                p.write_text(base.rstrip('\n') + '\n' + buf.getvalue(), encoding='utf-8')
                mark.write_text('1\n')


if __name__ == '__main__':
    import sys
    build(sys.argv[1] if len(sys.argv) > 1 else '.')
