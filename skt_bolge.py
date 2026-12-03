import glob
import os
import re
import cv2
import easyocr

reader = easyocr.Reader(['tr', 'en'])
os.makedirs('cikti', exist_ok=True)


def gecerli(ay, yil):
    return 1 <= int(ay) <= 12 and 2024 <= int(yil) <= 2040


def tarih_bul(metin, duzelt=False):
    for m in re.finditer(r'(\d{2})[/.\-](\d{4})', metin):
        ay, yil = m.groups()
        if gecerli(ay, yil):
            return f"{ay}/{yil}"
        if duzelt:
            ay2 = ay.replace('4', '1')
            if gecerli(ay2, yil):
                return f"{ay2}/{yil}"
    return None


def etiket_bul(sonuclar):
    for kutu, yazi, _ in sonuclar:
        if 'kul' in yazi.lower():
            return kutu
    return None


def tam_goruntu_oku(img):
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    for im in (img, gri):
        sonuc = reader.readtext(im)
        metin = ''.join(y for _, y, _ in sonuc).replace(' ', '')
        t = tarih_bul(metin)
        if t:
            return t
    return None


def kirpma_oku(img, ad):
    etiket = etiket_bul(reader.readtext(img))
    if etiket is None:
        return None, 'etiket bulunamadi'
    xs = [p[0] for p in etiket]
    ys = [p[1] for p in etiket]
    x2, y1, y2 = int(max(xs)), int(min(ys)), int(max(ys))
    h = y2 - y1
    ust = max(0, y1 - int(1.5 * h))
    alt = min(img.shape[0], y2 + h // 2)
    kirp = img[ust:alt, x2:]

    gri = cv2.cvtColor(kirp, cv2.COLOR_BGR2GRAY)
    gri = cv2.resize(gri, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    yumusak = cv2.GaussianBlur(gri, (5, 5), 0)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4)).apply(yumusak)
    cv2.imwrite(f'cikti/{ad}_kirpilmis.jpg', clahe)

    adaylar = []
    for im in (gri, clahe):
        sonuc = reader.readtext(im, allowlist='0123456789/.-')
        parcalar = [y.replace(' ', '') for _, y, _ in sonuc]
        adaylar += parcalar + [''.join(parcalar)]

    for a in adaylar:
        t = tarih_bul(a)
        if t:
            return t, 'kırpma'
    return None, ' | '.join(adaylar)


for yol in sorted(glob.glob('fotolar/*_skt.jpg')):
    ad = os.path.basename(yol).replace('_skt.jpg', '')
    img = cv2.imread(yol)
    h, w = img.shape[:2]
    if w > 1500:
        img = cv2.resize(img, (1500, int(h * 1500 / w)))
    tarih = tam_goruntu_oku(img)
    if tarih:
        print(f"{ad}: {tarih}   (tam görüntü)")
        continue
    tarih, bilgi = kirpma_oku(img, ad)
    if tarih:
        print(f"{ad}: {tarih}   ({bilgi})")
    else:
        print(f"{ad}: bulunamadi   (ham: {bilgi})")