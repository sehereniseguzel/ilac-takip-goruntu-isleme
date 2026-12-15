import csv
import glob
import os
import re
import cv2
import zxingcpp


GS = '\x1d'


def gs1_ayir(metin):
    return dict(re.findall(r'\((\d{2})\)([^(]*)', metin))


def skt_al(alanlar):
    a = alanlar.get('17')
    if a and a.isdigit():
        yy, mm = a[:2], int(a[2:4])
        if 1 <= mm <= 12:
            return f"{mm:02d}/20{yy}"
    return None

def ilac_adi_bul(gtin):
    with open('ilaclar.csv', encoding='utf-8-sig') as f:
        for satir in csv.DictReader(f):
            if satir['gtin'] == gtin:
                return satir['ad']
    return None


def karekod_oku(img):
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    varyantlar = [img, gri]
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
    return None


for yol in sorted(glob.glob('fotolar/*_karekod.jpg')):
    ad = os.path.basename(yol).replace('_karekod.jpg', '')
    metin = karekod_oku(cv2.imread(yol))
    if metin is None:
        print(f"{ad}: karekod okunamadi")
        continue
    alanlar = gs1_ayir(metin)
    ilac = ilac_adi_bul(alanlar.get('01', ''))
    print(f"{ad}: {ilac or 'ilaç tabloda yok'} | SKT = {skt_al(alanlar)} | parti = {alanlar.get('10')}")