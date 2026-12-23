import csv

import cv2
import numpy as np
from fastapi import FastAPI, File, UploadFile
from pydantic import BaseModel

from okuyucu import karekoddan_oku, gtin_gecerli, ilac_adi_bul
from skt_ocr import skt_yazidan_oku
app = FastAPI()


@app.get("/")
def ana():
    return {"mesaj": "Sunucu calisiyor"}


async def goruntuyu_coz(dosya: UploadFile):
    veri = await dosya.read()
    return cv2.imdecode(np.frombuffer(veri, np.uint8), cv2.IMREAD_COLOR)


@app.post("/karekod")
async def karekod(dosya: UploadFile = File(...)):
    img = await goruntuyu_coz(dosya)
    if img is None:
        return {"durum": "okunamadi", "neden": "gecersiz goruntu"}
    return karekoddan_oku(img)

@app.post("/skt")
async def skt(dosya: UploadFile = File(...)):
    img = await goruntuyu_coz(dosya)
    if img is None:
        return {"durum": "okunamadi", "neden": "gecersiz goruntu"}
    return skt_yazidan_oku(img)

class IlacAdi(BaseModel):
    gtin: str
    ad: str


@app.post("/ilac-adi")
def ilac_adi_kaydet(veri: IlacAdi):
    gtin, ad = veri.gtin.strip(), veri.ad.strip()
    if not gtin_gecerli(gtin):
        return {"durum": "hata", "neden": "urun numarasi gecersiz"}
    if not ad:
        return {"durum": "hata", "neden": "ad bos"}

    mevcut = ilac_adi_bul(gtin)
    if mevcut:
        return {"durum": "zaten_kayitli", "ad": mevcut}

    # dosya satır sonuyla bitmiyorsa yeni satır başlat
    with open('ilaclar.csv', 'rb+') as f:
        f.seek(0, 2)
        if f.tell() > 0:
            f.seek(-1, 2)
            if f.read(1) not in (b'\n', b'\r'):
                f.write(b'\r\n')
    with open('ilaclar.csv', 'a', encoding='utf-8', newline='') as f:
        csv.writer(f).writerow([gtin, ad])
    return {"durum": "kaydedildi", "gtin": gtin, "ad": ad}


@app.get("/ilac-adi/{gtin}")
def ilac_adi_getir(gtin: str):
    gtin = gtin.strip()
    if not gtin_gecerli(gtin):
        return {"durum": "hata", "neden": "urun numarasi gecersiz"}
    ad = ilac_adi_bul(gtin)
    if ad:
        return {"durum": "bulundu", "ad": ad}
    return {"durum": "yok"}

@app.get("/demo")
def demo_sayfasi():
    import os
    from fastapi.responses import FileResponse
    yol = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo.html")
    return FileResponse(yol)

import base64

from skt_ocr import reader as ocr_reader, tarih_adaylari, varyantlar_olustur


def kucuk_jpeg(im, genislik=640):
    h, w = im.shape[:2]
    if w > genislik:
        im = cv2.resize(im, (genislik, int(h * genislik / w)))
    ok, buf = cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, 80])
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.tobytes()).decode()


@app.post("/skt-detay")
async def skt_detay(dosya: UploadFile = File(...)):
    img = await goruntuyu_coz(dosya)
    if img is None:
        return {"durum": "okunamadi", "neden": "gecersiz goruntu", "adimlar": []}
    h, w = img.shape[:2]
    if w > 1500:
        img = cv2.resize(img, (1500, int(h * 1500 / w)))

    oylar = {}
    adimlar = []
    for ad, im in varyantlar_olustur(img).items():
        sonuc = ocr_reader.readtext(im)
        metin = ''.join(y for _, y, _ in sonuc).replace(' ', '')
        bulunan = sorted(set(tarih_adaylari(metin)))
        for t in bulunan:
            oylar.setdefault(t, []).append(ad)
        adimlar.append({"ad": ad, "resim": kucuk_jpeg(im),
                        "metin": metin[:120], "tarihler": bulunan})

    karar = None
    if oylar:
        en_cok = max(len(v) for v in oylar.values())
        kazananlar = [t for t, v in oylar.items() if len(v) == en_cok]
        if en_cok >= 2 and len(kazananlar) == 1:
            karar = {"durum": "okundu", "skt": kazananlar[0],
                     "yontemler": oylar[kazananlar[0]]}
    if karar is None:
        neden = ("hicbir yontem gecerli tarih bulamadi" if not oylar
                 else "yontemler ayni gecerli tarihte bulusmadi")
        karar = {"durum": "okunamadi", "neden": neden, "adaylar": oylar}
    karar["adimlar"] = adimlar
    return karar

import re
import time

import zxingcpp

