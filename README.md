# CENG413 Term Project

## Requirements, Sprints and Tests Tracker

Yazılım geliştirme süreçlerinde proje gereksinimlerinin, epic'lerin, sprintlerin, test senaryolarının ve test sonuçlarının yönetilmesini sağlayan web tabanlı bir proje takip sistemidir.

## Team Members

- 200212032
- 210212026
- 210212030

## Technologies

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

- Proje oluşturma, düzenleme ve arşivleme
- Epic oluşturma ve öncelik yönetimi
- İşlevsel gereksinim yönetimi
- Kabul kriterlerinin tanımlanması
- Gereksinim filtreleme
- Gereksinime bağlı test senaryoları
- Sıralı test adımları ve senaryo kopyalama
- Sprint oluşturma ve planlama
- Sprinte gereksinim ekleme ve çıkarma
- Manuel test sonuçlarının kaydedilmesi
- Otomatik gereksinim durumu hesaplama
- Sprint bazında test sonuçları
- Test çalıştırma geçmişi
- Live Sprint Board ve sprint ilerleme yüzdesi
- Tamamlanan sprintler için salt okunur sonuç geçmişi

## Projeler ve epic'ler

Tarayıcıdan `/projects/` adresini açın. **Yeni proje** ile bir proje oluşturun. Proje sayfasındaki **Epic ekle** düğmesiyle bir ana gereksinim kaydedin ve önceliğini seçin.

Aktif epic'ler yüksek öncelikten düşüğe sıralanır. Düzenleme sayfasından kayıtları arşivleyebilirsiniz. Arşivdeki projelerin epic'leri okunabilir ve düzenlemeye kapalıdır.

Her epic satırındaki **Gereksinimler** bağlantısı o epic'in işlevsel gereksinimlerini açar. **Gereksinim ekle** ile beklenen davranışı ve test edilebilir kabul kriterini kaydedin. Kayıtları düzenleyebilir, ad veya kabul kriterine göre arayabilirsiniz.

Bir gereksinimin yanındaki **Test senaryoları** bağlantısını açın. **Test senaryosu ekle** ile senaryoya ad verin, işlem ve beklenen sonucu yazın. **Adım ekle** ile işlemleri uygulanacak sırada ekleyin.

Kaydettikten sonra senaryo, adımlarıyla birlikte ilgili gereksinim altında görünür. **Kopyala**, bağımsız bir yeni senaryo için düzenlenebilir bir taslak açar.

## Sprint planlaması

Proje sayfasında **Sprintler** bölümünden **+ Sprint ekle** düğmesini açın. Sprint adını girin, durumunu belirleyin ve çalışılacak gereksinimleri seçin.

**Sprint oluştur** ile planı kaydedin. Proje sayfasında sprint adına tıklayarak gereksinim ekleyip çıkarabilir, durumu **Planlandı**, **Aktif** veya **Tamamlandı** olarak güncelleyebilirsiniz.

**Tamamlandı** seçimini kaydetmeden önce sprint kapsamını kontrol edin. Bu işlem sprinti düzenlemeye ve yeni sonuç girişine kapatır. Kapanışta gereksinim adı, kabul kriteri, epic adı, senaryo listesi ve her senaryonun o sprintteki son sonucu saklanır. Diğer sprintlerde eklenen senaryolar ve sonuçlar bu geçmişi değiştirmez.

## Live Sprint Board

Proje sayfasındaki **Sprintler** bölümünden **Live Sprint Board** bağlantısını açın. Pano en son oluşturulan aktif sprinti, aktif sprint yoksa en son oluşturulan sprinti açar. Belirli bir sprint için satırdaki **Panoyu aç** bağlantısını kullanın veya panoda sprinti seçip **Göster** düğmesine basın.

Gereksinimler **Test bekliyor**, **Başarısız** ve **Doğrulandı** sütunlarında gruplanır. İlerleme, doğrulanan gereksinim sayısının toplam gereksinim sayısına oranıdır. Yüzde aşağı yuvarlanır. Boş sprintte ilerleme %0 gösterilir. Kart başlığı gereksinimi, senaryo satırı ise seçilen sprintin sonuç ekranını açar.

