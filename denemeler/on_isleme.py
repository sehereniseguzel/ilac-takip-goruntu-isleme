import glob
import re
import cv2
import easyocr

reader = easyocr.Reader(['tr', 'en'])

def tarih_bul(metin):
    m = re.search(r'(0[1-9]|1[0-2])[/.\-](20\d{2})', metin)
    return f"{m.group(1)}/{m.group(2)}" if m else "bulunamadi"

def varyantlar_olustur(img):
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gri)
    esik = cv2.adaptiveThreshold(gri, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY, 31, 15)
    return {'orijinal': img, 'gri': gri, 'clahe': clahe, 'esik': esik}

for yol in sorted(glob.glob('fotolar/*_skt.jpg')):
    img = cv2.imread(yol)
    h, w = img.shape[:2]
    if w > 1500:
        img = cv2.resize(img, (1500, int(h * 1500 / w)))
    print(f"\n{yol}")
    for ad, im in varyantlar_olustur(img).items():
        sonuc = reader.readtext(im)
        metin = ''.join(yazi for _, yazi, _ in sonuc).replace(' ', '')
        print(f"  {ad:10} -> {tarih_bul(metin)}")