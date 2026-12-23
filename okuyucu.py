import csv
import os
import re
import cv2
import zxingcpp


def gtin_gecerli(gtin):
    """Ürün numarası 14 haneli mi ve son hane (kontrol hanesi) tutuyor mu?"""
    if not (gtin.isdigit() and len(gtin) == 14):
        return False
    toplam = sum(int(r) * (3 if i % 2 == 0 else 1)
                 for i, r in enumerate(gtin[:13]))
    return (10 - toplam % 10) % 10 == int(gtin[13])


def skt_al(yymmdd):
    """17 alanındaki 6 haneden SKT'yi çıkarır, geçersizse None döner."""
    if not (yymmdd and yymmdd.isdigit() and len(yymmdd) == 6):
        return None
    yil, ay = 2000 + int(yymmdd[:2]), int(yymmdd[2:4])
    if 1 <= ay <= 12 and 2024 <= yil <= 2040:
        return f"{ay:02d}/{yil}"
    return None


def ilac_adi_bul(gtin, dosya='ilaclar.csv'):
    if not os.path.exists(dosya):
        return None
    with open(dosya, encoding='utf-8-sig') as f:
        for satir in csv.DictReader(f):
            if satir['gtin'] == gtin:
                return satir['ad'] or None
    return None


def karekod_metni_oku(img):
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gri.shape[:2]

    varyantlar = [img, gri]
    for kucuk in (0.5, 0.35, 0.25):
        varyantlar.append(cv2.resize(gri, None, fx=kucuk, fy=kucuk,
                                     interpolation=cv2.INTER_AREA))
    if max(h, w) < 2000:
        for olcek in (2, 3, 4):
            buyuk = cv2.resize(gri, None, fx=olcek, fy=olcek,
                               interpolation=cv2.INTER_CUBIC)
            _, otsu = cv2.threshold(buyuk, 0, 255,
                                    cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            varyantlar += [buyuk, otsu]

    for im in varyantlar:
        im = cv2.copyMakeBorder(im, 40, 40, 40, 40,
                                cv2.BORDER_CONSTANT, value=(255, 255, 255))
        for r in zxingcpp.read_barcodes(im):
            if r.format == zxingcpp.BarcodeFormat.DataMatrix:
                return r.text

    for bolme in (2, 3):
        kh, kw = h // bolme, w // bolme
        for i in range(bolme):
            for j in range(bolme):
                y1, x1 = max(0, i * kh - kh // 3), max(0, j * kw - kw // 3)
                y2 = min(h, (i + 1) * kh + kh // 3)
                x2 = min(w, (j + 1) * kw + kw // 3)
                parca = cv2.resize(gri[y1:y2, x1:x2], None, fx=2, fy=2,
                                   interpolation=cv2.INTER_CUBIC)
                parca = cv2.copyMakeBorder(parca, 40, 40, 40, 40,
                                           cv2.BORDER_CONSTANT, value=255)
                for r in zxingcpp.read_barcodes(parca):
                    if r.format == zxingcpp.BarcodeFormat.DataMatrix:
                        return r.text
    return None

def karekoddan_oku(img):
    """Karekodu okur, kontrollerden geçirir, sonucu sözlük olarak döndürür."""
    metin = karekod_metni_oku(img)
    if metin is None:
        return {'durum': 'okunamadi', 'neden': 'karekod bulunamadi'}

    alanlar = dict(re.findall(r'\((\d{2})\)([^(]*)', metin))
    gtin = alanlar.get('01', '')
    skt = skt_al(alanlar.get('17'))
    parti = alanlar.get('10', '')

    if not gtin_gecerli(gtin):
        return {'durum': 'okunamadi', 'neden': 'urun numarasi gecersiz'}
    if skt is None:
        return {'durum': 'okunamadi', 'neden': 'SKT gecersiz'}
    if not parti:
        return {'durum': 'okunamadi', 'neden': 'parti no yok'}

    return {'durum': 'okundu', 'gtin': gtin, 'ad': ilac_adi_bul(gtin),
            'skt': skt, 'parti': parti}


if __name__ == '__main__':
    import glob
    for yol in sorted(glob.glob('fotolar/*_karekod.jpg') +
                      glob.glob('fotolar/*_on.jpg')):
        print(os.path.basename(yol), '->', karekoddan_oku(cv2.imread(yol)))