Pano görünürken her 30 saniyede bir güncellenir. Otomatik yenileme kapatılabilir. **Yenile** düğmesiyle son sonuçları istediğiniz zaman alabilirsiniz. Bağlantı kesilirse mevcut sonuçlar ekranda kalır.

## Test sonuçları

Bir test senaryosunda **Test sonucu gir** bağlantısını açın. Sprinti seçin ve her adımı **Geçti**, **Kaldı** veya **Çalıştırılmadı** olarak kaydedin.

Sonuçlar tarih ve sprint bilgisiyle test geçmişine eklenir.

Sprintten açılan sonuç formunda o sprint seçili gelir. Doğrudan girişte tek aktif sprint varsa otomatik seçilir. Birden fazla aktif sprint varsa hedef sprinti veya **Sprint dışında** seçeneğini açıkça seçin. Kaydın ardından sonuç hangi kapsama yazıldıysa o kapsamın geçmişi gösterilir.

Aynı formu aynı seçimlerle tekrar gönderirseniz uygulama mevcut kaydı gösterir. Sprint veya adım sonuçları değiştiyse seçimleriniz korunur. **Yeni sonuç olarak kaydet** düğmesiyle ayrı bir kayıt oluşturabilirsiniz. Form açıkken tamamlanan bir sprinte yeni sonuç kaydedilemez.

Gereksinim ve sprint sayfaları açık ve görünürken test durumları beş saniyede bir güncellenir. Bu işlem arama metnini ve kaydedilmemiş sprint seçimlerini korur.

### Otomatik durum hesaplama

| Koşul | Sonuç |
| --- | --- |
| Herhangi bir test adımı başarısız | Test senaryosu başarısız |
| Tüm test adımları başarılı | Test senaryosu başarılı |
| Gereksinime bağlı herhangi bir test başarısız | Başarısız |
| Gereksinime bağlı tüm testler başarılı | Doğrulandı |
| Test yok veya başarısız test bulunmadan tamamlanmamış testler var | Test bekliyor |

Gereksinimler, test senaryoları ve test geçmişi ekranlarında **Sonuç kapsamı** menüsü bulunur.

- **Genel** görünüm, her senaryonun sprint içi ve dışındaki tüm kayıtlar arasından son sonucunu kullanır.
- **Sprint dışında** yalnızca sprinte bağlı olmayan çalıştırmaları gösterir.
- Belirli bir sprint seçildiğinde yalnızca o sprintin sonuçları değerlendirilir. Başka bir sprintte geçen bir test bu sprinti doğrulamaz.

Gereksinim listesi ve sprint planında canlı durum sorguları (`format=statuses`) sayfayla aynı filtreleri ve hesaplama kurallarını kullanır.

## Sistem mimarisi

Uygulama Flask tabanlı bir web uygulamasıdır. Kullanıcı arayüzü HTML, CSS ve JavaScript ile hazırlanmıştır. Uygulama verileri PostgreSQL üzerinde saklanır.

Uygulama container'ı stateless olarak tasarlanmıştır. Veritabanı bağlantısı ve gizli yapılandırmalar ortam değişkenleri üzerinden sağlanır.

```text
Web Browser
     |
     v
Gunicorn / Flask
     |
     v
PostgreSQL
```

## Windows üzerinde yerel geliştirme