from okuyucu import gtin_gecerli, skt_al, ilac_adi_bul


def dm_oku(im):
    """okuyucu.py ile ayni: beyaz kenarlik ekle, DataMatrix ara, metni dondur."""
    im = cv2.copyMakeBorder(im, 40, 40, 40, 40,
                            cv2.BORDER_CONSTANT, value=(255, 255, 255))
    for r in zxingcpp.read_barcodes(im):
        if r.format == zxingcpp.BarcodeFormat.DataMatrix:
            return r.text
    return None


@app.post("/karekod-detay")
async def karekod_detay(dosya: UploadFile = File(...)):
    img = await goruntuyu_coz(dosya)
    if img is None:
        return {"durum": "okunamadi", "neden": "gecersiz goruntu", "adimlar": []}
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gri.shape[:2]

    # okuyucu.py'deki karekod_metni_oku ile ayni yontemler, ayni sirada
    denemeler = [("orijinal", img), ("gri", gri)]
    for kucuk in (0.5, 0.35, 0.25):
        denemeler.append((f"kucuk_{kucuk}",
                          cv2.resize(gri, None, fx=kucuk, fy=kucuk,
                                     interpolation=cv2.INTER_AREA)))
    if max(h, w) < 2000:
        for olcek in (2, 3, 4):
            buyuk = cv2.resize(gri, None, fx=olcek, fy=olcek,
                               interpolation=cv2.INTER_CUBIC)
            _, otsu = cv2.threshold(buyuk, 0, 255,
                                    cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            denemeler.append((f"buyuk_{olcek}", buyuk))
            denemeler.append((f"otsu_{olcek}", otsu))

    adimlar = []
    bulunanlar = []
    for ad, im in denemeler:
        t0 = time.perf_counter()
        metin = dm_oku(im)
        ms = int((time.perf_counter() - t0) * 1000)
        adimlar.append({"ad": ad, "resim": kucuk_jpeg(im),
                        "bulundu": metin is not None,
                        "metin": (metin or "")[:120], "ms": ms})
        if metin is not None:
            bulunanlar.append((ad, metin))

    for bolme in (2, 3):
        kh, kw = h // bolme, w // bolme
        cizim = cv2.cvtColor(gri, cv2.COLOR_GRAY2BGR)
        kalin = max(3, w // 250)
        ilk_metin = None
        t0 = time.perf_counter()
        for i in range(bolme):
            for j in range(bolme):
                y1, x1 = max(0, i * kh - kh // 3), max(0, j * kw - kw // 3)
                y2 = min(h, (i + 1) * kh + kh // 3)
                x2 = min(w, (j + 1) * kw + kw // 3)
                parca = cv2.resize(gri[y1:y2, x1:x2], None, fx=2, fy=2,
                                   interpolation=cv2.INTER_CUBIC)
                metin = dm_oku(parca)
                if metin is not None:
                    cv2.rectangle(cizim, (x1, y1), (x2, y2), (0, 160, 0), kalin * 2)
                    if ilk_metin is None:
                        ilk_metin = metin
                else:
                    cv2.rectangle(cizim, (x1, y1), (x2, y2), (170, 170, 170), max(1, kalin // 2))
        ms = int((time.perf_counter() - t0) * 1000)
        adimlar.append({"ad": f"parca_{bolme}", "resim": kucuk_jpeg(cizim),
                        "bulundu": ilk_metin is not None,
                        "metin": (ilk_metin or "")[:120], "ms": ms,
                        "parca": bolme * bolme})
        if ilk_metin is not None:
            bulunanlar.append((f"parca_{bolme}", ilk_metin))

    # gercek akis ilk bulunan metinle devam eder
    ilk_ad = bulunanlar[0][0] if bulunanlar else None
    for a in adimlar:
        a["ilk"] = (a["ad"] == ilk_ad)

    if not bulunanlar:
        karar = {"durum": "okunamadi", "neden": "karekod bulunamadi"}
    else:
        metin = bulunanlar[0][1]
        alanlar = dict(re.findall(r'\((\d{2})\)([^(]*)', metin))
        gtin = alanlar.get('01', '')
        skt = skt_al(alanlar.get('17'))
        parti = alanlar.get('10', '')
        if not gtin_gecerli(gtin):
            karar = {"durum": "okunamadi", "neden": "urun numarasi gecersiz"}
        elif skt is None:
            karar = {"durum": "okunamadi", "neden": "SKT gecersiz"}
        elif not parti:
            karar = {"durum": "okunamadi", "neden": "parti no yok"}
        else:
            karar = {"durum": "okundu", "gtin": gtin, "ad": ilac_adi_bul(gtin),
                     "skt": skt, "parti": parti}
        karar["ilk_yontem"] = ilk_ad
    karar["adimlar"] = adimlar
    return karar