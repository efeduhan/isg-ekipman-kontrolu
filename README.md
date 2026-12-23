# Fotoğraftan İSG Ekipman Kontrolü

Fotoğraftaki her kişinin baretini ve yeleğini kontrol eden derin öğrenme uygulaması. Her kişi için üç karardan birini verir: **uygun**, **uygun değil** veya **kontrol edin**.

Derin öğrenme dersi projesi: Nurefşan Ceren Doğan, Canan Mutlu, Efe Duhan Alpay.

## Çalıştırma

Python 3.13 gerekir. Windows PowerShell için:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

Kurulumdan sonra `baslat.bat` dosyasına çift tıklamak yeterlidir.

## Nasıl çalışır?

1. YOLO11s modeli fotoğrafa birkaç ölçekte bakar, kişileri ve ekipmanları bulur.
2. Her ekipman, kutusunun merkezine göre bir kişiye atanır.
3. Aynı ekipman için hem "var" hem "yok" görülürse kişi "uygun" sayılmaz.
4. Bölge kuralı uygulanır: şantiyede baret ve yelek, depoda yalnız yelek.

## Sonuçlar (test seti)

| Ölçüt | Değer |.
|---|---|
| mAP50 / mAP50-95 | 0,782 / 0,495 |
| Durumu net 144 kişiden doğru karar | 118 (%82) |
| Ters karar | 0 |
| Bulunamayan kişi | 17 |

Küçük, uzaktaki ve kalabalıktaki kişilerde hata yapabilir. Gerçek iş güvenliği denetiminin yerine geçmez.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `app.py` | Streamlit arayüzü |
| `src/rules.py` | Eşleştirme ve karar kuralları |
| `src/report.py` | Rapor metni |
| `train.py` | Model eğitimi |
| `degerlendir.py` | Kişi bazında ölçüm |
| `models/best.pt` | Eğitilmiş yolo11s modeli |

## Eğitim ve ölçüm

[Veri setini](https://www.kaggle.com/datasets/snehilsanyal/construction-site-safety-image-dataset-roboflow) indirip `css-data` klasörünü `data` içine koyun.

```powershell
.venv\Scripts\python.exe train.py
.venv\Scripts\python.exe degerlendir.py
```

## Kaynaklar

- Veri seti ve örnek fotoğraflar: Construction Site Safety Image Dataset, Roboflow Universe Projects, CC BY 4.0
- YOLO11: Ultralytics, AGPL-3.0