Python 3.14 ve Docker Desktop kullanın. PowerShell'de proje klasöründe aşağıdaki komutları çalıştırın.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
python scripts/setup_local.py
docker compose up -d --wait db
.\.venv\Scripts\python.exe -m flask --app tracker init-db
.\.venv\Scripts\python.exe -m flask --app tracker run --port 5000
```

Uygulamayı açmak için:

http://127.0.0.1:5000/projects/

Sanal ortam ve bağımlılıklar daha önce kurulmuşsa ilk iki komut atlanabilir.

Flask sunucusunu `Ctrl+C`, yerel veritabanını aşağıdaki komutla durdurabilirsiniz:

```powershell
docker compose stop db
```

PostgreSQL kayıtları Docker biriminde saklanır. `init-db` eksik tabloları ekler ve mevcut kayıtları korur.

`scripts/setup_local.py`, yerel PostgreSQL için rastgele parola ve Flask formları için imza anahtarı içeren `.env` dosyasını oluşturur. Var olan `.env` dosyası korunur.

Flask CLI bu dosyayı otomatik yükler. Compose veritabanını yalnızca `127.0.0.1:55432` üzerinde sunar.

## Docker

Uygulamanın Docker image'ını oluşturmak için:

```powershell
docker build -t ceng413-tracker:v1 .
```

Yerel PostgreSQL veritabanını hazırlamak için:

```powershell
python scripts/setup_local.py
docker compose up -d --wait db
.\.venv\Scripts\python.exe -m flask --app tracker init-db
```

Docker container'ını yerel PostgreSQL ağına bağlayarak çalıştırmak için:

```powershell
$dbUrl = & .\.venv\Scripts\python.exe -c "from dotenv import dotenv_values; print(dotenv_values('.env')['DATABASE_URL'].replace('127.0.0.1:55432', 'db:5432', 1))"

docker run -d --name ceng413-tracker-test --network ceng413-tracker-local_default --env-file .env -e "DATABASE_URL=$dbUrl" -p 127.0.0.1:8080:8080 ceng413-tracker:v1

