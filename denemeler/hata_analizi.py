import cv2
import easyocr

reader = easyocr.Reader(['tr', 'en'])

for ad in ['kutu2', 'kutu6']:
    img = cv2.imread(f'fotolar/{ad}_skt.jpg')
    h, w = img.shape[:2]
    if w > 1500:
        img = cv2.resize(img, (1500, int(h * 1500 / w)))
    print(f"\n{ad}")
    for _, yazi, guven in reader.readtext(img):
        print(f"  {yazi}  ({guven:.2f})")