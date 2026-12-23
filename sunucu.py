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