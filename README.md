# TrackFlow

**Requirements · Sprints · Tests**

TrackFlow, gereksinimleri, epic’leri, sprintleri, test senaryolarını ve sonuçları tek bir çalışma alanında yönetmek için geliştirilen CENG413 dönem projesidir.

## Ekip devri · 13 Aralık 2026

Geliştirmeye `main` dalından devam edin. 13 Aralık 2026 tarihinde [Canlı TrackFlow](https://ceng413-tracker.okan-uni.atptech.services/) için [078b730](https://github.com/emirkahyaogluu/ceng413-term-project/commit/078b730ae16696232b04f8af7365758233e17505) sürümü yayımlandı. İlk yönetici hesabı oluşturuldu. Yerel PostgreSQL kayıtları Git ile taşınmaz.

1. İlk kurulumda `git clone https://github.com/emirkahyaogluu/ceng413-term-project.git` ve `cd ceng413-term-project` komutlarını çalıştırın. Mevcut bir klonda önce yerel çalışmalarınızı kaydedin, ardından `git fetch origin`, `git switch main` ve `git pull --ff-only origin main` komutlarını kullanın.
2. [Yerel kurulumu](#yerel-kurulum) tamamlayın. Her değişiklik için güncel `main` üzerinden yeni bir dal açın. Testleri yerel PostgreSQL ile çalıştırın ve değişiklikleri pull request ile ekibe gönderin.
3. [GitHub Actions](https://github.com/emirkahyaogluu/ceng413-term-project/actions) kontrollerini izleyin. Yayın için VibeHub’da `main` dalını seçin, commit kimliğini ve tarama sonuçlarını kontrol edin. Dağıtımdan sonra `/healthz`, `/readyz` ve oturum açma akışını doğrulayın.

[Yerel kurulum](#yerel-kurulum) · [Kullanıcı yönetimi](#kullanıcı-yönetimi) · [Örnek sprint](#online-shopping-system) · [Doğrulama sonuçları](#doğrulama-sonuçları) · [AI kullanım günlüğü](AI_LOG.md)

## Ekip üyeleri

- 200212032
- 210212026
- 210212030

## Teknolojiler

- Python 3.14
- Flask
- PostgreSQL 16
- HTML, CSS ve JavaScript
- Psycopg
- Gunicorn
- Docker
- Docker Compose
- Pytest
- GitHub Actions
- VibeHub

## Proje özellikleri

- **Arayüz dili.** Giriş ekranından veya üst çubuktan TR ya da EN seçin. Varsayılan dil Türkçedir. Seçim aynı tarayıcıda bir yıl boyunca çerezde saklanır. Dil değiştirirken seçili sprint ve gereksinim araması korunur. Proje adları, gereksinimler ve test adımları yazıldıkları dilde kalır.
- **Proje ve epic yönetimi.** Projeleri arayın, kart veya liste görünümünü seçin. Epic’leri önceliklendirin, düzenleyin ve arşivleyin. Proje kartındaki ilerleme, tamamlanan sprintlerin toplam sprint sayısına oranıdır.
- **Gereksinimler ve testler.** Kabul kriterlerini yazın, gereksinimleri filtreleyin ve sıralı adımları olan test senaryoları oluşturun. Senaryoları kopyalayın, düzenleyin veya arşivleyin. Gereksinim ve senaryo değişikliklerinde önceki test sonuçları geçmişte korunur.
- **Sprint ve sonuç takibi.** Sprint kapsamını planlayın, adım sonuçlarını seçili sprintte veya sprint dışında kaydedin. TrackFlow test ve gereksinim durumlarını hesaplar. Tamamlanan sprintler kapanış kayıtlarını gösterir.
- **Dashboard ve Live Sprint Board.** Test kapsamını, başarı oranını, yedi günlük çalıştırma dağılımını ve sprint ilerlemesini inceleyin. Panodan ilgili gereksinime ve sonuç formuna geçin.
- **Erişim.** Masaüstünde ve mobilde aynı kullanıcı hesabıyla oturum açın. Yönetici ve kullanıcı yetkileri çalışma alanı genelinde geçerlidir.

## Yerel kurulum

Python 3.14 ve Docker Compose içeren bir Docker kurulumu gerekir. Komutları proje kökünde çalıştırın. Önce ortam değişkenlerinin başka bir veritabanını göstermediğinden emin olun. İlk kurulumda örnek yönetici adını değiştirin ve parolayı gizli istemde iki kez girin. `tracker`, TrackFlow'un Flask paket adıdır.

### Windows · PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe scripts/setup_local.py
docker compose up -d --wait db
.\.venv\Scripts\python.exe -m flask --app tracker init-db
.\.venv\Scripts\python.exe -m flask --app tracker create-user ekip_yoneticisi --role admin
.\.venv\Scripts\python.exe -m flask --app tracker run --port 5000
```

### macOS ve Linux

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/setup_local.py
docker compose up -d --wait db
python -m flask --app tracker init-db
python -m flask --app tracker create-user ekip_yoneticisi --role admin
python -m flask --app tracker run --port 5000
```

[Giriş ekranını](http://127.0.0.1:5000/login) açın. Port 5000 doluysa `--port` değerini ve tarayıcı adresini birlikte değiştirin.

- [setup_local.py](scripts/setup_local.py) yerel PostgreSQL parolası, bağlantı adresi ve imza anahtarını içeren `.env` dosyasını bir kez oluşturur. Var olan dosyayı korur. Flask CLI ve Compose bu dosyayı yükler.
- [Compose](compose.yaml) yalnızca PostgreSQL'i başlatır. Veritabanı `127.0.0.1:55432` üzerinden erişilebilir. Kayıtlar `tracker_pgdata` biriminde tutulur. `init-db` şemayı oluşturur veya günceller. Mevcut bir kurulumu yükseltmeden önce [geçiş adımlarını](#vibehub-ve-postgresql) okuyun.
- Sonraki açılışlarda aynı Python ortamında veritabanını başlatıp Flask'ı çalıştırın. `create-user` yalnızca yeni hesap için gerekir. Flask'ı `Ctrl+C` ile, veritabanını `docker compose stop db` ile durdurun.

## Kullanıcı yönetimi

Tarayıcıda `/login` adresinden giriş yapın. Oturum açmadan proje bağlantısı açarsanız girişten sonra aynı proje sayfasına dönersiniz. Sol menünün altında kullanıcı adınız, rolünüz ve **Çıkış yap** düğmesi görünür. Mobilde önce sol üstteki menü düğmesine dokunun.

Herkese açık kayıt sayfası veya varsayılan parola yoktur. İlk yöneticiyi yerel kurulumda aşağıdaki `create-user` komutuyla, VibeHub’da ise [ilk yönetici kurulumu](#vibehubda-ilk-yönetici-kurulumu) sırasında oluşturabilirsiniz. Ek hesaplar için komutları şeması hazır olan hedef veritabanına bağlı bir ortamda çalıştırın. Windows’ta `python` yerine `.\.venv\Scripts\python.exe` kullanabilirsiniz.

```bash
python -m flask --app tracker create-user ikinci_yonetici --role admin
python -m flask --app tracker create-user ekip_uyesi --role user
```

Her hesap için 15–128 karakterlik benzersiz bir şifreyi gizli istemde iki kez girin. Şifreyi komut satırı argümanına, Git'e veya sohbet mesajına yazmayın. Kullanıcı adları 3–64 karakterdir. Harf, rakam, nokta, alt çizgi ve tire kabul edilir. Büyük ve küçük harf farkı gözetilmez. Rol belirtilmezse `user` seçilir. Mevcut bir kullanıcı adıyla tekrar denerseniz komut hata verir. Bu komut parola veya rol güncellemez.

| İşlem | Yönetici | Kullanıcı |
| --- | --- | --- |
| Ortak çalışma alanındaki projeleri, Dashboard'u, panoyu ve test geçmişini görüntüleme | Evet | Evet |
| Mevcut projelerde epic, gereksinim, sprint ve senaryo oluşturma veya düzenleme, test sonucu girme | Evet | Evet |
| Proje oluşturma ve proje bilgilerini düzenleme | Evet | Hayır |
| Proje, epic veya test senaryosu arşivleme | Evet | Hayır |

Arşiv ve tamamlanmış sprint kısıtlamaları iki rol için de geçerlidir. Roller çalışma alanı genelindedir.

### Giriş ve oturum güvenliği

- Şifreler Werkzeug ile rastgele salt ve 1.000.000 yinelemeli PBKDF2-HMAC-SHA256 kullanılarak saklanır. Hesaplar, oturumlar ve deneme sayaçları için `init-db` üç tablo ekler. Mevcut projelerin sahipliği ve geçmişi değişmez.
- Girişte oturum kimliği ve CSRF değeri yenilenir. Giriş, çıkış ve proje formları CSRF doğrulamasından geçer. İmzalı çerez `HttpOnly` ve `SameSite=Lax` kullanır. Oturum sekiz saat sonra sona erer. Çıkışta sunucudaki oturum kaydı silinir.
- PostgreSQL'de tüm uygulama süreçleri için ortak 15 dakikalık pencerede kullanıcı adı başına 5 ve bağlantı adresi başına 30 başarısız denemeden sonra yeni girişlere HTTP 429 döner. Başarılı giriş kullanıcı adı sayacını temizler. Uygulama istemcinin gönderdiği yönlendirme başlıklarına güvenmez. Ters vekil arkasında aynı kaynak adresini paylaşan kullanıcılar adres sınırını paylaşabilir.
- Üretimde HTTPS ve `SESSION_COOKIE_SECURE=true` kullanın. Doğrudan yerel HTTP geliştirmesinde bu değişkeni boş bırakabilirsiniz. `SECRET_KEY` tüm süreçlerde aynı olmalıdır.

### VibeHub’da ilk yönetici kurulumu

1. Web servisine `TRACKFLOW_INITIAL_ADMIN_PASSWORD` adında geçici bir **Secret** ekleyin. 15–128 karakterlik, yalnızca boşluklardan oluşmayan, benzersiz bir parola kullanın. Parolayı Git’e veya sohbete yazmayın.
2. Servisi başlatın. [Dockerfile](Dockerfile) önce `init-db` komutunu çalıştırır. [İlk yönetici kurulumu](tracker/db.py) yalnızca parola geçerliyse, veritabanında yönetici yoksa ve `admin` adı boşsa bu hesabı oluşturur. Diğer durumlarda hesap oluşturma adımı atlanır. Mevcut hesapların parolaları ve rolleri korunur.
3. `admin` hesabıyla giriş yapmayı doğrulayın. Geçici değişkeni kaldırın, değişikliği uygulayarak servisi yeniden başlatın ve aynı hesapla tekrar giriş yapın.

`/readyz` hesap oluşturulmadan da HTTP 200 döndürebilir. İlk kurulumda giriş yapamıyorsanız önce geçici değişkenin tanımlandığını, ardından `init-db` çıktısını kontrol edin. Değişken tanımlı değilse komut hesap oluşturma adımını sessizce atlar. Bu değişken mevcut bir hesabın parolasını sıfırlamaz.

## Projeler ve epic'ler

Tarayıcıdan `/projects/` adresini açın. **Yeni proje** ile bir proje oluşturun. Proje sayfasındaki **Epic ekle** düğmesiyle bir ana gereksinim kaydedin ve önceliğini seçin.

Aktif epic'ler yüksek öncelikten düşüğe sıralanır. Yöneticiler düzenleme sayfasından kayıtları arşivleyebilir. Arşivdeki projelerin epic'leri okunabilir ve düzenlemeye kapalıdır.

Her epic satırındaki **Gereksinimler** bağlantısı o epic'in işlevsel gereksinimlerini açar. **Gereksinim ekle** ile beklenen davranışı ve test edilebilir kabul kriterini kaydedin. Kayıtları düzenleyebilir, ad veya kabul kriterine göre arayabilirsiniz.

Bir gereksinimin yanındaki **Test senaryoları** bağlantısını açın. **Test senaryosu ekle** ile senaryoya ad verin, işlem ve beklenen sonucu yazın. **Adım ekle** ile işlemleri uygulanacak sırada ekleyin.

Kaydettikten sonra senaryo, adımlarıyla birlikte ilgili gereksinim altında görünür. **Kopyala**, bağımsız bir yeni senaryo için düzenlenebilir bir taslak açar.

### Gereksinim değiştiğinde yeniden test

Gereksinim adını veya kabul kriterini değiştirdiğinizde, o gereksinime bağlı her aktif senaryonun aynı TC numarası ve adımlarla yeni bir sürümü oluşturulur. Önceki **Geçti** ve **Kaldı** sonuçları geçmişte kalır. Genel görünümde, açık sprintlerde ve sprint dışında gereksinim **Test bekliyor** durumuna döner. Bir sprintte yeniden **Doğrulandı** durumuna geçmesi için tüm aktif senaryoların güncel sürümleri o sprintte başarılı olmalıdır.

Değişiklikten önce açılmış sonuç formlarını yeniden açın. Metni değiştirmeden kaydetmek, baştaki veya sondaki boşlukları düzeltmek ya da satır sonu biçimini değiştirmek yeniden test gerektirmez. Tamamlanan sprintler kapanıştaki adı, kabul kriterini, senaryoları ve sonuçları korur. Arşivlenmiş senaryolar ve diğer gereksinimler etkilenmez.

### Test senaryosunu düzenleme ve arşivleme

**Test senaryoları** sayfasında **Düzenle** ile senaryo adını, işlemleri ve beklenen sonuçları değiştirebilir, adım ekleyebilir veya kaldırabilirsiniz. **Değişiklikleri kaydet** seçili kapsama geri döner.

- Ad veya adımlar değiştiğinde TC numarası korunur ve sürüm artar. Senaryo aynı gereksinimin tüm açık sprintlerinde ve sprint dışında yeniden test bekler. Değişiklik yapmadan kaydetmek sürümü veya sonucu değiştirmez.
- **Test geçmişi** her çalıştırmayı o sıradaki adı, sürümü, adımları ve beklenen sonuçlarıyla gösterir. Tamamlanan sprintlerde kapanıştaki senaryo sürümü ve sonuçlar salt okunur kalır.
- Yönetici olarak düzenleme sayfasında **Senaryoyu arşivle** bölümünü açıp **Arşivlemeyi onayla** düğmesine basın. Bu işlem tüm açık sprintleri etkiler ve arayüzden geri alınamaz. **Arşivlenen senaryolar** bölümünden geçmişe ulaşabilirsiniz. Arşivdeki senaryoya yeni sonuç girilemez.
- Başka bir kullanıcı senaryoyu güncellemiş veya arşivlemişse eski düzenleme, arşivleme ve sonuç formları kaydedilmez. Güncel durumu görmek için senaryo listesini yeniden açın.

## Sprint planlaması

Proje sayfasında **Sprintler** bölümünden **+ Sprint ekle** düğmesini açın. Sprint adını girin, durumunu belirleyin ve çalışılacak gereksinimleri seçin.

**Sprint oluştur** ile planı kaydedin. Proje sayfasında sprint adına tıklayarak gereksinim ekleyip çıkarabilir, durumu **Planlandı**, **Aktif** veya **Tamamlandı** olarak güncelleyebilirsiniz.

**Tamamlandı** seçimini kaydetmeden önce sprint kapsamını kontrol edin. Bu işlem sprinti düzenlemeye ve yeni sonuç girişine kapatır. Kapanışta gereksinim adı, kabul kriteri, epic adı, senaryo listesi ve her senaryonun o sprintteki son sonucu saklanır. Diğer sprintlerde eklenen senaryolar ve sonuçlar bu geçmişi değiştirmez.

## Dashboard

Proje sayfasındaki **Dashboard** bağlantısı proje genelini, **Live Sprint Board** üzerindeki bağlantı ise seçili sprinti açar. Kapsam menüsünden bir sprint, **Sprint dışında** veya **Proje geneli** seçilebilir. Proje genelinde arşivlenmiş epic’ler de hesaba katılır. Birden fazla sprintteki aynı gereksinim yalnızca bir kez sayılır.

| Gösterge | Hesaplama |
| --- | --- |
| Doğrulama oranı | Doğrulanan gereksinim / toplam gereksinim |
| Test kapsamı | En az bir senaryosu olan gereksinim / toplam gereksinim |
| Sonuçlanan testler | Son sonucu geçti veya kaldı olan senaryolar / tüm senaryolar |
| Test başarı oranı | Geçen senaryolar / sonuçlanan senaryolar |

Kartlar ve dağılımlar aktif senaryoların güncel sürümüne ait seçili kapsamdaki son sonuçları kullanır. Tamamlanan sprintlerde kapanış kayıtları geçerlidir. Yüzdeler aşağı yuvarlanır. Sonuçlanan test yoksa başarı oranı çizgiyle gösterilir. Çalıştırma grafiği tekrarlar, eski sürümler ve arşivlenen senaryolar dahil tüm çalıştırmaları sayar ve son kaydın bulunduğu günle biten yedi takvim gününü Türkiye saatine göre gösterir.

Sprint ilerlemesi bölümü karşılaştırma için her zaman projenin tüm sprintlerini gösterir. Sprint adına tıklayarak kapsamı değiştirin veya **Pano** bağlantısıyla ilgili panoyu açın. Başarısız ve senaryosuz gereksinimlerin bağlantıları aynı kapsamda test senaryolarına gider.

## Live Sprint Board

Proje sayfasındaki **Sprintler** bölümünden **Live Sprint Board** bağlantısını açın. Pano en son oluşturulan aktif sprinti, aktif sprint yoksa en son oluşturulan sprinti açar. Belirli bir sprint için satırdaki **Panoyu aç** bağlantısını kullanın veya panoda sprinti seçip **Göster** düğmesine basın.

Gereksinimler **Test bekliyor**, **Başarısız** ve **Doğrulandı** sütunlarında gruplanır. İlerleme, doğrulanan gereksinim sayısının toplam gereksinim sayısına oranıdır. Yüzde aşağı yuvarlanır. Boş sprintte ilerleme %0 gösterilir. Kart başlığı gereksinimi, senaryo satırı ise seçilen sprintin sonuç ekranını açar.

Açık ve görünür panoda otomatik yenileme her 5 saniyede bir yeni sonuçları sorgular. Klavye odağı pano içeriğindeyken ekranın yenilenmesi ertelenir. Otomatik yenileme kapatılabilir. **Yenile** düğmesiyle son sonuçları istediğiniz zaman alabilirsiniz. Bağlantı kesilirse mevcut sonuçlar ekranda kalır.

## Test sonuçları

Bir test senaryosunda **Test sonucu gir** bağlantısını açın. Sprinti seçin ve her adımı **Geçti**, **Kaldı** veya **Çalıştırılmadı** olarak kaydedin.

Sonuçlar tarih ve sprint bilgisiyle test geçmişine eklenir.

Sprintten açılan sonuç formunda o sprint seçili gelir. Doğrudan girişte gereksinimin bağlı olduğu tek bir aktif sprint varsa uygulama onu önerir. Birden fazla aktif sprint varsa hedef sprinti veya **Sprint dışında** seçeneğini açıkça seçin. Bu öneri genel geçmişi filtrelemez. Kaydın ardından sonuç hangi kapsama yazıldıysa o kapsamın geçmişi gösterilir.

Aynı formu aynı seçimlerle tekrar gönderirseniz uygulama mevcut kaydı gösterir. Sprint veya adım sonuçları değiştiyse seçimleriniz korunur. **Yeni sonuç olarak kaydet** düğmesiyle ayrı bir kayıt oluşturabilirsiniz. Form açıkken tamamlanan bir sprinte yeni sonuç kaydedilemez.

Gereksinim ve sprint sayfaları açık ve görünürken test durumları beş saniyede bir güncellenir. Bu işlem arama metnini ve kaydedilmemiş sprint seçimlerini korur.

### Otomatik durum hesaplama

| Koşul | Sonuç |
| --- | --- |
| Herhangi bir test adımı başarısız | Test senaryosu başarısız |
| Tüm test adımları başarılı | Test senaryosu başarılı |
| Başarısız adım yok ve en az bir adım çalıştırılmamış | Test senaryosu çalıştırılmadı |
| Gereksinime bağlı herhangi bir test başarısız | Başarısız |
| Gereksinime bağlı tüm testler başarılı | Doğrulandı |
| Test yok veya başarısız test bulunmadan tamamlanmamış testler var | Test bekliyor |

Gereksinimler, test senaryoları ve test geçmişi ekranlarında **Sonuç kapsamı** menüsü bulunur.

- **Genel** görünüm, aktif senaryoların güncel sürümüne ait sprint içi ve dışındaki sonuçlar arasından sonuncusunu kullanır.
- **Sprint dışında** yalnızca sprinte bağlı olmayan çalıştırmaları gösterir.
- Belirli bir sprint seçildiğinde yalnızca o sprintin sonuçları değerlendirilir. Başka bir sprintte geçen bir test bu sprinti doğrulamaz.

Gereksinim listesi ve sprint planında canlı durum sorguları (`format=statuses`) sayfayla aynı filtreleri ve hesaplama kurallarını kullanır.

### Online Shopping System

13 Aralık 2026 tarihli demo için **Online Shopping System** projesinde **Shopping Cart Management** epic’i ve **Sprint 1 - Shopping Cart Management** oluşturuldu. Aşağıdaki sonuçlar TrackFlow’un durum hesabını göstermek için elle girilen örneklerdir.

| Gereksinim | Senaryo | 1. adım | 2. adım | Panodaki durum |
| --- | --- | --- | --- | --- |
| REQ-1 | TC-1 · Sepete ürün ekleme | Geçti | Geçti | Doğrulandı |
| REQ-2 | TC-2 · Sepetten ürün kaldırma | Geçti | Kaldı | Başarısız |
| REQ-3 | TC-3 · Ürün miktarını değiştirme | Çalıştırılmadı | Çalıştırılmadı | Test bekliyor |

**Live Sprint Board** ve **Dashboard** üzerinde aynı sprinti seçin. Üç gereksinimin de senaryosu olduğu için test kapsamı **%100**. Yalnızca REQ-1 doğrulandığı için ilerleme **%33** (1/3). Sonuçlanan iki senaryodan biri geçtiği için test başarı oranı **%50** (1/2). TC-3 için henüz sonuç girilmedi.

### İki sekmede örnek kontrol

Yukarıdaki üç durumu korumak için bu denemeyi ayrı bir projede yapın.

1. Yönetici hesabıyla yeni bir proje ve epic oluşturun. Kabul kriteri olan bir gereksinim ve ona bağlı iki adımlı tek bir test senaryosu ekleyin.
2. Gereksinimi yeni bir aktif sprinte ekleyin. İlk sekmede bu sprintin panosunu açın. Kart **Test bekliyor** sütununda, ilerleme %0 olmalıdır.
3. Senaryo bağlantısını ikinci sekmede açın. Seçili sprinti kontrol edin, bir adımı **Geçti**, diğerini **Kaldı** olarak kaydedin. Panoya döndüğünüzde kartın **Başarısız** sütununa geçtiğini kontrol edin.
4. Aynı sprintte iki adımı da **Geçti** olarak yeniden kaydedin. Panoda **Doğrulandı** ve %100 ilerleme, test geçmişinde ise iki ayrı çalıştırma görünmelidir.

## Sistem mimarisi

Uygulama Flask tabanlı bir web uygulamasıdır. Kullanıcı arayüzü HTML, CSS ve JavaScript ile hazırlanmıştır. Uygulama verileri PostgreSQL üzerinde saklanır.

Uygulama container'ı stateless çalışır. Proje verileri, oturum kimliklerinin özetleri ve giriş denemesi sayaçları PostgreSQL'de tutulur. Veritabanı bağlantısı ve gizli yapılandırmalar ortam değişkenleri üzerinden sağlanır.

```text
Web Browser
     |
     v
Gunicorn / Flask
     |
     v
PostgreSQL
```

## Docker ile yerel çalıştırma

Flask geliştirme sunucusu yerine [Dockerfile](Dockerfile) ile Gunicorn kullanabilirsiniz. Yerel kurulumdaki `.env` dosyasını, çalışan Compose veritabanını ve ilk kullanıcıyı hazırlayın. Aşağıdaki PowerShell örneği, mevcut yerel bağlantıyı Docker ağı içinde `db:5432` adresine yönlendirir. Parola komut satırına yazılmaz.

```powershell
docker build -t ceng413-tracker:local .
$previousDbUrl = $env:DATABASE_URL
try {
    $env:DATABASE_URL = & .\.venv\Scripts\python.exe -c "from dotenv import dotenv_values; print(dotenv_values('.env')['DATABASE_URL'].replace('127.0.0.1:55432', 'db:5432', 1))"
    if ($LASTEXITCODE -ne 0) { throw "Yerel bağlantı okunamadı." }
    docker run -d --name ceng413-tracker-test --network ceng413-tracker-local_default --env-file .env -e DATABASE_URL -p 127.0.0.1:8080:8080 ceng413-tracker:local
} finally {
    $env:DATABASE_URL = $previousDbUrl
    Remove-Variable previousDbUrl
}
```

[Docker giriş ekranını](http://127.0.0.1:8080/login) açın. Uygulama çalışırken yeni bir kullanıcı oluşturmak için `docker exec -it ceng413-tracker-test python -m flask --app tracker create-user ekip_uyesi --role user` komutunu kullanabilirsiniz.

Yerel uygulama container'ını kapatıp kaldırmak için aşağıdaki komutları çalıştırın. PostgreSQL birimi korunur.

```powershell
docker stop ceng413-tracker-test
docker rm ceng413-tracker-test
```

### Docker güvenlik özellikleri

- Multi-stage Docker build
- İki aşamada da `python:3.14.11-alpine3.25` taban imajı
- Non-root kullanıcı (UID 65532)
- Bağımlılıkların `pip check` ile kontrolü ve çalışma imajından pip ile ensurepip araçlarının kaldırılması
- Çalışma imajında kurulu Alpine paketlerinin `apk upgrade --no-cache` ile güncellenmesi
- Ortam değişkenleriyle yapılandırma
- .dockerignore ile gizli dosyaların dışlanması
- Gunicorn üretim sunucusu
- Docker HEALTHCHECK
- Varsayılan uygulama portu `8080`

Gerçek veritabanı şifreleri, API anahtarları ve tokenlar kaynak koda eklenmemelidir.

## VibeHub ve PostgreSQL

Uygulama `DATABASE_URL` ortam değişkeni ile PostgreSQL'e bağlanır.

Formlar için `SECRET_KEY` değeri tüm uygulama örneklerinde aynı, rastgele ve güvenli bir değer olarak tanımlanmalıdır.

VibeHub'da PostgreSQL bileşeninin kurulmasını bekleyin ve bileşeni uygulamaya bağlayın. Aşağıdaki ayarları platform üzerinden sağlayın. Bağlantı adresi ve imza anahtarı için gizli değerleri kullanın.

| Değişken | Açıklama |
| --- | --- |
| DATABASE_URL | PostgreSQL bağlantı adresi |
| SECRET_KEY | Flask oturum ve form güvenliği anahtarı |
| SESSION_COOKIE_SECURE | Üretimde HTTPS için `true` |
| PORT | Uygulama portu, varsayılan 8080 |

### Kurulum ve şema geçişi

Mevcut bir veritabanını güncellemeden önce yedeği ve şema değişikliği yetkilerini kontrol edin. Eski uygulama süreçlerini durdurarak geçiş sırasında yazma işlemlerini önleyin.

Docker başlangıç komutu Gunicorn'dan önce `init-db` çalıştırır. Kurulum başarısız olursa web sunucusu başlamaz. Docker dışında ilk kurulum veya mevcut şemayı güncellemek için aşağıdaki komutu çalıştırın.

```bash
python -m flask --app tracker init-db
```

Eski dokuz tabloluk kurulumda `init-db`, `sprint_snapshots` tablosunu ekler. Daha önce tamamlanan sprintlerde kayıtlı bir kapanış görüntüsü yoksa ilk geçişte erişilebilen veriyi saklar. Eski kapanış anı sonradan yapılan değişikliklerden geri oluşturulamaz. Tekrar çalıştırmak kayıtlı görüntülerin üzerine yazmaz.

Senaryo sürümlerine geçişte `init-db` mevcut senaryoları, adımları ve çalıştırmaları sürüm 1 olarak işaretler. Eski çalıştırmalara senaryo adını ekler. Sürüm bilgisi içermeyen kapanış kayıtları sürüm 1 ile açılır. Gerekli sütunlar eksikse `/readyz` HTTP 503 döndürür.

### Yayın öncesi ve sonrası kontroller

- Yerel Compose ayarlarını yalnızca geliştirme ortamında kullanın. VibeHub'da uygulama portunu, CPU ve bellek limitlerini, liveness için `/healthz` ve readiness için `/readyz` yollarını ayarlayın.
- Hedef commit için CI ve platformdaki güvenlik taramalarını kontrol edin. Yayından sonra çalışan sürümü ve iki sağlık kontrolünün HTTP 200 döndürdüğünü doğrulayın.
- İlk kurulumda [yönetici hesabını](#kullanıcı-yönetimi) hazırlayın. Girişi, sprint ve test geçmişine erişimi ve yeniden başlatma sonrası kalıcılığı ayrıca doğrulayın.

## Sağlık kontrolleri

| Endpoint | Açıklama |
| --- | --- |
| GET / | Uygulama bilgisi veya proje listesine yönlendirme |
| GET /healthz | Uygulamanın çalıştığını kontrol eder |
| GET /readyz | Form imza anahtarını, PostgreSQL bağlantısını ve uygulama tablolarına erişimi kontrol eder |

`/healthz` uygulama çalışıyorsa HTTP 200 döndürür.

`/healthz` ve `/readyz` giriş gerektirmez. `/readyz` için `SECRET_KEY` ve `DATABASE_URL` tanımlı olmalı, uygulama `sprint_snapshots`, `app_users`, `auth_sessions` ve `login_attempts` dahil 13 PostgreSQL tablosunu okuyabilmelidir. İlk kullanıcı oluşturulmadan da kontrol çalışır. Bu koşullar sağlandığında HTTP 200, aksi halde HTTP 503 döner. Docker HEALTHCHECK, süreç sağlığını `/healthz` üzerinden izler.

## Otomatik testler

`requirements-dev.txt` bağımlılıklarını kurun. Yerel PostgreSQL çalışırken proje kökünde tam test grubunu çalıştırın.

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

macOS veya Linux'ta etkin sanal ortamda `python -m pytest -v` kullanın. Yalnızca pano ve canlı durum testleri için aynı komuta `tests/test_projects.py -k "board or live_status"` ekleyin.

[Veritabanı testleri](tests/conftest.py) her test için geçici bir PostgreSQL şeması oluşturur ve sonunda kaldırır. `TEST_DATABASE_URL` tanımlıysa o bağlantıyı kullanır. Aksi halde `.env` içinde `127.0.0.1:55432/tracker` adresindeki yerel Compose veritabanını arar. Uygun yapılandırma yoksa bu testler atlanır. Sonuçlarda atlanan test sayısını da kontrol edin. Üretim veritabanını testlerde kullanmayın.

## CI ve yayın süreci

[GitHub Actions iş akışı](.github/workflows/ci.yml) her push işleminde, `main` hedefli pull request'lerde veya elle başlatılır. Python 3.14 ve geçici PostgreSQL 16 servisiyle `pytest`, `pip check`, `pip-audit` ve Docker imajı derleme adımlarını çalıştırır. Bu iş akışında otomatik dağıtım adımı yoktur. VibeHub derlemesi, platform güvenlik kontrolleri ve yayın ayrı aşamalardır.

## Doğrulama sonuçları

### İlk yönetici desteği ve canlı yayın · 13 Aralık 2026

- Yerel PostgreSQL 16 ile **79/79 test geçti**. [İlk yönetici testleri](tests/test_initial_admin.py) geçersiz parolaları, giriş işlemini, tekrar kurulumu ve mevcut hesapların korunmasını kapsar.
- `078b730` için GitHub Actions ve VibeHub güvenlik kontrolleri geçti. VibeHub build sürümü `20261213.5`, ilk yönetici kurulumundan sonraki yapılandırma sürümü `20261213.5.1` oldu. Yayın sonrası iki sağlık adresi de HTTP 200 döndürdü.

### İlk yönetici desteğinden önceki yerel kontroller · 13 Aralık 2026

| Kapsam | Doğrulanmış sonuç |
| --- | --- |
| Önceki yerel çalıştırma | Alpine tabanlı nihai imajda geçici PostgreSQL 16.15 ile **76/76 test geçti** (213,92 sn). İlk açılışta ve yeniden başlatmada UID/GID 65532:65532, sağlık ve hazırlık kontrollerinde HTTP 200 doğrulandı. |
| Pano yenilemesi 5 saniyeye indirildikten sonra | **12/12 seçili test geçti** (35,94 sn). Bu testler 76 testin içindedir. |
| İki Chrome sekmesiyle yerel kontrol | Pano, gereksinim listesi ve sprint planı elle yenilemeden **Başarısız** ve ardından **Doğrulandı** gösterdi. İlerleme %0'dan %100'e çıktı. İkinci sprint %0'da kaldı. |
| Önceki test envanteri | `pytest --collect-only` ile 50 proje, 9 kimlik doğrulama, 10 sağlık ve 7 sonuç testi bulundu. |
| Yerel Docker imajı | Python 3.14.11 ve Alpine 3.25 ile derlendi. Trivy 0.77.0, 13 Aralık 2026 taramasında 30 işletim sistemi ve 11 Python paketinde bilinen açık bulmadı. İmajda gizli bilgi eşleşmesi çıkmadı. |

### Önceki sürümlere ait kayıtlar

- **PR #1 · `21a7575` · 12 Aralık 2026.** Yerel 21/21 test, Docker derlemesi, UID 65532 ve yerel `/healthz` ile `/readyz` kontrolleri başarılıydı. [GitHub Actions çalıştırması #2](https://github.com/emirkahyaogluu/ceng413-term-project/actions/runs/48982700681) bu commit'e aittir. O aşamada VibeHub yayını bekliyordu.
- **Önceki VibeHub yayını · `20261213.3`.** `feature/project-tracker` dalındaki `c3692ca` sürümüyle eksik PostgreSQL tablolarının otomatik kurulumu devreye alındı.

## Yapay zekâ kullanımı

[AI_LOG.md](AI_LOG.md) içinde OpenAI Codex ve ChatGPT ile yapılan çalışmalar, değişiklikler, hata örnekleri, düzeltmeler ve doğrulama sonuçları bulunur. Ekip üretilen kodu gözden geçirip açıklayabilmeli ve aynı test ve güvenlik kontrollerinden geçirmelidir. Anahtarları, parolaları ve bağlantı bilgilerini sohbetlerde veya Git'te paylaşmayın.

## Ders

İstanbul Okan Üniversitesi · Bilgisayar Mühendisliği · CENG413 · 2026 Güz

[Dönem projesi yönergeleri](https://github.com/mehmet-kahraman/okan-uni-ceng413/tree/main/Term%20Project)
