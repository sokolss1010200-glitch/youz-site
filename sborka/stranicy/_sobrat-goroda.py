# Страницы «Купить iPhone в <город/посёлок ХМАО>» с доставкой из магазина в Ханты-Мансийске + общая страница /dostavka-hmao.
# Запуск:  python3 _sobrat-goroda.py <папка клона youz-site>   (после _sobrat-seo-kategorii-modeli.py — он перезаписывает seo-stranicy.json)
# Что делает:
#   1) pages/<адрес>.html — страница населённого пункта (основа — pages/dostavka.html: шапка, подвал, «Популярные запросы»);
#   2) pages/dostavka-hmao.html — все города и посёлки округа по районам со ссылками;
#   3) ../zagruzchiki/seo/<адрес>.txt — блоки T123 с готовым текстом (разметка ElectronicsStore + BreadcrumbList + FAQPage);
#   4) дописывает страницы в seo-stranicy.json (kind = city) — заголовки и описания для Тильды.
# Цены берутся из снимка data/products.csv. Факты о доставке — только те, что есть на странице /dostavka.
import csv, json, pathlib, re, sys, html as H

REPO = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.')
HERE = pathlib.Path(__file__).parent
ZAG = HERE.parent / 'zagruzchiki'

src = (ZAG / '_sobrat-zagruzchiki-seo.py').read_text(encoding='utf-8')
head = src.split('for name, (page, model) in PAGES.items():')[0]
ns = {'__file__': str(ZAG / '_sobrat-zagruzchiki-seo.py')}
_argv = sys.argv; sys.argv = [sys.argv[0], str(REPO)]
exec(compile(head, 'seo-head', 'exec'), ns)
sys.argv = _argv
TPL, hs, STORE, SHA, REPO_NAME = ns['TPL'], ns['hs'], ns['STORE'], ns['SHA'], ns['REPO']

# --- населённые пункты: (именительный, где — «в …», откуда — «из …», куда — «в …», район) ---
# район None — город окружного значения
T = [
    ('Сургут', 'в Сургуте', 'из Сургута', 'в Сургут', None),
    ('Нижневартовск', 'в Нижневартовске', 'из Нижневартовска', 'в Нижневартовск', None),
    ('Нефтеюганск', 'в Нефтеюганске', 'из Нефтеюганска', 'в Нефтеюганск', None),
    ('Нягань', 'в Нягани', 'из Нягани', 'в Нягань', None),
    ('Когалым', 'в Когалыме', 'из Когалыма', 'в Когалым', None),
    ('Мегион', 'в Мегионе', 'из Мегиона', 'в Мегион', None),
    ('Урай', 'в Урае', 'из Урая', 'в Урай', None),
    ('Лангепас', 'в Лангепасе', 'из Лангепаса', 'в Лангепас', None),
    ('Пыть-Ях', 'в Пыть-Яхе', 'из Пыть-Яха', 'в Пыть-Ях', None),
    ('Радужный', 'в Радужном', 'из Радужного', 'в Радужный', None),
    ('Югорск', 'в Югорске', 'из Югорска', 'в Югорск', None),
    ('Покачи', 'в Покачах', 'из Покачей', 'в Покачи', None),
    ('Высокий', 'в Высоком', 'из Высокого', 'в Высокий', None),
    # Ханты-Мансийский район
    ('Горноправдинск', 'в Горноправдинске', 'из Горноправдинска', 'в Горноправдинск', 'Ханты-Мансийский'),
    ('Луговской', 'в Луговском', 'из Луговского', 'в Луговской', 'Ханты-Мансийский'),
    ('Кедровый', 'в Кедровом', 'из Кедрового', 'в Кедровый', 'Ханты-Мансийский'),
    ('Красноленинский', 'в Красноленинском', 'из Красноленинского', 'в Красноленинский', 'Ханты-Мансийский'),
    ('Сибирский', 'в Сибирском', 'из Сибирского', 'в Сибирский', 'Ханты-Мансийский'),
    ('Цингалы', 'в Цингалах', 'из Цингал', 'в Цингалы', 'Ханты-Мансийский'),
    ('Шапша', 'в Шапше', 'из Шапши', 'в Шапшу', 'Ханты-Мансийский'),
    ('Выкатной', 'в Выкатном', 'из Выкатного', 'в Выкатной', 'Ханты-Мансийский'),
    ('Селиярово', 'в Селиярово', 'из Селиярово', 'в Селиярово', 'Ханты-Мансийский'),
    ('Бобровский', 'в Бобровском', 'из Бобровского', 'в Бобровский', 'Ханты-Мансийский'),
    ('Нялинское', 'в Нялинском', 'из Нялинского', 'в Нялинское', 'Ханты-Мансийский'),
    ('Кышик', 'в Кышике', 'из Кышика', 'в Кышик', 'Ханты-Мансийский'),
    ('Согом', 'в Согоме', 'из Согома', 'в Согом', 'Ханты-Мансийский'),
    # Нефтеюганский район
    ('Пойковский', 'в Пойковском', 'из Пойковского', 'в Пойковский', 'Нефтеюганский'),
    ('Салым', 'в Салыме', 'из Салыма', 'в Салым', 'Нефтеюганский'),
    ('Сингапай', 'в Сингапае', 'из Сингапая', 'в Сингапай', 'Нефтеюганский'),
    ('Каркатеевы', 'в Каркатеевах', 'из Каркатеев', 'в Каркатеевы', 'Нефтеюганский'),
    ('Куть-Ях', 'в Куть-Яхе', 'из Куть-Яха', 'в Куть-Ях', 'Нефтеюганский'),
    ('Чеускино', 'в Чеускино', 'из Чеускино', 'в Чеускино', 'Нефтеюганский'),
    ('Усть-Юган', 'в Усть-Югане', 'из Усть-Югана', 'в Усть-Юган', 'Нефтеюганский'),
    ('Лемпино', 'в Лемпино', 'из Лемпино', 'в Лемпино', 'Нефтеюганский'),
    ('Юганская Обь', 'в Юганской Оби', 'из Юганской Оби', 'в Юганскую Обь', 'Нефтеюганский'),
    ('Сентябрьский', 'в Сентябрьском', 'из Сентябрьского', 'в Сентябрьский', 'Нефтеюганский'),
    # Сургутский район
    ('Лянтор', 'в Лянторе', 'из Лянтора', 'в Лянтор', 'Сургутский'),
    ('Фёдоровский', 'в Фёдоровском', 'из Фёдоровского', 'в Фёдоровский', 'Сургутский'),
    ('Белый Яр', 'в Белом Яре', 'из Белого Яра', 'в Белый Яр', 'Сургутский'),
    ('Барсово', 'в Барсово', 'из Барсово', 'в Барсово', 'Сургутский'),
    ('Солнечный', 'в Солнечном', 'из Солнечного', 'в Солнечный', 'Сургутский'),
    ('Нижнесортымский', 'в Нижнесортымском', 'из Нижнесортымского', 'в Нижнесортымский', 'Сургутский'),
    ('Русскинская', 'в Русскинской', 'из Русскинской', 'в Русскинскую', 'Сургутский'),
    ('Ульт-Ягун', 'в Ульт-Ягуне', 'из Ульт-Ягуна', 'в Ульт-Ягун', 'Сургутский'),
    ('Локосово', 'в Локосово', 'из Локосово', 'в Локосово', 'Сургутский'),
    ('Сытомино', 'в Сытомино', 'из Сытомино', 'в Сытомино', 'Сургутский'),
    ('Угут', 'в Угуте', 'из Угута', 'в Угут', 'Сургутский'),
    # Нижневартовский район
    ('Излучинск', 'в Излучинске', 'из Излучинска', 'в Излучинск', 'Нижневартовский'),
    ('Новоаганск', 'в Новоаганске', 'из Новоаганска', 'в Новоаганск', 'Нижневартовский'),
    ('Ваховск', 'в Ваховске', 'из Ваховска', 'в Ваховск', 'Нижневартовский'),
    ('Покур', 'в Покуре', 'из Покура', 'в Покур', 'Нижневартовский'),
    ('Ларьяк', 'в Ларьяке', 'из Ларьяка', 'в Ларьяк', 'Нижневартовский'),
    ('Аган', 'в Агане', 'из Агана', 'в Аган', 'Нижневартовский'),
    ('Охтеурье', 'в Охтеурье', 'из Охтеурья', 'в Охтеурье', 'Нижневартовский'),
    ('Зайцева Речка', 'в Зайцевой Речке', 'из Зайцевой Речки', 'в Зайцеву Речку', 'Нижневартовский'),
    ('Корлики', 'в Корликах', 'из Корликов', 'в Корлики', 'Нижневартовский'),
    ('Варьёган', 'в Варьёгане', 'из Варьёгана', 'в Варьёган', 'Нижневартовский'),
    ('Вата', 'в Вате', 'из Ваты', 'в Вату', 'Нижневартовский'),
    # Октябрьский район
    ('Октябрьское', 'в Октябрьском', 'из Октябрьского', 'в Октябрьское', 'Октябрьский'),
    ('Андра', 'в Андре', 'из Андры', 'в Андру', 'Октябрьский'),
    ('Приобье', 'в Приобье', 'из Приобья', 'в Приобье', 'Октябрьский'),
    ('Талинка', 'в Талинке', 'из Талинки', 'в Талинку', 'Октябрьский'),
    ('Унъюган', 'в Унъюгане', 'из Унъюгана', 'в Унъюган', 'Октябрьский'),
    ('Перегрёбное', 'в Перегрёбном', 'из Перегрёбного', 'в Перегрёбное', 'Октябрьский'),
    ('Шеркалы', 'в Шеркалах', 'из Шеркал', 'в Шеркалы', 'Октябрьский'),
    ('Карымкары', 'в Карымкарах', 'из Карымкар', 'в Карымкары', 'Октябрьский'),
    ('Сергино', 'в Сергино', 'из Сергино', 'в Сергино', 'Октябрьский'),
    # Советский район
    ('Советский', 'в Советском', 'из Советского', 'в Советский', 'Советский'),
    ('Пионерский', 'в Пионерском', 'из Пионерского', 'в Пионерский', 'Советский'),
    ('Агириш', 'в Агирише', 'из Агириша', 'в Агириш', 'Советский'),
    ('Зеленоборск', 'в Зеленоборске', 'из Зеленоборска', 'в Зеленоборск', 'Советский'),
    ('Малиновский', 'в Малиновском', 'из Малиновского', 'в Малиновский', 'Советский'),
    ('Таёжный', 'в Таёжном', 'из Таёжного', 'в Таёжный', 'Советский'),
    ('Коммунистический', 'в Коммунистическом', 'из Коммунистического', 'в Коммунистический', 'Советский'),
    ('Алябьевский', 'в Алябьевском', 'из Алябьевского', 'в Алябьевский', 'Советский'),
    # Кондинский район
    ('Междуреченский', 'в Междуреченском', 'из Междуреченского', 'в Междуреченский', 'Кондинский'),
    ('Кондинское', 'в Кондинском', 'из Кондинского', 'в Кондинское', 'Кондинский'),
    ('Мортка', 'в Мортке', 'из Мортки', 'в Мортку', 'Кондинский'),
    ('Куминский', 'в Куминском', 'из Куминского', 'в Куминский', 'Кондинский'),
    ('Луговой', 'в Луговом', 'из Лугового', 'в Луговой', 'Кондинский'),
    ('Половинка', 'в Половинке', 'из Половинки', 'в Половинку', 'Кондинский'),
    ('Мулымья', 'в Мулымье', 'из Мулымьи', 'в Мулымью', 'Кондинский'),
    ('Шугур', 'в Шугуре', 'из Шугура', 'в Шугур', 'Кондинский'),
    ('Леуши', 'в Леушах', 'из Леуш', 'в Леуши', 'Кондинский'),
    ('Ягодный', 'в Ягодном', 'из Ягодного', 'в Ягодный', 'Кондинский'),
    ('Болчары', 'в Болчарах', 'из Болчар', 'в Болчары', 'Кондинский'),
    # Берёзовский район
    ('Берёзово', 'в Берёзово', 'из Берёзово', 'в Берёзово', 'Берёзовский'),
    ('Игрим', 'в Игриме', 'из Игрима', 'в Игрим', 'Берёзовский'),
    ('Саранпауль', 'в Саранпауле', 'из Саранпауля', 'в Саранпауль', 'Берёзовский'),
    ('Светлый', 'в Светлом', 'из Светлого', 'в Светлый', 'Берёзовский'),
    ('Хулимсунт', 'в Хулимсунте', 'из Хулимсунта', 'в Хулимсунт', 'Берёзовский'),
    ('Приполярный', 'в Приполярном', 'из Приполярного', 'в Приполярный', 'Берёзовский'),
    ('Сосьва', 'в Сосьве', 'из Сосьвы', 'в Сосьву', 'Берёзовский'),
    # Белоярский район
    ('Белоярский', 'в Белоярском', 'из Белоярского', 'в Белоярский', 'Белоярский'),
    ('Сосновка', 'в Сосновке', 'из Сосновки', 'в Сосновку', 'Белоярский'),
    ('Лыхма', 'в Лыхме', 'из Лыхмы', 'в Лыхму', 'Белоярский'),
    ('Верхнеказымский', 'в Верхнеказымском', 'из Верхнеказымского', 'в Верхнеказымский', 'Белоярский'),
    ('Полноват', 'в Полновате', 'из Полновата', 'в Полноват', 'Белоярский'),
    ('Казым', 'в Казыме', 'из Казыма', 'в Казым', 'Белоярский'),
]
# Районные центры, которые сами — города района (для текста «районный центр»)
CENTER = {'Советский': 'Советский', 'Белоярский': 'Белоярский', 'Октябрьский': 'Октябрьское', 'Кондинский': 'Междуреченский',
          'Берёзовский': 'Берёзово', 'Сургутский': 'Сургут', 'Нефтеюганский': 'Нефтеюганск', 'Нижневартовский': 'Нижневартовск',
          'Ханты-Мансийский': 'Ханты-Мансийск'}
