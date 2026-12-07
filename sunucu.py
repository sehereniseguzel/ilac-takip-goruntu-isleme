import cv2
import numpy as np
from fastapi import FastAPI, File, UploadFile

from okuyucu import karekoddan_oku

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