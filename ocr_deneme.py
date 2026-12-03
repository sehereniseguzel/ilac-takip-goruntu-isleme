import easyocr
import cv2

reader = easyocr.Reader(['tr', 'en'])
img = cv2.imread('fotolar/kutu1_skt.jpg')
sonuc = reader.readtext(img)

for kutu, yazi, guven in sonuc:
    print(f"{yazi}  (güven: {guven:.2f})")