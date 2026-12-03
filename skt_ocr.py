import re
import cv2
import easyocr

reader = easyocr.Reader(['tr', 'en'])


def tarih_adaylari(metin):
    adaylar = []
    for m in re.finditer(r'(\d{2})[/.\-](\d{4})', metin):
        ay, yil = int(m.group(1)), int(m.group(2))
        if 1 <= ay <= 12 and 2024 <= yil <= 2040:
            adaylar.append(f"{ay:02d}/{yil}")
    return adaylar


def varyantlar_olustur(img):
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gri)
    esik = cv2.adaptiveThreshold(gri, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY, 31, 15)
    return {'orijinal': img, 'gri': gri, 'clahe': clahe, 'esik': esik}


def skt_yazidan_oku(img):
    """Birden fazla yöntemle okur, en az 2 yöntem aynı geçerli tarihi
    bulursa kabul eder."""
    h, w = img.shape[:2]
    if w > 1500:
        img = cv2.resize(img, (1500, int(h * 1500 / w)))

    oylar = {}  # tarih -> bulan yöntemlerin listesi
    for ad, im in varyantlar_olustur(img).items():
        sonuc = reader.readtext(im)
        metin = ''.join(y for _, y, _ in sonuc).replace(' ', '')
        for t in set(tarih_adaylari(metin)):
            oylar.setdefault(t, []).append(ad)

    if oylar:
        en_cok = max(len(v) for v in oylar.values())
        kazananlar = [t for t, v in oylar.items() if len(v) == en_cok]
        if en_cok >= 2 and len(kazananlar) == 1:
            return {'durum': 'okundu', 'skt': kazananlar[0],
                    'yontemler': oylar[kazananlar[0]]}

    neden = ('hicbir yontem gecerli tarih bulamadi' if not oylar
             else 'yontemler ayni gecerli tarihte bulusmadi')
    return {'durum': 'okunamadi', 'neden': neden, 'adaylar': oylar}


if __name__ == '__main__':
    import glob
    import os
    for yol in sorted(glob.glob('fotolar/*_skt.jpg')):
        print(os.path.basename(yol), '->', skt_yazidan_oku(cv2.imread(yol)))