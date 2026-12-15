# Чистое фото Pro (только спина) для карточек ВК: правый край повторяет левый (зеркально), без остатков второго телефона.
# Запуск: python3 sborka/vk/_chistoe-foto.py <клон>   → site/vk/<модель>-<цвет>-chisto.jpg
import sys, pathlib, numpy as np
from PIL import Image, ImageFilter
R = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.')
SRC = {'iphone-17-pro-blue': '055', 'iphone-17-pro-silver': '056', 'iphone-17-pro-max-orange': '057', 'iphone-17-pro-max-silver': '059'}
for name, n in SRC.items():
    im = Image.open(R / 'img' / ('yz-h%s.webp' % n)).convert('RGBA')
    im = im.crop(im.getchannel('A').point(lambda a: 255 if a > 200 else 0).getbbox())
    w, h = im.size
    A = np.array(im.getchannel('A')) > 200
    g = np.array(im.convert('L'), dtype=float)
    d = np.abs(np.diff(g[int(h * .15):int(h * .85)], axis=1)).sum(0)
    lo = int(w * .45); x = lo + int(np.argmax(d[lo:int(w * .75)])) - 1       # правый край спины
    left = np.array([np.argmax(A[y]) if A[y].any() else w for y in range(h)], float)
    base = np.median(left[int(h * .6):int(h * .85)])
    c = int(h * .12); ins = np.zeros(h)
    ins[:c] = np.clip(left[:c] - base, 0, None); ins[-c:] = np.clip(left[-c:] - base, 0, None)
    ker = np.ones(5) / 5
    ins = np.convolve(np.pad(ins, 2, mode='edge'), ker, 'valid') + 1.5
    X = np.arange(x)[None, :]
    al = np.clip(X - (base + ins[:, None]) + 1, 0, 1) * np.clip((x - ins[:, None]) - X, 0, 1)
    al[:2] = 0; al[-2:] = 0
    one = im.crop((0, 0, x, h)).convert('RGB'); one.putalpha(Image.fromarray((al * 255).astype('uint8')))
    one = one.crop(one.getbbox()); k = 940 / one.height
    one = one.resize((round(one.width * k), 940), Image.LANCZOS)
    out = Image.new('RGB', (1080, 1080), '#FFFFFF'); out.paste(one, ((1080 - one.width) // 2, 70), one)
    out.save(R / 'site/vk' / (name + '-chisto.jpg'), 'JPEG', quality=92, optimize=True); print(name, one.size, x, w)