# Подсказка рядом: ближайший крупный город округа (для текста про район)
CITY_OF = {'Сургутский': 'Сургут', 'Нефтеюганский': 'Нефтеюганск', 'Нижневартовский': 'Нижневартовск'}

# Координаты, тип и численность — из OpenStreetMap (goroda-geo.json, собрано один раз, в сборке сеть не нужна).
import math
GEO = json.loads((HERE / 'goroda-geo.json').read_text(encoding='utf-8'))
def dist_km(n):
    a, b = GEO.get('Ханты-Мансийск'), GEO.get(n)
    if not a or not b:
        return None
    p1, p2 = math.radians(a['lat']), math.radians(b['lat']); dl = math.radians(b['lon'] - a['lon'])
    return round(2 * 6371 * math.asin(math.sqrt(math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2)))
def people(n):
    try:
        v = int(re.sub(r'\D', '', str((GEO.get(n) or {}).get('population') or '')))
    except ValueError:
        return ''
    if v >= 10000:
        return 'около %d тыс. жителей' % round(v / 1000)
    if v >= 1000:
        return 'около %s тыс. жителей' % (('%.1f' % (v / 1000)).replace('.', ',').replace(',0', ''))
    return 'около %d жителей' % (round(v / 50) * 50) if v else ''

TR = dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя', ['a', 'b', 'v', 'g', 'd', 'e', 'e', 'zh', 'z', 'i', 'y', 'k', 'l', 'm', 'n', 'o', 'p', 'r', 's', 't', 'u', 'f',
                                                     'kh', 'ts', 'ch', 'sh', 'sch', '', 'y', '', 'e', 'yu', 'ya']))
def translit(s):
    s = ''.join(TR.get(c, c) for c in s.lower())
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

def esc(s):
    return H.escape(str(s), quote=True)

def rub(v):
    return '{:,}'.format(int(v)).replace(',', ' ') + ' ₽'

# --- цены ---
rows = [r for r in csv.DictReader(open(REPO / 'data/products.csv', encoding='utf-8'))
        if r['Цена'].strip() and r['Наличие'].strip().lower() != 'нет']
def num(x):
    x = re.sub(r'[^\d]', '', x or '')
    return int(x) if x else 0
