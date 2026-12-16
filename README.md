# GuvenLink Projesi

Veritabanı ve Makine Öğrenmesi Entegrasyonu dersi için yaptığım projedir. Girilen bir URLnin oltalama sitesi olup olmadığını tahmin ediyor.

Veri PostgreSQL de tutuluyor ve model veriyi veritabanından çekerek eğitiliyor sonra yapılan her tahmin tekrar veritabanına kaydediliyor.

## Geliştirme süreci



 16.11.2026  Proje yapısı, PostgreSQL şeması ve veri setinin veritabanına yüklenmesi 
 17.11.2026  URL özellik çıkarımı, model eğitimi ve model karşılaştırması 
 19.11.2026 Flask REST API, Postman testleri, 
 20.11.2026 arayüz ve Docker yapılandırması 
 21.11.2026  Arayüze eklemeler yapildi., demo sorguları eklendi 
 10.12.2026  Tranco listesiyle benzer site kontrolü eklendi. Rapor olusturma asamasi.
 13.12.2026 Proje githuba eklendi.
 14.12.2026 Rapor tamamlandi.
 15.12.Youtube videosu yüklendi
 16.12.2026 Teslim edildi.

# Veri seti

Kaggle'daki (https://www.kaggle.com/datasets/shashwatwork/web-page-phishing-detection-dataset) veri setini kullandım.

Girilen adresin bilinen bir siteyi taklit edip etmediğini kontrol etmek için Tranco (https://tranco-list.eu/list/8PNVV) popüler siteler listesini  kullandım. Listenin ilk 100.000 alan adı `popular_domains` tablosuna yükleniyor ve benzerlik araması PostgreSQL'in `pg_trgm` eklentisiyle yapılıyor.

# Çalıştırmak

Docker Desktop kurulu olmali ve Bunu calistirmali.

```
docker compose up --build
```

Bu komut veritabanını kuruyor veriyi yüklüyor modeli eğitiyor ve uygulamayı başlatıyor. Sonra http://localhost:5000 adresinden açılabilir.

Her şeyi sıfırlamak için:

```
docker compose down -v
```

Docker olmadan çalıştırmak için:

```
docker compose up -d db
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python scripts/load_data.py
python ml/train.py
python app/app.py
```

# Klasörler

- `app/` Flask uygulaması SQL sorguları özellik çıkarma ve arayüz
- `db/` veritabanı şeması
- `ml/` model eğitimi
- `scripts/` veri yükleme özellik kontrolü ve başlangıç scripti
- `docs/` Postman koleksiyonu

# API

- `GET /api/v1/health`
- `POST /api/v1/predictions` → `{"url": "..."}`
- `GET /api/v1/predictions`
- `GET /api/v1/predictions/<id>`
- `PATCH /api/v1/predictions/<id>/feedback` → `{"feedback": "correct"}` ve ya `"incorrect"`
- `GET /api/v1/models`
- `GET /api/v1/stats`
- `GET /api/v1/sites/<alan_adi>` → sorgu geçmişi, ortalama puan ve son yorumlar
- `POST /api/v1/sites/<alan_adi>/reviews` → `{"rating": 1-5, "comment": "..."}`

İstekler `docs/GuvenLink.postman_collection.json` dosyası ile Postmanden denenebilir.


## Arayüz

Arayüz icin sade bir tasarim kullanilmistir.  Sayfanın düzenini hangi bilgilerin gösterileceğini ve sonuçların nasıl sunulacağını kendim belirledim: URL girildikten sonra sayfa iki sütuna ayrılıyor, solda tahmin sonucu ve benzer site uyarısı, sağda kullanıcı yorumları yer alıyor. 
 Görünüm için GitHub'daki açık kaynak projelerin kodlarından yararlandım ve beğendiğim kısımları kendi sayfama uyarladım(ornegin url yazisi ve rengi.)


# Sonuçlar

 Model | Accuracy | F1 

 Random Forest | 0.888 | 0.888 
 kNN | 0.865 | 0.864 
 Gradient Boosting | 0.854 | 0.856 
 Logistic Regression | 0.823 | 0.822 

En iyi sonucu Random Forest verdi uygulama bu modeli kullanıyor.

# Fatma Yegit 