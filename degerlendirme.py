"""Değerlendirme betiği: karekod ve SKT yazısı okumanın başarısını ölçer.

Doğru cevap olarak aynı kutunun karekodundaki SKT kullanılır.
Çalıştırma (ana klasörden): python degerlendirme.py
"""
import csv
import glob
import os
import re

import cv2
import zxingcpp

from skt_ocr import skt_yazidan_oku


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


def kutu_no(yol):
    return int(re.search(r'kutu(\d+)_', os.path.basename(yol)).group(1))


satirlar = []
karekod_toplam = karekod_ok = 0
skt_toplam = skt_dogru = skt_reddedilen = skt_yanlis = 0

for yol in sorted(glob.glob('fotolar/*_karekod.jpg'), key=kutu_no):
    kutu = f"kutu{kutu_no(yol)}"
    karekod_toplam += 1
    metin = karekod_oku(cv2.imread(yol))

    if metin is None:
        satirlar.append([kutu, '-', 'Okunamadı', '-', '-', '-', '-'])
        continue

    karekod_ok += 1
    alanlar = gs1_ayir(metin)
    ad = ilac_adi_bul(alanlar.get('01', '')) or 'tabloda yok'
    gercek = skt_al(alanlar)
    parti = alanlar.get('10', '-')

    skt_yol = f"fotolar/{kutu}_skt.jpg"
    if gercek is None or not os.path.exists(skt_yol):
        ocr, sonuc = '-', 'SKT fotoğrafı yok'
    else:
        skt_toplam += 1
        s = skt_yazidan_oku(cv2.imread(skt_yol))
        if s['durum'] == 'okundu':
            ocr = s['skt']
            if ocr == gercek:
                skt_dogru += 1
                sonuc = 'Doğru'
            else:
                skt_yanlis += 1
                sonuc = 'Yanlış'
        else:
            ocr = 'Okunamadı'
            skt_reddedilen += 1
            sonuc = 'Reddedildi'

    satirlar.append([kutu, ad, 'Okundu', gercek or '-', parti, ocr, sonuc])

baslik = ['Kutu', 'İlaç', 'Karekod', 'Gerçek SKT', 'Parti',
          'SKT yazısı (OCR)', 'Sonuç']
cikti = ['| ' + ' | '.join(baslik) + ' |',
         '|' + '---|' * len(baslik)]
for s in satirlar:
    cikti.append('| ' + ' | '.join(s) + ' |')
cikti.append('')
cikti.append(f"**Karekod okuma:** {karekod_ok}/{karekod_toplam}")
cikti.append(f"**SKT yazısı okuma:** {skt_dogru}/{skt_toplam} doğru, "
             f"{skt_reddedilen} reddedildi (emin olunamadı), "
             f"{skt_yanlis} yanlış")

rapor = '\n'.join(cikti)
print(rapor)
with open('sonuclar.md', 'w', encoding='utf-8') as f:
    f.write(rapor + '\n')
print("\nsonuclar.md dosyasına kaydedildi.")