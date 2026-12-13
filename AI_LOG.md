# AI Use Log

Yapay zekâ katkıları, yapılan düzeltmeler ve gözlenen hatalar burada tutulur. Yapay zekâ ile üretilen kod da projenin test ve güvenlik kontrollerinden geçmelidir. Ekip, teslim edilen kodu açıklayabilmelidir.

| Tarih | Araç | Görev | Yapılan değişiklik / kontrol | Gözlenen hata ve düzeltme |
| --- | --- | --- | --- | --- |
| 2026-12-12 | OpenAI Codex | Mevcut projeyi bulma ve ilk Flask iskeletini hazırlama | Gerçek Git checkout bulundu; TermProject.pptx gereksinimleri okundu. Flask başlangıcı, sağlık kontrolleri, PostgreSQL ortam ayarı, pytest altyapısı ve çalıştırma belgeleri hazırlandı. | İlk çalışma klasörünün repo olduğu varsayıldı; klasör boş çıkınca masaüstündeki gerçek checkout bulundu. Sunum metnini çıkartırken CP1254 kodlama hatası oluştu; çıktı UTF-8 olarak ayarlanıp okuma tamamlandı. |
| 2026-12-12 | OpenAI Codex | Proje ve epic kayıtları | PostgreSQL tabloları, yerel Compose ayarları, listeleme, oluşturma, düzenleme, öncelik ve arşiv formları eklendi. | İlk test çalışmasında kısıtlı ortam Docker ağına ulaşamadı. Yerel ağ erişimiyle gerçek PostgreSQL 16.15 üzerinde çalıştırılan 13 test geçti. |
| 2026-12-12 | OpenAI Codex | Epic altında işlevsel gereksinim ve kabul kriteri | PostgreSQL tablosu, oluşturma ve düzenleme formu, epic bazında listeleme ve metin araması eklendi. | Ayrı test şemalarında oturumlar arası kalıcılık, yanlış epic üzerinden düzenleme ve arşivde yazma kontrolleri dahil 15 test geçti. |
| 2026-12-12 | OpenAI Codex | Gereksinime bağlı test senaryosu | Sıralı işlemler, beklenen sonuçlar ve senaryo kopyalama eklendi. | PostgreSQL üzerinde 17 test geçti. Eksik adım, başka gereksinime ait kopya ve arşive yazma kontrolleri doğrulandı. |
| 2026-12-12 | OpenAI Codex | Sprint planlaması | Projeye sprint oluşturma, gereksinim ekleyip çıkarma ve durum güncelleme eklendi. | Yerel PostgreSQL üzerinde 19 test geçti. Testler başka projeden seçim, eşzamanlı düzenleme ve arşivdeki gereksinimlerle çalışma durumlarını da kapsadı. |
| 2026-12-12 | OpenAI Codex | Manuel test sonuçları | Adım sonuçları, tarihli çalıştırma geçmişi, gereksinim ve sprint bazında sonuç hesaplama eklendi. | Yerel PostgreSQL üzerinde 21 test geçti. Başarı, hata, eksik adım, tekrar gönderim ve sprintler arası sonuç ayrımı kontrol edildi. |
| 2026-12-12 | ChatGPT | Yerel testlerin doğrulanması | Mevcut test kodları ve PostgreSQL bağlantısı incelendi. Ayrı geliştirme branch'i oluşturuldu ve otomatik testler yeniden çalıştırıldı. | 21 testin tamamı 11.93 saniyede başarıyla geçti. Başarısız veya atlanan test bulunmadı. |
| 2026-12-12 | ChatGPT | Docker altyapısı | Gunicorn, multi-stage Dockerfile ve .dockerignore eklendi. Python image sürümü sabitlendi ve non-root kullanıcı tanımlandı. | Docker build 32.6 saniyede başarıyla tamamlandı. Container healthy durumuna ulaştı ve UID 65532 doğrulandı. |
| 2026-12-12 | ChatGPT | Health ve veritabanı bağlantı testleri | Docker container yerel PostgreSQL ağına bağlandı. Health, readiness ve web arayüzü kontrolleri yapıldı. | Veritabanı tanımlanmadan readyz beklenen şekilde 503 döndü. Bağlantı sağlandıktan sonra healthz ve readyz 200 döndü. Mevcut proje kayıtlarının web arayüzünde görüntülendiği doğrulandı. |
| 2026-12-12 | ChatGPT | GitHub Actions CI/CD | PostgreSQL test servisi, pytest, pip check, pip-audit ve Docker build aşamalarını içeren CI workflow hazırlandı. | ci.yml dosyasının konumuyla ilgili hata terminal komutlarıyla giderildi. Çalıştırma sonucu sonraki satırda kayıtlı. |
| 2026-12-12 | OpenAI Codex | PR #1 için CI doğrulaması | `21a7575` commit’i için GitHub Actions sonucunu ve yerel PostgreSQL testlerini kontrol ettim. | Yerelde 21 test geçti. GitHub’da testler, bağımlılık tutarlılığı kontrolü, pip-audit taraması ve Docker imajının derlenmesi başarılı. [CENG413 CI #2](https://github.com/emirkahyaogluu/ceng413-term-project/actions/runs/48982700681) |
| 2026-12-12 | OpenAI Codex | Sprintten test sonucu girişi | Test senaryosu ve sonuç formu bağlantıları başlangıçtaki sprint seçimini taşıyor. Kullanıcı kayıt sırasında seçimini değiştirebiliyor. | İki aktif sprintte seçim, sonucun doğru sprinte yazılması ve doğrudan giriş davranışı geçici PostgreSQL şemalarında doğrulandı. 24 test geçti. |
| 2026-12-13 | OpenAI Codex | Sprint seçimini koruma | Sprint planı, senaryo listesi, oluşturma ve kopyalama formları ile sonuç ekranı arasında seçim bağlantılarla taşındı. Kayıt sonrası seçilen sprint veya açıkça seçilen sprint dışı seçenek korunuyor. Dört regresyon testi eklendi. | Belirsiz seçimlerde otomatik sprint dışı kayıt, geçersiz üyelik ve aynı formun farklı sprintle tekrar gönderilmesi engellendi. İlk çalıştırmada yerel PostgreSQL bağlantısı kurulamadı. Yerel erişimle tekrar çalıştırıldığında 25 testin tamamı 24,47 saniyede geçti. |
| 2026-12-13 | OpenAI Codex | Sprint bazında otomatik durum ve test geçmişi | Gereksinim, senaryo ve geçmiş ekranlarına genel, sprint ve sprint dışı kapsam seçimi eklendi. Sprint planı ile senaryolar aynı son sonuç sorgusunu kullanıyor. Genel görünüm her senaryonun tüm kayıtlardaki son sonucunu kullanmaya devam ediyor. | Senaryo listesi ve geçmiş seçili sprint dışındaki kayıtları da gösteriyordu. Altı birim testi ve üç PostgreSQL regresyon testi eklendi. Farklı sprintlerdeki başarıların tek bir sprinti doğrulamadığı, başarısızlık önceliği, eksik sonuçlar, tekrar çalıştırma ve kapsamın korunması kontrol edildi. Yerel testlerin 34/34’ü 33,69 saniyede geçti. |
| 2026-12-13 | OpenAI Codex | Live Sprint Board | Sprint seçimi, doğrulanan gereksinim yüzdesi, üç durum sütunu, senaryo sonuçları ve sprinti koruyan bağlantılar eklendi. Pano, plan ve senaryo ekranları aynı hesaplamayı kullanıyor. Elle ve 30 saniyede bir otomatik yenileme destekleniyor. | Dört yeni PostgreSQL testiyle birlikte 38/38 test 27,94 saniyede geçti. Chrome’da örnek verilerle 1340, 390 ve 320 piksel genişlikler kontrol edildi. Dar ekranda yüzde metninin bölünmesi düzeltildi. Örnek sunucu yanıtıyla otomatik yenilemenin durdurulması ve yeniden açılması doğrulandı. |
| 2026-12-13 | OpenAI Codex | Tamamlanan sprintlerin geçmişini koruma | Sprint kapanırken gereksinim adı, kabul kriteri, epic adı, senaryolar ve son sonuçlar aynı veritabanı işlemi içinde saklanıyor. Tamamlanan plan ve sonuçlar salt okunur. Mevcut test geçmişi korunuyor. | Yeni senaryoların eski sonuçları değiştirmesi önlendi. Dört yeni regresyon testiyle 42/42 test 83,69 saniyede geçti. Eski sprintler için init-db ilk çalıştırmada mevcut veriyi saklıyor, sonraki çalıştırmalarda üzerine yazmıyor. Yerel veritabanında aktarılacak tamamlanmış sprint gereksinimi yoktu. |

