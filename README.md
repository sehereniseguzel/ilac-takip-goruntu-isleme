# İlaç Takip: Görüntü İşleme Servisi

İlaç kutusunun üzerindeki karekoddan (DataMatrix) ya da SKT yazısından son kullanma tarihini okuyan Python servisi. Mobil uygulamadan fotoğraf alıp sonuç döndüren bir sunucu olarak çalışır.

Bu proje tek bir sistemin iki parçasından biridir:

- **Bu depo (ilac-takip-goruntu-isleme):** Görüntü işleme ve sunucu (Python). Görüntü İşleme dersi.
- **ilac-takip-mobil deposu:** Telefonda çalışan Android uygulaması (Kotlin). Mobil Programlama dersi.

## Ne yapar?

Telefon kutunun fotoğrafını sunucuya gönderir. Sunucu şu sırayla dener:

1. **Karekod:** Kutudaki karekodu okur. İçinden ürün numarası, SKT ve parti numarası çıkar. Ürün numarası `ilaclar.csv` tablosunda aranır ve ilaç adı bulunur.
2. **İki seçenek:** Karekod okunamazsa kullanıcıya iki yol sunulur: karekodu yeniden çekmek ya da SKT yazısını okutmak.
3. **SKT yazısı:** Kullanıcı SKT'nin yazılı olduğu yüzü çeker. Fotoğraf birden fazla yöntemle işlenip OCR ile okunur ve yöntemler oy verir.
4. **Elle giriş:** Hiçbiri olmazsa uygulamada kullanıcı tarihi elle girer. Sistem emin olamadığı bilgiyi uydurmaz.

## Demo sayfası

Sunucu çalışırken tarayıcıda `http://127.0.0.1:8000/demo` adresi açılır. Sayfanın üstündeki menüde dört bölüm vardır:

- **Oku:** Bir fotoğraf seçilir ya da bilgisayarın kamerasıyla çekilir, sunucu karekodu ya da SKT yazısını okur ve sonucu gösterir. SKT yazısında hangi yöntemlerin oy verdiği ve okunamadığında sebebi de görünür.
- **İşlem adımları:** Seçilen fotoğrafın okunmadan önce geçtiği işlemler adım adım gösterilir. SKT yazısı için dört hâl (orijinal, gri tonlama, CLAHE, uyarlamalı eşik) ve her birinde OCR'ın okuduğu metin, karekod için tüm denemeler (küçültme, büyütme + Otsu eşik, parçalara bölme dahil) ve hangisinin karekodu bulduğu görünür.
- **Test sonuçları:** 7 gerçek ilaç kutusunun ölçüm sonuçları.
- **Nasıl çalışır:** Akış, kullanılan yöntemler, güvenilirlik kuralları, denenip bırakılanlar ve sınırlamalar.

### Oku

| Karekod okundu | SKT yazısı okundu | SKT yazısı reddedildi |
|---|---|---|
| ![Karekod okundu](gorseller/demo-oku-karekod.png) | ![SKT yazısı okundu](gorseller/demo-oku-skt-okundu.png) | ![SKT yazısı reddedildi](gorseller/demo-oku-skt-reddedildi.png) |

Üçüncü görüntüde sistem tarihi okuyamadığı için tahmin yürütmüyor, "okunamadı" diyor.

### İşlem adımları

| Karekod adımları | SKT yazısı adımları | SKT yazısı adımları (reddedilen kutu) |
|---|---|---|
| ![Karekod adımları](gorseller/demo-islem-karekod.png) | ![SKT yazısı adımları](gorseller/demo-islem-skt.png) | ![Reddedilen kutunun adımları](gorseller/demo-islem-skt-reddedildi.png) |

Karekod adımlarında her yöntemin görüntüsü, karekodu bulup bulmadığı ve süresi görünür. İlk okuyan yöntem işaretlenir (gerçek akış orada durur, demoda hepsi denenir). Üçüncü görüntüde dört yöntemin hiçbiri geçerli tarih bulamadığı için sistem "okunamadı" kararı verir.

### Test sonuçları ve Nasıl çalışır

| Test sonuçları | Nasıl çalışır |
|---|---|
| ![Test sonuçları](gorseller/demo-test-sonuclari.png) | ![Nasıl çalışır](gorseller/demo-nasil-calisir.png) |

## Kullanılan yöntemler

**Görüntü işleme (OpenCV):** gri tonlama, kontrast artırma (CLAHE), uyarlamalı eşikleme, Otsu eşikleme, fotoğrafı küçültme/büyütme, fotoğrafı parçalara bölüp her parçayı ayrı tarama.

**Hazır modeller ve kütüphaneler:**

- **EasyOCR:** Önceden eğitilmiş, derin öğrenme tabanlı yazı okuma modeli. Bu projede kendi modelimizi eğitmedik.
- **zxing-cpp:** DataMatrix karekodunu çözen kütüphane (klasik algoritma).

**Güvenilirlik kuralları (projenin kendi yazdığı kısım):**

- Ürün numarasının son hanesi (GS1 kontrol hanesi) doğrulanır.
- SKT geçerli olmalı: ay 01-12, yıl makul bir aralıkta.
- **Oylama kuralı:** SKT yazısı için en az iki farklı yöntem aynı geçerli tarihi bulmalı. Bulamazsa sistem "okunamadı" der, tahmin yürütmez.

## Denenip bırakılanlar

