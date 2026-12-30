# e-Okul Fotoğraf Küçültücü

Öğrenci fotoğraflarını e-Okul'a uygun hâle getirir: yüzü kendisi bulur, 133×171 piksel oranında kırpar,
gerekirse elle düzeltilir ve 20 KB'tan büyük bir JPG olarak kaydeder. Fotoğraflar bilgisayardan dışarı çıkmaz.

## İki sürüm

- **Program** (`main.py`, PyQt6): masaüstündeki `eOkul_Hazir_Fotograflar` klasörüne kaydeder.
- **Tek sayfa** (`eOkul_Foto_Kucultucu.html`): çift tıklayınca tarayıcıda açılır, internet ve kurulum istemez,
  İndirilenler klasörüne kaydeder. Yüz bulma modeli sayfanın içindedir.

## Çalıştırma

Python 3.12, `pip install -r requirements.txt`, ardından `python main.py`.

Windows için hazır zip'te Python da vardır: ayıklayıp `eOkul Foto Kucultucu.exe` açılır. Bu dosya, Python'un kendi
imzalı `pythonw.exe` dosyasının adı değiştirilmiş hâlidir; açılınca `paket/sitecustomize.py` programı başlatır.
Akıllı Uygulama Denetimi açık bir Windows 11'de, internetten indirilmiş sayılan dosyalarla denenmiştir.

## Dosyalar

- `main.py`: pencere
- `foto.py`: açma, yüz bulma, kırpma ve kaydetme
- `haarcascade_frontalface_default.xml`: OpenCV yüz bulma modeli
- `html/`: tek sayfanın kaynağı (`sablon.html`, `yuz.js`); değişince `python html/yap.py`
- `paket/`: zip'e giren `OKU_BENI.txt` ve başlatıcı
- `paketle.py`: eski bir zip'ten yenisini yapar

## Lisans

Bu depodaki kod MIT lisanslıdır: [LICENSE](LICENSE). İki parça OpenCV'den gelir ve kendi bildirimini dosyanın başında
taşır: `haarcascade_frontalface_default.xml` ve `html/yuz.js` (OpenCV yüz bulucusunun JavaScript uyarlaması).
OpenCV'nin lisansı Apache-2.0'dır; metni `paket/lisanslar` klasöründedir.

Pencere PyQt6 kullanır (GPL-3.0); PyQt6 içeren hazır zip bu yüzden GPL-3.0 koşullarıyla dağıtılır. Zip'teki parçaların
lisans metinleri `lisanslar` klasöründedir.
