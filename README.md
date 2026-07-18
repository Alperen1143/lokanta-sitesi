# Lokanta Django Sitesi

Türkçe içerik, dinamik menü, restoran profili, galeri, iletişim formu ve masa rezervasyonu içeren Django projesi.

## Yerel geliştirme

Python 3.13 ve sanal ortam önerilir:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Ortam değişkeni verilmezse proje SQLite, `DEBUG=True` ve yerel hostlarla çalışır. Gerçek `.env` dosyası otomatik okunmaz; değişkenleri barındırma platformunda tanımlayın veya yerel kabuğa yükleyin. Gerekli değişkenler için `.env.example` dosyasını temel alın.

## Production dağıtımı

1. `.env.example` içindeki değerleri platformun gizli ortam değişkenleri bölümünde tanımlayın. Güçlü ve benzersiz bir `DJANGO_SECRET_KEY` kullanın.
2. PostgreSQL için `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` ve `POSTGRES_PORT` değerlerini girin. `POSTGRES_DB` tanımlı değilse SQLite kullanılmaya devam eder.
3. Bağımlılıkları yükleyip veritabanını ve statik dosyaları hazırlayın:

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
gunicorn config.wsgi:application --bind 0.0.0.0:8000
```

WhiteNoise yalnızca statik dosyaları sunar. Kullanıcıların yüklediği `media/` dosyaları production ortamında kalıcı disk, nesne depolama veya CDN üzerinden sunulmalıdır. Reverse proxy `X-Forwarded-Proto: https` başlığını doğru iletmelidir.

Railway Volume `/app/media` yoluna bağlıysa aşağıdaki ortam değişkenini tanımlayın:

```text
MEDIA_ROOT=/app/media
```

Production ortamında `/media/` istekleri traversal kontrolü yapan ayrı bir Django `FileResponse` view'ı üzerinden sunulur. Statik dosyalar WhiteNoise altında `/static/` yolunda kalır.

HSTS değerini ilk dağıtımda kısa bir süreyle deneyip HTTPS ve tüm alt alan adları doğrulandıktan sonra `31536000` ve preload seçeneklerine yükseltmek daha güvenlidir.

## E-posta bildirimleri

Yerel geliştirmede varsayılan console backend e-postaları terminale yazar. Production ortamında aşağıdaki değerleri platformun gizli ortam değişkenlerinde tanımlayın:

```text
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=notifications@example.com
EMAIL_HOST_PASSWORD=<uygulama-parolası>
DEFAULT_FROM_EMAIL=Lokanta <notifications@example.com>
RESTAURANT_NOTIFICATION_EMAIL=owner@example.com
```

SMTP parolasını `.env.example`, kaynak kod veya Git geçmişine eklemeyin. Rezervasyon ve iletişim kayıtları e-posta gönderimi başarısız olsa da kaydedilir; hata ayrıntıları `restaurant.email` logger'ına yazılır.

## Görsel ve performans yaklaşımı

- Menü, logo ve hero yüklemeleri JPG/JPEG/PNG/WEBP ile ve en fazla 8 MB ile sınırlandırılır; galeri sınırı 5 MB'dir.
- Liste görsellerinde sabit en-boy alanları ve `loading="lazy"` kullanılır; hero görseli ilk görünümde olduğu için öncelikli yüklenir.
- Production için orijinal dosyaları değiştirmeden thumbnail/WebP türevleri üreten bir medya servisi veya CDN kullanılması önerilir.
- Menü sorguları `prefetch_related`, ana sayfa seçkisi `select_related` kullanır; yeni ilişkiler eklenirken sorgu sayısı testleri korunmalıdır.

## Kontroller

```bash
python manage.py check
python manage.py test
python manage.py collectstatic --noinput
```
