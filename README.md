# CPM1 Telegram + Web Demo Panel

Bu proje, CPM1 adıyla etiketlenmiş **bağımsız bir demo yönetim sistemi** örneğidir.
Gerçek Car Parking Multiplayer hesaplarına bağlanmaz; oyun sunucusuna istek göndermez,
hesap kopyalamaz ve oyundaki coin/para/rank değerlerini değiştirmez.

## Gereksinimler
- Python 3.10+
- Telegram'da BotFather üzerinden oluşturduğun bot tokenı
- HTTPS destekleyen bir web hosting (webhook için)

## Yerelde çalıştırma
1. Projeyi aç ve terminalde klasöre gir.
2. Sanal ortam oluştur: `python -m venv .venv`
3. Etkinleştir:
   - Windows: `.venv\\Scripts\\activate`
   - macOS/Linux: `source .venv/bin/activate`
4. Paketleri kur: `pip install -r requirements.txt`
5. `.env.example` dosyasını `.env` olarak kopyala ve değişkenleri ortamına tanımla.
6. Çalıştır: `python app.py`
7. Panel: `http://127.0.0.1:5000/admin`

Uygulama ortam değişkenlerini otomatik olarak `.env` dosyasından okumaz.
Hosting panelinden tanımla veya yerelde çalıştırmadan önce terminale aktar.

## Telegram webhook kurulumu
Uygulamayı HTTPS adresi olan bir web servisine dağıt. Ardından aşağıdaki URL'yi
tarayıcıdan veya terminalden çağırarak webhook kur:

`https://api.telegram.org/bot<BOT_TOKEN>/setWebhook?url=https://<DOMAIN>/telegram/webhook&secret_token=<WEBHOOK_SECRET>`

Tokenı kimseyle paylaşma. Webhook secret değerini de gizli tut.

## Güvenlik
- `APP_SECRET`, `ADMIN_PASSWORD` ve `WEBHOOK_SECRET` değerlerini değiştir.
- Gerçek kullanıcıların oyun şifrelerini veya doğrulama kodlarını isteme/kaydetme.
- Üretim kullanımı için HTTPS, güçlü parola, erişim kısıtlaması ve yedekleme ekle.
- Ücretsiz hosting sağlayıcılarının uyku ve kalıcı disk kısıtları olabilir.