## 13 Aralık 2026 · PR incelemesi

OpenAI Codex ile daha önce gönderilen bir formdaki değişikliklerin korunması, sprint ve gereksinim durumlarının beş saniyede bir güncellenmesi ve hazır olma kontrolünde imza anahtarı ile tablo erişiminin doğrulanması eklendi. PostgreSQL ile 28 test geçti. Node.js ortamında örnek sayfa verileriyle durum güncellemesi, kullanıcı seçimlerinin korunması ve bağlantı kesintisi sonrası yeniden deneme kontrol edildi.

## 13 Aralık 2026 · Yerel entegrasyon

OpenAI Codex ile `integration/project-tracker-emir` üzerinde `c3692ca` ve `016393f` sürümleri birleştirildi. Git’in bildirdiği 10 dosya çakışması çözüldü. Otomatik birleşen `tracker/sprints.py` dosyasında canlı sorgular ve sprint kapanışı birlikte kontrol edildi.

- Arif’in tekrar gönderim kontrolü, Emir’in seçili sprint geçmişi ve tamamlanma kilidiyle birleştirildi. Eski bir formda değiştirilen seçimler korunuyor. Yeniden gönderimde hedef sprintin hâlâ yazılabilir olduğu kontrol ediliyor.
- Gereksinim ve sprint planındaki 5 saniyelik durum sorguları ile 30 saniyelik pano yenilemesi aynı sprint verisini kullanıyor. Chrome’da örnek yanıtlarla iki betik aynı sayfada sınandığında bildirim değişkenleri çakıştı. Pano değişkeni yeniden adlandırıldı. Yenileme, duraklatma, seçimleri koruma ve bağlantı hatasından sonra toparlanma kontrolleri geçti.
- Dockerfile’daki güvenlik güncellemeleri ve otomatik `init-db` başlangıcı korundu. `/readyz` kontrolüne `sprint_snapshots` eklendi. Geçici PostgreSQL şemasında eski kurulumdan geçiş, eksik tablo durumunda 503, kurulum sonrası 200 ve tekrarlanan kurulumda geçmişin korunması doğrulandı.
- İki sürümün 49 benzersiz testine üç entegrasyon testi eklendi. Canlı durum etiketlerini kontrol eden HTML doğrulamaları yeni niteliklere uyarlandı. Yerel pytest çalıştırmalarında 52 testin tamamı geçti. Son çalıştırma 56,15 saniye sürdü. Bu aşamada imaj derlenmedi, yayın yapılmadı ve canlı veritabanına erişilmedi.

## İlk PR sürümünün doğrulama sonuçları (`21a7575`)

- Python sürümü: 3.14.6
- Yerel PostgreSQL sürümü: 16.15
- Otomatik test sayısı: 21
- Başarılı test sayısı: 21
- Başarısız test sayısı: 0
- Atlanan test sayısı: 0
- Test süresi: 11.93 saniye
- Docker build: Başarılı
- Docker build süresi: 32.6 saniye
- Non-root kullanıcı: UID 65532
- Health check: 200 OK
- Readiness check: 200 OK
- Yerel PostgreSQL bağlantısı: Başarılı
- Docker üzerinden web arayüzü: Başarılı
- GitHub Actions çalıştırması #2 başarılı (PR #1, `21a7575`).
- VibeHub deployment: Henüz tamamlanmadı

## Genel Değerlendirme

Bu kayıt, uygulamanın geliştirilmesini, yerel testlerini, Docker altyapısını ve GitHub Actions kontrollerini kapsar.

Yapay zekâ tarafından önerilen kodlar yerel ortamda çalıştırılmış ve ilgili test sonuçları kontrol edilmiştir. Ekip incelemesi ve VibeHub’a yayınlama sonraki adımlardır.