- **Gürültü azaltma (fastNlMeansDenoising):** Küçük yazıyı bulanıklaştırdı, OCR sonuçlarını kötüleştirdi.
- **Etiketten bölge kırpma:** Kolay kutularda da sonuçları bozdu, ana yöntem olarak kullanılmadı.
- **Rakam düzeltme kuralı (örn. 4 yerine 1):** Yanlış tarihi doğru gibi gösterme riski nedeniyle kaldırıldı. İlaç için yanlış tarih göstermek, "okuyamadım" demekten kötüdür.

## Test sonuçları

Gerçek ilaç kutuları fotoğraflanıp `degerlendirme.py` ile ölçüldü. Karekod 7 kutuda, SKT yazısı fotoğrafı olan 6 kutuda denendi. SKT yazısı sonucu, aynı kutunun karekodundaki SKT ile karşılaştırılır. Kutu bazında ayrıntılı tablo `sonuclar.md` dosyasındadır ve demo sayfasının **Test sonuçları** bölümünde de görülebilir.

| Yöntem | Sonuç |
|---|---|
| Karekod | 7 / 7 doğru |
| SKT yazısı (oylamalı) | 4 / 6 doğru, 2 güvenli şekilde reddedildi, 0 yanlış |

Reddedilen iki kutuda (kabartma baskı ve alışılmadık rakam biçimi) sistem yanlış tarih vermek yerine "okunamadı" dedi.

Ölçümü yenilemek için proje klasöründe `python degerlendirme.py` çalıştırılır.

## Bilinen sınırlamalar

- Karekod fotoğrafın çok küçük bir parçasıysa ve çözünürlük yüksekse bazı çekimlerde okunmayabilir. Bu durumda uygulama kullanıcıyı SKT yazısı ya da elle girişe yönlendirir.
- Kabartma (renksiz) baskı yazı okumada başarısız olabilir.
- İlaç adı karekodda yoktur, ürün numarasından yerel tabloyla bulunur. Tabloda olmayan ilaçlarda kullanıcı adı yazar ve tablo bunu öğrenir.
- Demo sayfasındaki kamera düğmesi bilgisayarın web kamerasını kullanır. Web kameraları düşük çözünürlükte olduğu için küçük karekodlar okunmayabilir, bu durumda hazır fotoğraflar seçilir.

## Mobil uygulama

Sunucuyu kullanan Android uygulaması (**ilac-takip-mobil** deposu) karekodu fotoğraftan ya da canlı kameradan okur, ilaçları SKT'ye göre renklendirir ve bildirim gönderir. Canlı tarama telefonda yapılır, sunucu fotoğraf okuma ve ilaç adı için kullanılır.

| Ana sayfa | İlaç ekle |
|---|---|
| ![Ana sayfa](gorseller/1-ana-sayfa.jpg) | ![İlaç ekle](gorseller/3-ilac-ekle.jpg) |

## Kurulum ve çalıştırma

Python 3.12 ve VS Code ile geliştirilmiştir.

```
pip install -r requirements.txt
python -m uvicorn sunucu:app --host 0.0.0.0 --port 8000
```

Windows'ta `sunucu_baslat.bat` dosyasına çift tıklamak da sunucuyu başlatır ve bilgisayarın IP adreslerini ekrana yazar. Birden fazla adres çıkarsa gerçek ağ adresi, `172.30.160.1` gibi sanal ağ kartı olmayandır. Mobil uygulamadaki adres kutusuna `http://IP:8000` yazılır. Telefon ve bilgisayar aynı ağda olmalıdır (en güvenlisi telefonun hotspot'u).

Tarayıcıda `http://127.0.0.1:8000/demo` adresi demo sayfasını, `http://127.0.0.1:8000/docs` adresi ise sunucunun otomatik oluşturulan test sayfasını açar.

## Sunucu uçları

| Uç | Ne yapar |
|---|---|
| `GET /demo` | Demo sayfasını açar |
| `POST /karekod` | Karekod fotoğrafını okur. Dönen: durum, gtin, ad, skt, parti |
| `POST /skt` | SKT yazısı fotoğrafını okur. Dönen: durum, skt, yontemler |
| `POST /karekod-detay` | Karekodu okurken denenen her yöntemin sonucunu ve görüntüsünü döndürür (demo sayfasının İşlem adımları bölümü kullanır) |
| `POST /skt-detay` | SKT yazısını okurken her yöntemin görüntüsünü, OCR metnini ve bulduğu tarihi döndürür (demo sayfası kullanır) |
| `GET /ilac-adi/{gtin}` | Ürün numarasına göre ilaç adını döndürür (canlı taramada kullanılır). Dönen: durum, ad |
| `POST /ilac-adi` | Tabloda olmayan ilacın adını kaydeder (gtin, ad) |

## Dosyalar

- `sunucu.py`: FastAPI sunucusu
- `okuyucu.py`: karekod okuma ve kontroller
- `skt_ocr.py`: SKT yazısı okuma ve oylama
- `demo.html`: tarayıcıda açılan demo sayfası (Oku, İşlem adımları, Test sonuçları, Nasıl çalışır)
- `ilaclar.csv`: ürün numarası ve ilaç adı tablosu (kullanıldıkça öğrenir)
- `degerlendirme.py`: test fotoğraflarıyla başarı ölçümü, sonucu `sonuclar.md` dosyasına yazar
- `fotolar/`: test fotoğrafları (ilaç kutuları)
- `gorseller/`: README görselleri
- `denemeler/`: yöntem karşılaştırmaları ve denemeler (`ocr_deneme.py`, `on_isleme.py`, `skt_bolge.py`, `karekod_oku.py`, `hata_analizi.py`)