MIN, CATMIN = {}, {}
for r in rows:
    p = num(r['Цена'])
    if not p:
        continue
    MIN[r['Модель']] = min(MIN.get(r['Модель'], p), p)
    if p >= 5000:  # без копеечных аксессуаров (плёнки, подставки) — цена «от» по технике
        CATMIN[r['Категория']] = min(CATMIN.get(r['Категория'], p), p)
SEO = json.loads((HERE / 'seo-stranicy.json').read_text(encoding='utf-8'))
SEO = [p for p in SEO if p.get('kind') not in ('city', 'info', 'blog')]
MURL = {p['name']: p['slug'] for p in SEO if p.get('kind') == 'model'}
PRICE_ROWS = [n for n in ['iPhone 18 Pro', 'iPhone 18 Pro Max', 'iPhone 17 Pro Max', 'iPhone 17 Pro', 'iPhone 17', 'iPhone Air', 'iPhone 16',
                          'iPhone 15', 'Samsung Galaxy S26 Ultra', 'Samsung Galaxy S26', 'Samsung Galaxy A57', 'AirPods Pro 3', 'AirPods 4',
                          'Apple Watch Series 11', 'MacBook Air 13 M5', 'iPad 11', 'Стайлер Dyson Airwrap HS09'] if n in MIN]
CAT_ROWS = [('Android-смартфоны: Xiaomi, Honor, Huawei, Pixel', 'Android', '/smartfony-android'), ('Игровые приставки и геймпады', 'Консоли', '/igrovye-pristavki'),
            ('Камеры DJI, GoPro, Insta360, Instax', 'Фото и видео', '/foto-i-video')]
IPH_MIN = min(v for k, v in MIN.items() if k.startswith('iPhone'))

base = (REPO / 'pages' / 'dostavka.html').read_text(encoding='utf-8')
i0, i1 = base.index('<main'), base.index('</main>') + len('</main>')
HEAD, TAIL = base[:i0], base[i1:]
def page_shell(main, title):
    h = re.sub(r'<title>.*?</title>', '<title>%s</title>' % esc(title), HEAD, count=1, flags=re.S)
    return h + main + TAIL

def faq_html(q):
    return '<div class="qa">' + ''.join('<details%s><summary>%s<i></i></summary><p>%s</p></details>' % (' open' if i == 0 else '', esc(a), b)
                                        for i, (a, b) in enumerate(q)) + '</div>'

def town_main(t, others):
    nom, gde, otkuda, kuda, rayon = t
    lead = ('Магазин ЮZ в Ханты-Мансийске доставляет оригинальные iPhone, Samsung, AirPods, Apple Watch, MacBook и другую технику %s%s. '
            'Оформите заказ на сайте или по телефону, менеджер перезвонит за 15 минут, а технику отправим транспортной компанией с трек-номером.') % (
        kuda, (' (%s район)' % rayon) if rayon else '')
    side = ('<aside class="pg-side"><div><span>Доставка %s</span><b>транспортной компанией</b></div><div><span>Бесплатно</span><b>от 50 000 ₽</b></div>'
            '<div><span>Гарантия</span><b>12 месяцев</b></div><div><span>Рассрочка</span><b>до 36 месяцев</b></div></aside>') % esc(kuda)
    hero = ('<section class="pg-hero"><div class="wrap pg-hero-in has-side"><div class="pg-hero-copy">'
            '<div class="crumbs"><a href="/">Главная</a><span>/</span><a href="/dostavka-hmao">Доставка по ХМАО</a><span>/</span>%s</div>'
            '<span class="eyebrow">Доставка %s</span><h1>Купить iPhone и технику %s</h1><p class="pg-lead">%s</p>'
            '<div class="cta-row"><a class="btn btn-lime" href="#" data-lead="call" data-eyebrow="Доставка %s" data-title="Заказ с доставкой %s" data-source="Город: %s">'
            'Заказать с доставкой <span class="arr">→</span></a><a class="btn btn-ghost" href="/catalog">Выбрать в каталоге</a></div></div>%s</div></section>') % (
        esc(nom), esc(kuda), esc(gde), esc(lead), esc(kuda), esc(kuda), esc(nom), side)
    if nom == 'Сургут':  # в Сургут возим курьером: посылка приезжает в город, курьер привозит до двери
        lead = ('Магазин ЮZ в Ханты-Мансийске доставляет оригинальные iPhone, Samsung, AirPods, Apple Watch, MacBook и другую технику в Сургут курьером до двери. '
                'Оформите заказ на сайте или по телефону, менеджер перезвонит за 15 минут и согласует время доставки.')
        side = ('<aside class="pg-side"><div><span>Доставка в Сургут</span><b>курьером до двери</b></div><div><span>Бесплатно</span><b>от 50 000 ₽</b></div>'
                '<div><span>Гарантия</span><b>12 месяцев</b></div><div><span>Рассрочка</span><b>до 36 месяцев</b></div></aside>')
        hero = ('<section class="pg-hero"><div class="wrap pg-hero-in has-side"><div class="pg-hero-copy">'
                '<div class="crumbs"><a href="/">Главная</a><span>/</span><a href="/dostavka-hmao">Доставка по ХМАО</a><span>/</span>%s</div>'
                '<span class="eyebrow">Доставка %s курьером</span><h1>Купить iPhone и технику %s</h1><p class="pg-lead">%s</p>'
                '<div class="cta-row"><a class="btn btn-lime" href="#" data-lead="call" data-eyebrow="Доставка %s" data-title="Заказ с доставкой %s" data-source="Город: %s">'
                'Заказать с доставкой <span class="arr">→</span></a><a class="btn btn-ghost" href="/catalog">Выбрать в каталоге</a></div></div>%s</div></section>') % (
            esc(nom), esc(kuda), esc(gde), esc(lead), esc(kuda), esc(kuda), esc(nom), side)
    d = dist_km(nom); pp = people(nom)
    if d is None:
        about = ''
    elif d <= 60:
        about = ('%s — совсем рядом с Ханты-Мансийском: около %d км по прямой%s. Технику удобно забрать самому в магазине на Комсомольской, 49 '
                 'в день заказа — проверим её при вас и настроим, — или заказать доставку.') % (nom, d, (', ' + pp) if pp else '')
    elif d <= 200:
        about = ('От Ханты-Мансийска до %s около %d км по прямой%s. Если планируете поездку в окружную столицу, оставьте заявку заранее: '
                 'отложим нужную модель к вашему приезду. Или отправим заказ СДЭК с трек-номером.') % (otkuda[3:], d, ('; %s — %s' % (nom, pp)) if pp else '')
    elif nom == 'Сургут':
        about = ('Сургут примерно в %d км от Ханты-Мансийска по прямой%s, но ехать в магазин не нужно: заказ отправляем в Сургут, '
                 'а курьер привозит его вам домой или в офис. Рассрочку тоже можно оформить по телефону.') % (d, (' (' + pp + ')') if pp else '')
    else:
        about = ('%s находится примерно в %d км от Ханты-Мансийска по прямой%s, поэтому заказ удобнее оформить дистанционно: '
                 'выберите технику на сайте, менеджер всё уточнит по телефону, а заказ отправим СДЭК с трек-номером. '
                 'Рассрочку тоже можно обсудить по телефону.') % (nom, d, (' (' + pp + ')') if pp else '')
    if rayon and CENTER.get(rayon) and CENTER[rayon] != nom:
        about += ' %s входит в %s район, районный центр — %s.' % (nom, rayon[:-2] + 'ий', CENTER[rayon])
    elif rayon and CENTER.get(rayon) == nom:
        about += ' %s — районный центр %s района.' % (nom, rayon[:-2] + 'ого')
    elif not rayon:
        about += ' %s — город окружного значения Югры.' % nom
    about_html = ('<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">Доставка %s: что важно знать</h2><p class="pg-sub">%s</p></div></section>') % (esc(kuda), esc(about)) if about else ''
    trs = ''.join('<tr><td>%s</td><td>от %s</td></tr>' % (('<a href="/%s">%s</a>' % (MURL[n], esc(n))) if n in MURL else esc(n), rub(MIN[n])) for n in PRICE_ROWS)
    trs += ''.join('<tr><td><a href="%s">%s</a></td><td>от %s</td></tr>' % (u, esc(t_), rub(CATMIN[c])) for t_, c, u in CAT_ROWS if c in CATMIN)
    prices = ('<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">Цены на технику с доставкой %s</h2>'
              '<p class="pg-sub">Цены те же, что в магазине на Комсомольской, 49. Точную цену нужного цвета и памяти смотрите в каталоге.</p>'
              '<div class="pg-table-w"><table class="pg-table"><thead><tr><th>Модель</th><th>Цена</th></tr></thead><tbody>%s</tbody></table></div></div></section>') % (esc(kuda), trs)
    steps = ('<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">Как заказать %s</h2><ol class="pg-steps">'
             '<li><b>Выберите технику</b><span>Добавьте товар в корзину на сайте или оставьте заявку.</span></li>'
             '<li><b>Подтвердим заказ</b><span>Менеджер перезвонит в течение 15 минут, уточнит модель, цвет, адрес, срок и стоимость доставки %s.</span></li>'
             '<li><b>Отправим</b><span>%s</span></li></ol></div></section>') % (esc(otkuda), esc(kuda),
             'Упакуем и отправим в Сургут, курьер привезёт заказ к вам домой или в офис.' if nom == 'Сургут' else 'Упакуем и отправим транспортной компанией с трек-номером.')
    if nom == 'Сургут':  # страницы «Купить … в Сургуте»
        sl = [(e['slug'], e['title'].split(' — ')[0].replace(' в Сургуте', '')) for e in SEO if e['slug'].endswith('-surgut')]
        if sl:
            steps += ('<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">Популярное с доставкой в Сургут</h2><p class="pg-sub">%s</p></div></section>') % ', '.join(
                '<a href="/%s">%s</a>' % (u, esc(t)) for u, t in sl)
    why = ('<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">Почему заказывают в ЮZ</h2><div class="pg-cards">'
           '<div class="pg-card"><b>Только оригинал</b><p>Новая техника, серийный номер можно проверить на сайте Apple.</p></div>'
           '<div class="pg-card"><b>Гарантия 12 месяцев</b><p>Та же гарантия магазина, что и при покупке в Ханты-Мансийске. <a href="/garantiya">Подробнее</a></p></div>'
           '<div class="pg-card"><b>Рассрочка 0%</b><p>Без первого взноса, до 36 месяцев. <a href="/rassrochka">Посчитать платёж</a></p></div></div></div></section>')
    near = ''
    if others:
        near = ('<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">%s</h2><p class="pg-sub">%s</p></div></section>') % (
            esc('Доставка по %s району' % (rayon[:-2] + 'ому') if rayon else 'Доставка в другие города ХМАО'),
            ', '.join('<a href="/%s">%s</a>' % (translit(o[0]), esc(o[0])) for o in others) + '. <a href="/dostavka-hmao">Все города и посёлки ХМАО</a>')
    faq = [('Доставляете ли вы технику %s?' % kuda,
            'Да. Отправляем %s транспортной компанией с трек-номером. Срок и стоимость доставки назовёт менеджер при подтверждении заказа.' % esc(kuda)),
           ('Сколько стоит доставка %s?' % kuda, 'Бесплатно при заказе от 50 000 ₽. Стоимость доставки меньших заказов назовёт менеджер.'),
           ('Можно купить iPhone в рассрочку, если я живу %s?' % gde, 'Да, рассрочка без первого взноса до 36 месяцев действует и для заказов с доставкой. <a href="/rassrochka">Подробнее о рассрочке</a>.'),
           ('Как оплатить заказ %s?' % otkuda, 'Способ оплаты при доставке согласуем с менеджером. В магазине можно оплатить наличными или картой.'),
           ('Есть ли гарантия на технику с доставкой?', 'Да, гарантия магазина 12 месяцев, как и при покупке в магазине. <a href="/garantiya">Условия гарантии</a>.'),
           ('Можно забрать заказ самому?', 'Да, в магазине ЮZ в Ханты-Мансийске на Комсомольской, 49. Проверим технику при вас и настроим.')]
    if nom == 'Сургут':
        faq[0] = ('Доставляете ли вы технику в Сургут?', 'Да, курьером до двери: заказ приезжает в Сургут, и курьер привозит его вам домой или в офис. Время доставки менеджер согласует при подтверждении заказа.')
    if d is not None:
        if d <= 60:
            faq.insert(1, ('Можно забрать технику в день заказа, если я %s?' % gde.replace('в ', 'живу в ', 1),
                           'Да. До магазина на Комсомольской, 49 около %d км. Оставьте заявку — отложим модель, и заберёте её в тот же день.' % d))
        else:
            faq.insert(1, ('Как далеко %s до магазина ЮZ?' % otkuda.replace('из ', 'от ', 1),
                           'Около %d км по прямой до Ханты-Мансийска. Приезжать не обязательно: оформим заказ по телефону и отправим СДЭК с трек-номером.' % d))
    qa = '<section class="pg-sec"><div class="wrap faq"><div style="display:grid;gap:16px;align-content:start"><h2>Вопросы о доставке %s</h2><p style="color:var(--muted)">Не нашли ответ? Позвоните: <a href="tel:+73467362404">+7 (3467) 36-24-04</a></p></div>%s</div></section>' % (esc(kuda), faq_html(faq))
    return '<main id="top" class="pg">' + hero + about_html + prices + steps + why + near + qa + '</main>', faq

