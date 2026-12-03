import re
import cv2
import easyocr

reader = easyocr.Reader(['tr', 'en'])

img = cv2.imread('fotolar/kutu1_skt.jpg')
h, w = img.shape[:2]
if w > 1500:
    img = cv2.resize(img, (1500, int(h * 1500 / w)))

gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
buyuk = cv2.resize(gri, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gri)
esik = cv2.adaptiveThreshold(gri, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                             cv2.THRESH_BINARY, 31, 15)

varyantlar = {
    'orijinal': img,
    'gri': gri,
    'gri_buyuk': buyuk,
    'clahe': clahe,
    'esik': esik,
}

def tarih_bul(metin):
    m = re.search(r'(\d{2})[/.\-](\d{4})', metin)
    return f"{m.group(1)}/{m.group(2)}" if m else "bulunamadi"

for ad, im in varyantlar.items():
    sonuc = reader.readtext(im)
    metin = ''.join(yazi for _, yazi, _ in sonuc).replace(' ', '')
    print(f"{ad:10} -> {tarih_bul(metin)}")