Remove-Variable dbUrl
```

Docker üzerinden uygulama adresi:

http://127.0.0.1:8080/projects/

Container'ı durdurmak ve kaldırmak için:

```powershell
docker stop ceng413-tracker-test
docker rm ceng413-tracker-test
```

## Docker güvenlik özellikleri

- Multi-stage Docker build
- Sabit Python base image sürümü
- Non-root kullanıcı (UID 65532)
- Bağımlılıkların `pip check` ile kontrolü ve çalışma imajından pip ile ensurepip araçlarının kaldırılması
- Seçili Debian paketlerinin imaj oluşturulurken güncellenmesi
- Ortam değişkenleriyle yapılandırma
- .dockerignore ile gizli dosyaların dışlanması
- Gunicorn üretim sunucusu
- Docker HEALTHCHECK
- Varsayılan uygulama portu: 8080

Gerçek veritabanı şifreleri, API anahtarları ve tokenlar kaynak koda eklenmemelidir.

## VibeHub ve PostgreSQL

Uygulama `DATABASE_URL` ortam değişkeni ile PostgreSQL'e bağlanır.

Formlar için `SECRET_KEY` değeri tüm uygulama örneklerinde aynı, rastgele ve güvenli bir değer olarak tanımlanmalıdır.

VibeHub yapılandırmasında kullanılacak ortam değişkenleri:

| Değişken | Açıklama |
| --- | --- |
| DATABASE_URL | PostgreSQL bağlantı adresi |
| SECRET_KEY | Flask oturum ve form güvenliği anahtarı |
| PORT | Uygulama portu, varsayılan 8080 |

Docker başlangıç komutu Gunicorn'dan önce `init-db` çalıştırır. Kurulum başarısız olursa web sunucusu başlamaz. Docker dışında ilk kurulum veya mevcut şemayı güncellemek için aşağıdaki komutu kullanın.

```bash
python -m flask --app tracker init-db
```

Eski dokuz tabloluk kurulumda `init-db`, `sprint_snapshots` tablosunu ekler. Daha önce tamamlanan sprintlerde kayıtlı bir kapanış görüntüsü yoksa ilk geçişte erişilebilen veriyi saklar. Eski kapanış anı sonradan yapılan değişikliklerden geri oluşturulamaz. Tekrar çalıştırmak kayıtlı görüntülerin üzerine yazmaz.

Geçişten önce yedeği ve tablo oluşturma yetkisini kontrol edin. Eski sürüm kapanış kilidini uygulamadığı için şema geçişi sırasında eski sürümün yazma işlemlerini durdurun.

Yerel Compose ve `.env` hazırlama adımları yalnızca geliştirme ortamı içindir.

VibeHub üzerinde liveness ve readiness kontrolleri ile CPU ve bellek limitleri yapılandırılmalıdır.

Bu entegrasyon sürümü yalnızca yerel ortamda test edildi.

## Health Checks

| Endpoint | Açıklama |
| --- | --- |
| GET / | Uygulama bilgisi veya proje listesine yönlendirme |
| GET /healthz | Uygulamanın çalıştığını kontrol eder |
| GET /readyz | Form imza anahtarını, PostgreSQL bağlantısını ve uygulama tablolarına erişimi kontrol eder |

`/healthz` uygulama çalışıyorsa HTTP 200 döndürür.

`/readyz` için `SECRET_KEY` ve `DATABASE_URL` tanımlı olmalı, uygulama `sprint_snapshots` dahil on PostgreSQL tablosunu okuyabilmelidir. Bu koşullar sağlandığında HTTP 200, aksi halde HTTP 503 döner. Docker HEALTHCHECK, süreç sağlığını `/healthz` üzerinden izler.

## Automated Tests

Yerel otomatik testleri çalıştırmak için:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Veritabanı testleri kendi geçici PostgreSQL şemalarını oluşturup kaldırır. Varsayılan olarak yerel Compose veritabanını kullanırlar.

Ayrı bir test veritabanı kullanmak için `TEST_DATABASE_URL` tanımlanabilir. Üretim veritabanı test amacıyla kullanılmamalıdır.

Test veritabanı ayarı yoksa PostgreSQL gerektiren testler atlanır.

## CI/CD Pipeline

GitHub Actions yapılandırması `.github/workflows/ci.yml` dosyasında bulunmaktadır.

Pipeline aşağıdaki işlemleri gerçekleştirmek üzere hazırlanmıştır:

1. Kaynak kodun alınması
2. Python ortamının hazırlanması
3. Geçici PostgreSQL test servisinin oluşturulması
4. Proje bağımlılıklarının kurulması
5. Pytest ile otomatik testlerin çalıştırılması
6. Pip check ile bağımlılık kontrolü
7. Pip-audit ile güvenlik açığı taraması
8. Docker image build kontrolü

Pipeline push ve main branch'ine yönelik pull request işlemlerinde otomatik olarak çalışacak şekilde yapılandırılmıştır.

PR #1 için otomatik testler, bağımlılık kontrolleri ve Docker imajının derlenmesi başarıyla tamamlandı. [CENG413 CI #2](https://github.com/emirkahyaogluu/ceng413-term-project/actions/runs/48982700681)

## Local Verification Results

13 Aralık 2026 tarihinde yerel PostgreSQL üzerinde geçici şemalarla entegrasyon sürümünün 52 testi geçti. Önceki iki sürümdeki 28 ve 42 testin 21'i ortaktı. Birleşik 49 teste üç entegrasyon testi eklendi.

Yeni testler canlı durum sorguları ile kapanmış sprint panosunun tutarlılığını, değiştirilen formun yeniden gönderilmesini ve eski veritabanı şemasından geçişte kayıtların korunmasını kapsar.

12 Aralık 2026 tarihinde ilk PR sürümü için gerçekleştirilen yerel kontroller:

| Kontrol | Sonuç |
| --- | --- |
| Otomatik testler | 21/21 başarılı |
| Başarısız test | 0 |
| Atlanan test | 0 |
| Test süresi | 11.93 saniye |
| Docker build | Başarılı |
| Docker build süresi | 32.6 saniye |
| Non-root kullanıcı | UID 65532 |
| Health check | HTTP 200 |
| Readiness check | HTTP 200 |
| PostgreSQL bağlantısı | Başarılı |
| Docker web arayüzü | Başarılı |
| GitHub Actions | PR #1 için başarılı (`21a7575`) |
| VibeHub deployment | Bekliyor |

## AI Usage

Projenin geliştirilmesinde OpenAI Codex ve ChatGPT kullanılmıştır.

Yapay zekâ katkıları, yapılan değişiklikler, karşılaşılan hatalar ve doğrulama sonuçları [AI_LOG.md](AI_LOG.md) dosyasında belgelenmiştir.

## Course

Istanbul Okan University

Computer Engineering Department

CENG413 - Term Project

2026 Fall Semester