def ld_tags(objs):
    return ''.join('<script type="application/ld+json">%s</script>\n' % json.dumps(o, ensure_ascii=False).replace('</', '<\\/') for o in objs)
def txt(x):
    return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', x))).strip()

OUT = ZAG / 'seo'; OUT.mkdir(exist_ok=True)
manifest = []
def emit(slug, page_html, title, descr, crumbs, faq, extra_ld=None):
    (REPO / 'pages' / (slug + '.html')).write_text(page_html, encoding='utf-8')
    lds = [STORE, {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": t_, **({"item": "https://youz.store" + u} if u else {})} for i, (t_, u) in enumerate(crumbs)]}]
    if faq:
        lds.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": txt(b)}} for a, b in faq]})
    lds += extra_ld or []
    blk = TPL.format(name=slug, repo=REPO_NAME, page='pages/%s.html' % slug, model='', sha=SHA, s7=SHA[:7], html=page_html.strip(), h=hs(page_html), ld=ld_tags(lds))
    (OUT / (slug + '.txt')).write_text(blk, encoding='utf-8')
    manifest.append({'slug': slug, 'kind': 'city', 'title': title, 'descr': descr})

slugs = [translit(t[0]) for t in T]
assert len(set(slugs)) == len(slugs), 'повтор адреса'
clash = {p['slug'] for p in SEO} & set(slugs + ['dostavka-hmao'])
assert not clash, clash
for t in T:
    rayon = t[4]
    others = [o for o in T if o[4] == rayon and o is not t] if rayon else [o for o in T if o[4] is None and o is not t]
    main, faq = town_main(t, others)
    title = 'Купить iPhone %s — цены от %s, доставка | ЮZ Store' % (t[1], rub(IPH_MIN))
    dk = dist_km(t[0])
    descr = 'iPhone, Samsung, AirPods и другая техника с доставкой %s%s. Оригинал, гарантия 12 мес, рассрочка 0%% до 36 мес, бесплатная доставка от 50 000 ₽.' % (
        t[3], (' (%d км от Ханты-Мансийска)' % dk) if dk else '')
    emit(translit(t[0]), page_shell(main, title), title, descr, [('Главная', '/'), ('Доставка по ХМАО', '/dostavka-hmao'), (t[0], '')], faq)

# --- общая страница: все города и посёлки ---
groups = [('Города округа', [t for t in T if t[4] is None])] + \
         [('%s район' % r, [t for t in T if t[4] == r]) for r in dict.fromkeys(t[4] for t in T if t[4])]
lists = ''.join('<div class="pg-card"><b>%s</b><p>%s</p></div>' % (esc(g), ', '.join('<a href="/%s">%s</a>' % (translit(t[0]), esc(t[0])) for t in ts)) for g, ts in groups)
hub_faq = [('Доставляете ли вы по всему ХМАО?', 'Да. По Ханты-Мансийску привезём в день заказа, в остальные города и посёлки округа отправим транспортной компанией с трек-номером.'),
           ('Сколько стоит доставка?', 'По Ханты-Мансийску бесплатно от 10 000 ₽, в другие города бесплатно от 50 000 ₽. Стоимость остальных доставок назовёт менеджер.'),
           ('Можно купить с доставкой в рассрочку?', 'Да, рассрочка без первого взноса до 36 месяцев.')]
hub_main = ('<main id="top" class="pg"><section class="pg-hero"><div class="wrap pg-hero-in"><div class="pg-hero-copy">'
            '<div class="crumbs"><a href="/">Главная</a><span>/</span><a href="/dostavka">Доставка</a><span>/</span>Доставка по ХМАО</div>'
            '<span class="eyebrow">Доставка по Югре</span><h1>Доставка iPhone и техники по ХМАО</h1>'
            '<p class="pg-lead">Магазин ЮZ в Ханты-Мансийске отправляет оригинальные iPhone, Samsung, AirPods, Apple Watch, MacBook, Dyson и другую технику во все города и посёлки Ханты-Мансийского автономного округа. Бесплатно при заказе от 50 000 ₽.</p>'
            '<div class="cta-row"><a class="btn btn-lime" href="#" data-lead="call" data-eyebrow="Доставка по ХМАО" data-title="Заказ с доставкой" data-source="Доставка по ХМАО">Заказать с доставкой <span class="arr">→</span></a>'
            '<a class="btn btn-ghost" href="/catalog">Выбрать в каталоге</a></div></div></div></section>'
            '<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">Куда доставляем</h2><div class="pg-cards">%s</div></div></section>'
            '<section class="pg-sec"><div class="wrap faq"><div style="display:grid;gap:16px;align-content:start"><h2>Вопросы о доставке</h2></div>%s</div></section></main>') % (lists, faq_html(hub_faq))
hub_title = 'Доставка iPhone и техники по ХМАО — все города и посёлки | ЮZ Store'
emit('dostavka-hmao', page_shell(hub_main, hub_title), hub_title,
     'Доставка iPhone, Samsung, AirPods и другой техники из Ханты-Мансийска во все города и посёлки ХМАО. Оригинал, гарантия 12 мес, рассрочка 0%, бесплатно от 50 000 ₽.',
     [('Главная', '/'), ('Доставка', '/dostavka'), ('Доставка по ХМАО', '')], hub_faq)

# --- «Сколько стоит iPhone»: все модели и объёмы памяти с ценами из прайса ---
import datetime, collections
MES = ['январь', 'февраль', 'март', 'апрель', 'май', 'июнь', 'июль', 'август', 'сентябрь', 'октябрь', 'ноябрь', 'декабрь']
today = datetime.date.today(); mes = '%s %d' % (MES[today.month - 1], today.year)
IV = collections.OrderedDict()
for r in rows:
    if r['Категория'] != 'iPhone' or not num(r['Цена']):
        continue
    k = (r['Память'].strip() or '—')
    d = IV.setdefault(r['Модель'], collections.OrderedDict())
    p_, c_ = num(r['Цена']), num(r.get('Цена по карте', ''))
    if k not in d or p_ < d[k][0]:
        d[k] = (p_, c_)
def memkey(m):
    mm = re.match(r'(\d+)\s*(ГБ|ТБ|GB|TB)', m, re.I)
    return int(mm.group(1)) * (1024 if mm and mm.group(2).upper() in ('ТБ', 'TB') else 1) if mm else 0
order = sorted(IV, key=lambda n: -min(v[0] for v in IV[n].values()))
rows_html = ''
for n in order:
    mems = sorted(IV[n].items(), key=lambda kv: memkey(kv[0]))
    link = ('<a href="/%s">%s</a>' % (MURL[n], esc(n))) if n in MURL else esc(n)
    for i, (m, (pr, cd)) in enumerate(mems):
        rows_html += '<tr><td>%s</td><td>%s</td><td>от %s</td></tr>' % (link if i == 0 else '', esc(m), rub(pr))
allmin = min(min(v[0] for v in d.values()) for d in IV.values()); allmax = max(max(v[0] for v in d.values()) for d in IV.values())
cheap = min(order, key=lambda n: min(v[0] for v in IV[n].values()))
top5 = [n for n in order if n in MURL][:6]
price_faq = [('Сколько стоит самый дешёвый iPhone в Ханты-Мансийске?', 'Сейчас самый доступный — %s, от %s.' % (cheap, rub(min(v[0] for v in IV[cheap].values()))))] + \
            [('Сколько стоит %s?' % n, 'От %s за %s. Цена зависит от объёма памяти и цвета.' % (rub(min(v[0] for v in IV[n].values())), sorted(IV[n], key=memkey)[0])) for n in top5] + \
            [('Можно купить iPhone в рассрочку?', 'Да, без первого взноса до 36 месяцев. <a href="/rassrochka">Посчитать платёж</a>.'),
             ('Как часто меняются цены?', 'Цены на сайте обновляются каждый день по прайсу поставщика. Точную цену нужного цвета смотрите в карточке модели.')]
info_main = ('<main id="top" class="pg"><section class="pg-hero"><div class="wrap pg-hero-in"><div class="pg-hero-copy">'
             '<div class="crumbs"><a href="/">Главная</a><span>/</span><a href="/iphone">iPhone</a><span>/</span>Сколько стоит iPhone</div>'
             '<span class="eyebrow">Цены на %s</span><h1>Сколько стоит iPhone в Ханты-Мансийске</h1>'
             '<p class="pg-lead">Цены на все iPhone в магазине ЮZ на Комсомольской, 49: от %s до %s. В таблице — каждая модель и объём памяти. '
             'Только новые оригинальные iPhone, гарантия 12 месяцев, рассрочка 0%% до 36 месяцев, trade-in.</p>'
             '<div class="cta-row"><a class="btn btn-lime" href="/iphone">Выбрать iPhone <span class="arr">→</span></a>'
             '<a class="btn btn-ghost" href="#" data-lead="call" data-eyebrow="Цены на iPhone" data-title="Уточнить цену" data-source="Сколько стоит iPhone">Уточнить цену</a></div></div></div></section>'
             '<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">Цены на iPhone, %s</h2>'
             '<p class="pg-sub">Цена — минимальная для этого объёма памяти, у разных цветов она может отличаться.</p>'
             '<div class="pg-table-w"><table class="pg-table"><thead><tr><th>Модель</th><th>Память</th><th>Цена</th></tr></thead><tbody>%s</tbody></table></div></div></section>'
             '<section class="pg-sec"><div class="wrap faq"><div style="display:grid;gap:16px;align-content:start"><h2>Вопросы о ценах на iPhone</h2>'
             '<p style="color:var(--muted)">Позвоните: <a href="tel:+73467362404">+7 (3467) 36-24-04</a></p></div>%s</div></section></main>') % (
    esc(mes), rub(allmin), rub(allmax), esc(mes), rows_html, faq_html(price_faq))
info_title = 'Сколько стоит iPhone в Ханты-Мансийске — цены на все модели, %s | ЮZ Store' % mes
emit('skolko-stoit-iphone', page_shell(info_main, info_title), info_title,
     'Цены на все iPhone в Ханты-Мансийске (%s): от %s до %s. Таблица по моделям и памяти, оригинал, гарантия 12 мес, рассрочка 0%%. Магазин ЮZ, Комсомольская, 49.' % (mes, rub(allmin), rub(allmax)),
     [('Главная', '/'), ('iPhone', '/iphone'), ('Сколько стоит iPhone', '')], price_faq)
manifest[-1]['kind'] = 'info'

# --- «Подарочный сертификат»: страница для покупки сертификата (заявка менеджеру) ---
cert_noms = [('5 000 ₽', 'AirPods, чехлы, зарядки, стёкла'), ('10 000 ₽', 'Наушники, умные колонки, аксессуары'), ('20 000 ₽', 'AirPods Pro, Apple Watch SE'),
             ('30 000 ₽', 'Apple Watch, iPad, часть iPhone'), ('50 000 ₽', 'Большая часть стоимости iPhone'), ('Своя сумма', 'Любой номинал от 3 000 ₽')]
cert_cards = ''.join('<div class="pg-card"><b>%s</b><p>%s</p><a href="#" data-lead="call" data-eyebrow="Подарочный сертификат" data-title="Сертификат %s" data-source="Сертификат: %s">Заказать →</a></div>'
                     % (esc(n), esc(d), esc(n), esc(n)) for n, d in cert_noms)
cert_faq = [('Где купить подарочный сертификат в Ханты-Мансийске?', 'В магазине ЮZ на Комсомольской, 49: пн–пт с 10:00 до 20:00, сб–вс с 10:00 до 18:00. Можно заранее оставить заявку на сайте или позвонить <a href="tel:+73467362404">+7 (3467) 36-24-04</a> — сертификат подготовят к вашему приходу.'),
            ('Сколько стоит подарочный сертификат?', 'Номинал выбираете сами — от 3 000 ₽. Чаще всего берут сертификаты на 5 000, 10 000, 20 000, 30 000 и 50 000 ₽.'),
            ('Можно ли купить сертификат на айфон?', 'Да. Сертификат номиналом 50 000 ₽ покрывает большую часть стоимости iPhone, остаток можно доплатить или оформить в <a href="/rassrochka">рассрочку 0%</a>. Можно выбрать и свою сумму.'),
            ('На что можно потратить сертификат?', 'На любую технику и аксессуары в магазине ЮZ: iPhone, AirPods, Apple Watch, iPad, MacBook, Samsung, Dyson, чехлы uBear и другое.'),
            ('Сколько действует сертификат?', '12 месяцев с даты покупки. Дата указана на сертификате.'),
            ('Что если покупка дороже сертификата?', 'Разницу можно доплатить любым способом, в том числе оформить в <a href="/rassrochka">рассрочку 0%</a>.'),
            ('Можно купить сертификат для сотрудников?', 'Да. Для компаний выставим счёт, оплата по безналу, подготовим нужное количество сертификатов к нужной дате. Подробнее — на странице <a href="/dlya-kompaniy">для компаний</a>.'),
            ('Как получить сертификат?', 'В магазине на Комсомольской, 49 — в подарочном конверте. Или электронный сертификат в мессенджер, если дарите в другой город.'),
            ('Это подарочная карта Apple (Apple Gift Card)?', 'Нет. Это подарочный сертификат магазина ЮZ: им оплачивают технику Apple и другие товары у нас в магазине. Для оплаты App Store, iCloud и подписок Apple он не подходит.'),
            ('Можно ли вернуть сертификат или обменять на деньги?', 'Сертификат не обменивается на деньги, но его можно подарить другому человеку — он действует для любого владельца.')]
cert_main = ('<main id="top" class="pg"><section class="pg-hero"><div class="wrap pg-hero-in has-side"><div class="pg-hero-copy">'
             '<div class="crumbs"><a href="/">Главная</a><span>/</span>Подарочный сертификат</div>'
             '<span class="eyebrow">Подарок на Новый год</span><h1>Подарочный сертификат на iPhone и технику Apple в Ханты-Мансийске</h1>'
             '<p class="pg-lead">Подарочный сертификат магазина ЮZ (Комсомольская, 49) — номиналом от 3 000 ₽, действует 12 месяцев. Не знаете модель, цвет или объём памяти? Подарите сертификат на айфон — человек сам выберет iPhone, AirPods, Apple Watch или любую другую технику.</p>'
             '<div class="cta-row"><a class="btn btn-lime" href="#" data-lead="call" data-eyebrow="Подарочный сертификат" data-title="Заказать сертификат" data-source="Подарочный сертификат">Заказать сертификат <span class="arr">→</span></a>'
             '<a class="btn btn-ghost" href="/dlya-kompaniy">Для компаний</a></div><p style="margin-top:14px"><a href="/podarki-na-novyy-god">Идеи подарков на Новый год по бюджету →</a></p></div>'
             '<aside class="pg-side"><div><span>Номинал</span><b>от 3 000 ₽</b></div><div><span>Срок действия</span><b>12 месяцев</b></div>'
             '<div><span>Можно потратить</span><b>на любую технику</b></div><div><span>Доплата</span><b>в рассрочку 0%%</b></div></aside></div></section>'
             '<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">Выберите номинал</h2><div class="pg-cards">%s</div></div></section>'
             '<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">Как это работает</h2><ol class="pg-steps">'
             '<li><b>Оставьте заявку</b><span>Или позвоните <a href="tel:+73467362404">+7 (3467) 36-24-04</a>. Менеджер уточнит номинал и имя получателя.</span></li>'
             '<li><b>Оплатите</b><span>В магазине наличными или картой. Компаниям — по счёту.</span></li>'
             '<li><b>Заберите</b><span>Сертификат в подарочном конверте на Комсомольской, 49 или электронный — в мессенджер.</span></li>'
             '<li><b>Получатель выбирает</b><span>Приходит в магазин и выбирает технику. Если покупка дороже — доплачивает разницу.</span></li></ol></div></section>'
             '<section class="pg-sec" id="corp"><div class="wrap"><h2 class="pg-h2">Сертификаты для сотрудников и партнёров</h2>'
             '<div class="pg-cards"><div class="pg-card"><b>Оплата по счёту</b><p>Работаем с юрлицами и ИП, закрывающие документы.</p></div>'
             '<div class="pg-card"><b>Любое количество</b><p>Подготовим сертификаты на нужные номиналы к дате корпоратива.</p></div>'
             '<div class="pg-card"><b>Персонально</b><p>Имя сотрудника и поздравление от компании на сертификате.</p></div></div>'
             '<div class="cta-row" style="margin-top:20px"><a class="btn btn-lime" href="#" data-lead="call" data-eyebrow="Сертификаты для компаний" data-title="Корпоративные сертификаты" data-source="Сертификат: для компании">Запросить счёт <span class="arr">→</span></a><a class="btn btn-ghost" href="/dlya-kompaniy">Подарки сотрудникам: подборки по бюджету</a></div></div></section>'
             '<section class="pg-sec"><div class="wrap faq"><div style="display:grid;gap:16px;align-content:start"><h2>Вопросы о сертификатах</h2>'
             '<p style="color:var(--muted)">Позвоните: <a href="tel:+73467362404">+7 (3467) 36-24-04</a></p></div>%s</div></section></main>') % (cert_cards, faq_html(cert_faq))
cert_title = 'Подарочный сертификат на iPhone и технику Apple в Ханты-Мансийске | ЮZ Store'
emit('podarochnyy-sertifikat', page_shell(cert_main, cert_title), cert_title,
     'Подарочный сертификат на айфон и технику Apple в Ханты-Мансийске: номинал от 3 000 ₽, действует 12 месяцев. Магазин ЮZ, Комсомольская, 49. Для компаний — оплата по счёту.',
     [('Главная', '/'), ('Подарочный сертификат', '')], cert_faq,
     [{"@context": "https://schema.org", "@type": "Product", "name": "Подарочный сертификат ЮZ",
       "description": "Подарочный сертификат на iPhone, AirPods, Apple Watch и любую технику в магазине ЮZ, Ханты-Мансийск. Действует 12 месяцев.",
       "brand": {"@type": "Brand", "name": "ЮZ"}, "image": "https://youz.store/t/14a18798-og-youz.jpg",
       "offers": {"@type": "AggregateOffer", "priceCurrency": "RUB", "lowPrice": "3000", "highPrice": "50000", "offerCount": "6",
                  "availability": "https://schema.org/InStock", "url": "https://youz.store/podarochnyy-sertifikat"}}])
manifest[-1]['kind'] = 'info'

# --- «Для компаний»: корпоративные подарки, оплата по счёту ---
corp_gifts = [('Подарочные сертификаты', 'от 3 000 ₽', 'Сотрудник сам выберет технику. Имя и поздравление от компании на сертификате, действует 12 месяцев.', '/podarochnyy-sertifikat'),
              ('AirPods', 'от 14 990 ₽', 'Самый популярный подарок: AirPods 4 или AirPods Pro 3 с шумоподавлением.', '/airpods'),
              ('Apple Watch', 'от 21 990 ₽', 'Apple Watch SE 3 и старшие модели для руководителей и лучших сотрудников.', '/apple-watch'),
              ('iPad', 'от 44 990 ₽', 'Для работы, учёбы и поездок.', '/ipad'),
              ('iPhone', 'от 80 990 ₽', 'iPhone 17, 17 Pro, 18 Pro — для ключевых сотрудников и партнёров.', '/iphone'),
              ('Аксессуары', 'по бюджету', 'Чехлы, зарядки и пауэрбанки uBear и Magssory — подарок к технике или отдельно.', '/aksessuary')]
corp_cards = ''.join('<div class="pg-card"><b>%s</b><p><b>%s</b></p><p>%s</p><a href="%s">Подробнее →</a></div>' % (esc(a), esc(b), esc(c), d) for a, b, c, d in corp_gifts)
# подборки по бюджету на сотрудника — цены из прайса (MIN), позиции без цены пропускаются
corp_budgets = [('До 5 000 ₽', 'Массовый подарок всему коллективу', [('Подарочный сертификат', 3000, '/podarochnyy-sertifikat'), ('AirTag', 'AirTag 1Pac 2Gen', None), ('Зарядка MagSafe', 'MagSafe Charger 1m', None), ('Блок питания Apple 20W', 'Apple USB-C 20W Power Adapter', None)]),
                ('До 10 000 ₽', 'Подарок сотрудникам и партнёрам', [('Яндекс Станция Лайт 2', 'Яндекс Станция Лайт 2', None), ('Наушники Marshall Major V', 'Marshall Major V Black', None), ('Instax Mini 13', 'Instax Mini 13 Blue', None), ('AirTag, набор из 4', 'AirTag 4Pack 2Gen', None)]),
                ('До 20 000 ₽', 'Лучшим сотрудникам', [('AirPods 4', 'AirPods 4', '/airpods'), ('AirPods 4 с шумоподавлением', 'AirPods 4 ANC', '/airpods'), ('Sony WH-1000XM5', 'Sony WH-1000XM5 Black', None), ('Galaxy Watch 8', 'Samsung Galaxy Watch 8', None)]),
                ('До 30 000 ₽', 'Руководителям отделов', [('AirPods Pro 3', 'AirPods Pro 3', '/airpods'), ('Apple Watch SE 3', 'Apple Watch SE 3', '/apple-watch'), ('Dyson Airwrap', 'Стайлер Dyson Airwrap HS05 Long', None), ('Nintendo Switch OLED', 'Nintendo Switch OLED 64GB White', None)]),
                ('От 30 000 ₽', 'Руководству и ключевым партнёрам', [('Apple Watch Series 11', 'Apple Watch Series 11', '/apple-watch'), ('iPad 11', 'iPad 11', '/ipad'), ('AirPods Max', 'AirPods Max', '/airpods'), ('iPhone 17', 'iPhone 17', '/iphone')])]
def _bprice(m):
    return m if isinstance(m, int) else MIN.get(m)
corp_budget_html = ''
CORP_BUDGETS = []
for _t, _who, _items in corp_budgets:
    _li = [(n, _bprice(m), u) for n, m, u in _items if _bprice(m)]
    CORP_BUDGETS.append((_t, _who, _li))
    corp_budget_html += ('<div class="pg-card"><b>%s</b><p>%s</p><ul style="margin:8px 0 0;padding-left:18px;line-height:1.7">%s</ul></div>'
                         % (esc(_t), esc(_who), ''.join('<li>%s — %s</li>' % (('<a href="%s">%s</a>' % (u, esc(n))) if u else esc(n), 'от ' + rub(p)) for n, p, u in _li)))
corp_faq = [('Можно ли оплатить подарки по счёту?', 'Да. Работаем с юрлицами и ИП: выставим счёт по вашим реквизитам, оплата по безналу, передадим закрывающие документы.'),
            ('Сколько подарков можно заказать?', 'Любое количество — от одного до нескольких сотен. Подготовим к дате корпоратива и привезём в офис по Ханты-Мансийску или выдадим в магазине.'),
            ('Что лучше подарить — технику или сертификаты?', 'Если не знаете вкусов сотрудников, лучше <a href="/podarochnyy-sertifikat">подарочные сертификаты</a>: каждый выберет сам. Можно сочетать — руководителям технику, остальным сертификаты.'),
            ('Техника оригинальная?', 'Да, только новая оригинальная техника с гарантией магазина 12 месяцев.'),
            ('Работаете с профсоюзами и бюджетными организациями?', 'Да. Профкомам удобно брать сертификаты на 3 000–10 000 ₽: на один счёт выходит много подарков, и каждый выбирает сам.'),
            ('Как быстро подготовите заказ?', 'Сертификаты — в день оплаты. Технику из наличия — в течение 1–2 дней, по крупным заказам назовём срок в подборке.')]
corp_main = ('<main id="top" class="pg"><section class="pg-hero"><div class="wrap pg-hero-in has-side"><div class="pg-hero-copy">'
             '<div class="crumbs"><a href="/">Главная</a><span>/</span>Для компаний</div>'
             '<span class="eyebrow">Корпоративным клиентам</span><h1>Корпоративные подарки сотрудникам и партнёрам в Ханты-Мансийске</h1>'
             '<p class="pg-lead">Техника Apple и подарочные сертификаты магазина ЮZ (Комсомольская, 49) для компаний, ИП и профсоюзов. Подберём подарки под бюджет на одного сотрудника, выставим счёт и подготовим к нужной дате.</p>'
             '<div class="cta-row"><a class="btn btn-lime" href="#" data-lead="call" data-eyebrow="Для компаний" data-title="Корпоративные подарки" data-source="Для компаний: заявка">Получить подборку <span class="arr">→</span></a>'
             '<a class="btn btn-ghost" href="PDFURL" target="_blank" rel="noopener">Скачать предложение (PDF)</a></div></div>'
             '<aside class="pg-side"><div><span>Оплата</span><b>по счёту</b></div><div><span>Документы</span><b>закрывающие</b></div>'
             '<div><span>Доставка</span><b>в офис по городу</b></div><div><span>Гарантия</span><b>12 месяцев</b></div></aside></div></section>'
             '<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">Что можно подарить</h2><div class="pg-cards">%s</div></div></section>'
             '<section class="pg-sec" id="podborki"><div class="wrap"><h2 class="pg-h2">Готовые подборки по бюджету на сотрудника</h2><p style="color:var(--muted);margin:-8px 0 18px">Цены на сегодня, в наличии в магазине. Можно сочетать: руководителям технику, остальным сертификаты.</p><div class="pg-cards">BUDGETS</div><p style="color:var(--muted);margin:18px 0 0">Цены указаны для розничных покупателей. Стоимость при оплате по счёту для юрлиц и ИП рассчитаем под ваш заказ.</p></div></section>'
             '<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">Как заказать</h2><ol class="pg-steps">'
             '<li><b>Напишите или позвоните</b><span><a href="tel:+73467362404">+7 (3467) 36-24-04</a> — сколько нужно подарков и бюджет на человека.</span></li>'
             '<li><b>Получите подборку</b><span>Пришлём варианты под бюджет: техника, сертификаты или их сочетание.</span></li>'
             '<li><b>Оплатите по счёту</b><span>Выставим счёт по вашим реквизитам, передадим закрывающие документы.</span></li>'
             '<li><b>Получите подарки</b><span>Привезём в офис по Ханты-Мансийску или выдадим в магазине.</span></li></ol></div></section>'
             '<section class="pg-sec"><div class="wrap faq"><div style="display:grid;gap:16px;align-content:start"><h2>Вопросы компаний</h2>'
             '<p style="color:var(--muted)">Позвоните: <a href="tel:+73467362404">+7 (3467) 36-24-04</a></p></div>%s</div></section></main>').replace('BUDGETS', corp_budget_html).replace('PDFURL', 'https://cdn.jsdelivr.net/gh/sokolss1010200-glitch/youz-site@main/docs/kp-youz-korporativnye-podarki.pdf') % (corp_cards, faq_html(corp_faq))
corp_title = 'Корпоративные подарки сотрудникам в Ханты-Мансийске — техника Apple и сертификаты | ЮZ Store'
emit('dlya-kompaniy', page_shell(corp_main, corp_title), corp_title,
     'Корпоративные подарки в Ханты-Мансийске: подарочные сертификаты от 3 000 ₽, AirPods, Apple Watch, iPhone. Оплата по счёту, закрывающие документы, доставка в офис. Магазин ЮZ, Комсомольская, 49.',
     [('Главная', '/'), ('Для компаний', '')], corp_faq)
manifest[-1]['kind'] = 'info'

# --- «Подарки на Новый год»: идеи по бюджету + как успеть (только факты со страницы /dostavka) ---
ny_who = {'До 5 000 ₽': 'Коллеге, другу, однокласснику', 'До 10 000 ₽': 'Другу, подруге, брату или сестре',
          'До 20 000 ₽': 'Маме, папе, второй половинке', 'До 30 000 ₽': 'Самым близким', 'От 30 000 ₽': 'Главный подарок года'}
ny_budget_html = ''.join('<div class="pg-card"><b>%s</b><p>%s</p><ul style="margin:8px 0 0;padding-left:18px;line-height:1.7">%s</ul></div>'
                         % (esc(_t), esc(ny_who.get(_t, _who)), ''.join('<li>%s — %s</li>' % (('<a href="%s">%s</a>' % (u, esc(n))) if u else esc(n), 'от ' + rub(p_)) for n, p_, u in _li))
                         for _t, _who, _li in CORP_BUDGETS)
ny_faq = [('Успею купить подарок до Нового года?', 'Да. В магазине на Комсомольской, 49 технику из наличия забираете сразу. Курьер по Ханты-Мансийску привезёт в день заказа. В Сургут и другие города срок назовёт менеджер — лучше заказать заранее.'),
          ('Сколько стоит доставка по Ханты-Мансийску?', 'Бесплатно при заказе от 10 000 ₽. Привезём в день заказа, технику проверите при курьере.'),
          ('Что подарить, если не знаю модель или цвет?', '<a href="/podarochnyy-sertifikat">Подарочный сертификат</a> от 3 000 ₽: человек сам выберет iPhone, AirPods, Apple Watch или другую технику. Действует 12 месяцев.'),
          ('Не успеваю приехать в магазин — что делать?', 'Закажите электронный сертификат — пришлём его в мессенджер, можно подарить в другой город.'),
          ('Можно купить подарок в рассрочку?', 'Да, <a href="/rassrochka">рассрочка 0%</a> без первого взноса до 36 месяцев.'),
          ('Как сдать старый телефон и купить новый в подарок?', 'По <a href="/trade-in">trade-in</a>: оценим старое устройство в магазине и зачтём его стоимость в покупку.'),
          ('Как вы работаете в праздники?', 'Обычно пн–пт с 10:00 до 20:00, сб–вс с 10:00 до 18:00. График 31 декабря и в январские праздники уточняйте по телефону <a href="tel:+73467362404">+7 (3467) 36-24-04</a>.'),
          ('Нужны подарки сотрудникам?', 'Для компаний — оплата по счёту и подборки по бюджету на сотрудника: <a href="/dlya-kompaniy">подарки для компаний</a>.')]
ny_main = ('<main id="top" class="pg"><section class="pg-hero"><div class="wrap pg-hero-in has-side"><div class="pg-hero-copy">'
           '<div class="crumbs"><a href="/">Главная</a><span>/</span>Подарки на Новый год</div>'
           '<span class="eyebrow">Новый год 2027</span><h1>Подарки на Новый год в Ханты-Мансийске: техника Apple и сертификаты</h1>'
           '<p class="pg-lead">Готовые идеи подарков по бюджету — от 3 000 ₽ до iPhone. Магазин ЮZ на Комсомольской, 49: технику из наличия забираете сразу, курьер по городу привезёт в день заказа. Не знаете, что выбрать, — подарите сертификат.</p>'
           '<div class="cta-row"><a class="btn btn-lime" href="#" data-lead="call" data-eyebrow="Подарки на Новый год" data-title="Подобрать подарок" data-source="Новый год: подбор подарка">Подобрать подарок <span class="arr">→</span></a>'
           '<a class="btn btn-ghost" href="/podarochnyy-sertifikat">Подарочный сертификат</a></div></div>'
           '<aside class="pg-side"><div><span>Курьер по городу</span><b>в день заказа</b></div><div><span>Доставка</span><b>бесплатно от 10 000 ₽</b></div>'
           '<div><span>Сертификат</span><b>от 3 000 ₽</b></div><div><span>Рассрочка</span><b>0%% до 36 мес</b></div></aside></div></section>'
           '<section class="pg-sec" id="idei"><div class="wrap"><h2 class="pg-h2">Идеи подарков по бюджету</h2><p style="color:var(--muted);margin:-8px 0 18px">Цены на сегодня, техника в наличии в магазине.</p><div class="pg-cards">%s</div></div></section>'
           '<section class="pg-sec" id="uspet"><div class="wrap"><h2 class="pg-h2">Как успеть до Нового года</h2><ol class="pg-steps">'
           '<li><b>Заберите в магазине</b><span>Комсомольская, 49: пн–пт 10:00–20:00, сб–вс 10:00–18:00. Оставьте заявку — отложим нужную модель и цвет.</span></li>'
           '<li><b>Курьер по Ханты-Мансийску</b><span>Привезём в день заказа, бесплатно от 10 000 ₽. Технику проверите при курьере.</span></li>'
           '<li><b>Сургут и другие города</b><span>Сургут — курьером до двери, в другие города — транспортной компанией. Срок назовёт менеджер, бесплатно от 50 000 ₽. Заказывайте заранее.</span></li>'
           '<li><b>Совсем не успеваете</b><span>Электронный <a href="/podarochnyy-sertifikat">подарочный сертификат</a> пришлём в мессенджер.</span></li></ol>'
           '<p style="color:var(--muted);margin-top:14px">График работы 31 декабря и в праздники уточняйте по телефону <a href="tel:+73467362404">+7 (3467) 36-24-04</a>.</p></div></section>'
           '<section class="pg-sec"><div class="wrap"><h2 class="pg-h2">Что ещё</h2><div class="pg-cards">'
           '<div class="pg-card"><b>Рассрочка 0%%</b><p>Без первого взноса до 36 месяцев.</p><a href="/rassrochka">Посчитать платёж →</a></div>'
           '<div class="pg-card"><b>Trade-in</b><p>Сдайте старый телефон и доплатите разницу за новый.</p><a href="/trade-in">Оценить →</a></div>'
           '<div class="pg-card"><b>Подарки сотрудникам</b><p>Оплата по счёту, подборки по бюджету на человека.</p><a href="/dlya-kompaniy">Для компаний →</a></div>'
           '<div class="pg-card"><b>Что подарить</b><p>Статья: как выбрать подарок из техники под человека и бюджет.</p><a href="/blog-chto-podarit-na-novyy-god">Читать →</a></div></div></div></section>'
           '<section class="pg-sec"><div class="wrap faq"><div style="display:grid;gap:16px;align-content:start"><h2>Вопросы о новогодних подарках</h2>'
           '<p style="color:var(--muted)">Позвоните: <a href="tel:+73467362404">+7 (3467) 36-24-04</a></p></div>%s</div></section></main>') % (ny_budget_html, faq_html(ny_faq))
ny_title = 'Подарки на Новый год 2027 в Ханты-Мансийске — техника Apple и сертификаты | ЮZ Store'
emit('podarki-na-novyy-god', page_shell(ny_main, ny_title), ny_title,
     'Что подарить на Новый год: идеи по бюджету от 3 000 ₽ — AirPods, Apple Watch, iPhone, сертификаты. Курьер по Ханты-Мансийску в день заказа, бесплатно от 10 000 ₽. Магазин ЮZ, Комсомольская, 49.',
     [('Главная', '/'), ('Подарки на Новый год', '')], ny_faq)
manifest[-1]['kind'] = 'info'

# статьи блога — заголовки и описания для новых страниц в Тильде
for a_ in json.loads((HERE / 'stati.json').read_text(encoding='utf-8')):
    manifest.append({'slug': a_['slug'], 'kind': 'blog', 'title': a_['title'], 'descr': a_['descr']})

(HERE / 'seo-stranicy.json').write_text(json.dumps(SEO + manifest, ensure_ascii=False, indent=1), encoding='utf-8')
print('городов и посёлков', len(T), '+ /dostavka-hmao | commit', SHA[:7])
