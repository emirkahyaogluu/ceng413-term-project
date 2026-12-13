# TrackFlow · Yapay zekâ kullanım günlüğü

Bu günlükte OpenAI Codex ve ChatGPT ile yapılan işler, değişiklikler, hatalar ve doğrulama sonuçları yer alır. Her sonuç, kaydın yazıldığı geliştirme aşamasına aittir. Güncel durum [README’deki doğrulama tablosunda](README.md#doğrulama-sonuçları) özetlenir.

Ekip, üretilen kodu inceleyip seçilen bir dosyadaki işleyişi açıklayabilmelidir. AI katkıları da aynı test ve güvenlik kontrollerinden geçmelidir. Gizli değerler sohbete, günlüğe veya Git'e yazılmamalıdır.

## 12–13 Aralık 2026 · İlk geliştirmeler ve ayrı dallardaki çalışmalar

| Tarih | Araç | Görev | Yapılan değişiklik / kontrol | Gözlenen hata ve düzeltme |
| --- | --- | --- | --- | --- |
| 2026-12-12 | OpenAI Codex | Mevcut projeyi bulma ve ilk Flask iskeletini hazırlama | Proje deposu bulundu ve TermProject.pptx gereksinimleri okundu. Flask başlangıcı, sağlık kontrolleri, PostgreSQL ortam ayarı, pytest altyapısı ve çalıştırma belgeleri hazırlandı. | İlk klasörün proje deposu olduğu varsayıldı. Klasör boş çıkınca masaüstündeki doğru depo bulundu. Sunum metni çıkarılırken oluşan CP1254 kodlama hatası UTF-8 kullanılarak giderildi. |
| 2026-12-12 | OpenAI Codex | Proje ve epic kayıtları | PostgreSQL tabloları, yerel Compose ayarları, listeleme, oluşturma, düzenleme, öncelik ve arşiv formları eklendi. | İlk test çalışmasında kısıtlı ortam Docker ağına ulaşamadı. Yerel ağ erişimiyle gerçek PostgreSQL 16.15 üzerinde çalıştırılan 13 test geçti. |
| 2026-12-12 | OpenAI Codex | Epic altında işlevsel gereksinim ve kabul kriteri | PostgreSQL tablosu, oluşturma ve düzenleme formu, epic bazında listeleme ve metin araması eklendi. | Ayrı test şemalarında oturumlar arası kalıcılık, yanlış epic üzerinden düzenleme ve arşivde yazma kontrolleri dahil 15 test geçti. |
| 2026-12-12 | OpenAI Codex | Gereksinime bağlı test senaryosu | Sıralı işlemler, beklenen sonuçlar ve senaryo kopyalama eklendi. | PostgreSQL üzerinde 17 test geçti. Eksik adım, başka gereksinime ait kopya ve arşive yazma kontrolleri doğrulandı. |
| 2026-12-12 | OpenAI Codex | Sprint planlaması | Projeye sprint oluşturma, gereksinim ekleyip çıkarma ve durum güncelleme eklendi. | Yerel PostgreSQL üzerinde 19 test geçti. Testler başka projeden seçim, eşzamanlı düzenleme ve arşivdeki gereksinimlerle çalışma durumlarını da kapsadı. |
| 2026-12-12 | OpenAI Codex | Manuel test sonuçları | Adım sonuçları, tarihli çalıştırma geçmişi, gereksinim ve sprint bazında sonuç hesaplama eklendi. | Yerel PostgreSQL üzerinde 21 test geçti. Başarı, hata, eksik adım, tekrar gönderim ve sprintler arası sonuç ayrımı kontrol edildi. |
| 2026-12-12 | ChatGPT | Yerel testlerin doğrulanması | Mevcut test kodları ve PostgreSQL bağlantısı incelendi. Ayrı geliştirme branch'i oluşturuldu ve otomatik testler yeniden çalıştırıldı. | 21 testin tamamı 11.93 saniyede başarıyla geçti. Başarısız veya atlanan test bulunmadı. |
| 2026-12-12 | ChatGPT | Docker altyapısı | Gunicorn, multi-stage Dockerfile ve .dockerignore eklendi. Python image sürümü sabitlendi ve non-root kullanıcı tanımlandı. | Docker build 32.6 saniyede başarıyla tamamlandı. Container healthy durumuna ulaştı ve UID 65532 doğrulandı. |
| 2026-12-12 | ChatGPT | Health ve veritabanı bağlantı testleri | Docker container yerel PostgreSQL ağına bağlandı. Health, readiness ve web arayüzü kontrolleri yapıldı. | Veritabanı tanımlanmadan readyz beklenen şekilde 503 döndü. Bağlantı sağlandıktan sonra healthz ve readyz 200 döndü. Mevcut proje kayıtlarının web arayüzünde görüntülendiği doğrulandı. |
| 2026-12-12 | ChatGPT | GitHub Actions CI | PostgreSQL test servisi, pytest, pip check, pip-audit ve Docker build aşamalarını içeren CI workflow hazırlandı. | ci.yml dosyasının konumuyla ilgili hata terminal komutlarıyla giderildi. Çalıştırma sonucu sonraki satırda kayıtlı. |
| 2026-12-12 | OpenAI Codex | PR #1 için CI doğrulaması | `21a7575` commit’i için GitHub Actions sonucunu ve yerel PostgreSQL testlerini kontrol ettim. | Yerelde 21 test geçti. GitHub’da testler, bağımlılık tutarlılığı kontrolü, pip-audit taraması ve Docker imajının derlenmesi başarılı. [CENG413 CI #2](https://github.com/emirkahyaogluu/ceng413-term-project/actions/runs/48982700681) |
| 2026-12-12 | OpenAI Codex | Sprintten test sonucu girişi | Test senaryosu ve sonuç formu bağlantıları başlangıçtaki sprint seçimini taşıyor. Kullanıcı kayıt sırasında seçimini değiştirebiliyor. | İki aktif sprintte seçim, sonucun doğru sprinte yazılması ve doğrudan giriş davranışı geçici PostgreSQL şemalarında doğrulandı. 24 test geçti. |
| 2026-12-13 | OpenAI Codex | Sprint seçimini koruma | Sprint planı, senaryo listesi, oluşturma ve kopyalama formları ile sonuç ekranı arasında seçim bağlantılarla taşındı. Kayıt sonrası seçilen sprint veya açıkça seçilen sprint dışı seçenek korunuyor. Dört regresyon testi eklendi. | Belirsiz seçimlerde otomatik sprint dışı kayıt, geçersiz üyelik ve aynı formun farklı sprintle tekrar gönderilmesi engellendi. İlk çalıştırmada yerel PostgreSQL bağlantısı kurulamadı. Yerel erişimle tekrar çalıştırıldığında 25 testin tamamı 24,47 saniyede geçti. |
| 2026-12-13 | OpenAI Codex | Sprint bazında otomatik durum ve test geçmişi | Gereksinim, senaryo ve geçmiş ekranlarına genel, sprint ve sprint dışı kapsam seçimi eklendi. Sprint planı ile senaryolar aynı son sonuç sorgusunu kullanıyor. Genel görünüm her senaryonun tüm kayıtlardaki son sonucunu kullanmaya devam ediyor. | Senaryo listesi ve geçmiş seçili sprint dışındaki kayıtları da gösteriyordu. Altı birim testi ve üç PostgreSQL regresyon testi eklendi. Farklı sprintlerdeki başarıların tek bir sprinti doğrulamadığı, başarısızlık önceliği, eksik sonuçlar, tekrar çalıştırma ve kapsamın korunması kontrol edildi. Yerel testlerin 34/34’ü 33,69 saniyede geçti. |
| 2026-12-13 | OpenAI Codex | Live Sprint Board | Sprint seçimi, doğrulanan gereksinim yüzdesi, üç durum sütunu, senaryo sonuçları ve sprinti koruyan bağlantılar eklendi. Pano, plan ve senaryo ekranları aynı hesaplamayı kullanıyor. İlk sürümde elle yenileme ve 30 saniyelik otomatik yenileme eklendi. | Dört yeni PostgreSQL testiyle birlikte 38/38 test 27,94 saniyede geçti. Chrome’da örnek verilerle 1340, 390 ve 320 piksel genişlikler kontrol edildi. Dar ekranda yüzde metninin bölünmesi düzeltildi. Örnek sunucu yanıtıyla otomatik yenilemenin durdurulması ve yeniden açılması doğrulandı. |
| 2026-12-13 | OpenAI Codex | Tamamlanan sprintlerin geçmişini koruma | Sprint kapanırken gereksinim adı, kabul kriteri, epic adı, senaryolar ve son sonuçlar aynı veritabanı işlemi içinde saklanıyor. Tamamlanan plan ve sonuçlar salt okunur. Mevcut test geçmişi korunuyor. | Yeni senaryoların eski sonuçları değiştirmesi önlendi. Dört yeni regresyon testiyle 42/42 test 83,69 saniyede geçti. Eski sprintler için init-db ilk çalıştırmada mevcut veriyi saklıyor, sonraki çalıştırmalarda üzerine yazmıyor. Yerel veritabanında aktarılacak tamamlanmış sprint gereksinimi yoktu. |

## 13 Aralık 2026 · PR incelemesi

OpenAI Codex ile daha önce gönderilen bir formdaki değişikliklerin korunması, sprint ve gereksinim durumlarının beş saniyede bir güncellenmesi ve hazır olma kontrolünde imza anahtarı ile tablo erişiminin doğrulanması eklendi. PostgreSQL ile 28 test geçti. Node.js ortamında örnek sayfa verileriyle durum güncellemesi, kullanıcı seçimlerinin korunması ve bağlantı kesintisi sonrası yeniden deneme kontrol edildi.

## 13 Aralık 2026 · Yerel entegrasyon

OpenAI Codex ile `integration/project-tracker-emir` üzerinde `c3692ca` ve `016393f` sürümleri birleştirildi. Bu yerel birleşimin commit kimliği `5d251d5` oldu. Git’in bildirdiği 10 dosya çakışması çözüldü. Otomatik birleşen `tracker/sprints.py` dosyasında canlı sorgular ve sprint kapanışı birlikte kontrol edildi.

- Arif’in tekrar gönderim kontrolü, Emir’in seçili sprint geçmişi ve tamamlanma kilidiyle birleştirildi. Eski bir formda değiştirilen seçimler korunuyor. Yeniden gönderimde hedef sprintin hâlâ yazılabilir olduğu kontrol ediliyor.
- Gereksinim ve sprint planındaki 5 saniyelik durum sorguları ile 30 saniyelik pano yenilemesi aynı sprint verisini kullanıyordu. Chrome’da örnek yanıtlarla iki betik aynı sayfada sınandığında bildirim değişkenleri çakıştı. Pano değişkeni yeniden adlandırıldı. Yenileme, duraklatma, seçimleri koruma ve bağlantı hatasından sonra toparlanma kontrolleri geçti.
- Dockerfile’daki güvenlik güncellemeleri ve otomatik `init-db` başlangıcı korundu. `/readyz` kontrolüne `sprint_snapshots` eklendi. Geçici PostgreSQL şemasında eski kurulumdan geçiş, eksik tablo durumunda 503, kurulum sonrası 200 ve tekrarlanan kurulumda geçmişin korunması doğrulandı.
- İki sürümün 49 benzersiz testine üç entegrasyon testi eklendi. Canlı durum etiketlerini kontrol eden HTML doğrulamaları yeni niteliklere uyarlandı. Yerel pytest çalıştırmalarında 52 testin tamamı geçti. Son çalıştırma 56,15 saniye sürdü. Bu aşamada imaj derlenmedi, yayın yapılmadı ve canlı veritabanına erişilmedi.

## 13 Aralık 2026 · Dashboard ve gelişmiş istatistikler

OpenAI Codex ile proje ve sprint panosundan erişilen Dashboard ekranı eklendi. Doğrulama, test kapsamı, sonuçlanan senaryolar ve başarı oranı kartları, gereksinim ve senaryo dağılımları, yedi günlük çalıştırma grafiği ve sprint ilerleme çubukları hazırlandı. Başarısız ve senaryosuz gereksinimlerden ilgili testlere geçiş sağlandı.

Merkezi hesaplama birden çok sprinti tek sorguda değerlendirecek şekilde düzenlendi. Tamamlanan sprintlerde kapanış kayıtları kullanılıyor. Genel görünümde aynı gereksinim bir kez sayılıyor. Çalıştırma grafiğinde tekrarlar korunuyor.

Bir birim testi ve dört PostgreSQL testi eklendi. Kapsam ayrımı, boş veri, proje izolasyonu, kapanış geçmişi, tekrarlar ve Türkiye saatine göre gün sınırları kontrol edildi. Yerel geçici şemalarda 57 testin tamamı 71,47 saniyede geçti. Chrome’da örnek verilerle 1340, 390 ve 320 piksel genişlikler incelendi. Mobil görünümlerde yatay taşma gözlenmedi.

## 13 Aralık 2026 · Test senaryosu düzenleme ve arşivleme

OpenAI Codex ile mevcut senaryo formuna düzenleme ve ayrı onay gerektiren arşivleme işlemleri eklendi. Senaryo adı veya adımlar değiştiğinde TC numarası korunarak yeni sürüm oluşturuluyor. Değişiklik yoksa son sonuç korunuyor. Eski sürüme ait formlar ve arşivlenmiş senaryolara yazma girişimleri reddediliyor.

Geçmiş çalıştırmalarda özgün ad, adımlar ve beklenen sonuçlar gösteriliyor. Genel ve açık sprint hesaplamaları aktif senaryoların güncel sürümünü kullanıyor. Live Sprint Board ve Dashboard tamamlanan sprintlerde kapanış sürümünü kullanmaya devam ediyor. Arşivleme geçmiş çalıştırmaları silmiyor.

`init-db` eski kayıtları sürüm 1 ile uyumlu hale getiriyor. `/readyz` yeni sütunları da denetliyor. Altı regresyon testiyle düzenleme, sprint dışı geçmiş, arşivleme, iki farklı sprintin kapanış kayıtları, eski form ve kapsam kontrolleri ile tekrarlanabilir şema geçişi sınandı. İlk çalıştırmada seçim alanını da sayan test düzeltildi. Son çalıştırmada yerel PostgreSQL'in geçici şemalarında 63 testin tamamı 73,75 saniyede geçti.

## 13 Aralık 2026 · Gereksinim değişikliği sonrası yeniden test

OpenAI Codex ile gereksinim adını veya kabul kriterini değiştiren kayıt işlemi, ilgili aktif senaryoların sürümünü de aynı veritabanı işlemi içinde artıracak şekilde güncellendi. Güncel adımlar yeni sürüme kopyalanıyor. Önceki sonuçlar geçmişte kalıyor. Mevcut sürüm kontrolü eski sonuç formlarının kaydedilmesini engelliyor. Düzenleme formuna yeniden test uyarısı eklendi. Bu görev için ek şema değişikliği gerekmedi.

Ad ve kriter değişiklikleri ayrı ayrı sınandı. Değişmeyen ve geçersiz formlar, çok adımlı senaryolar, arşivdeki kayıtlar, başka gereksinimler ve kapsamlar arası sonuç ayrımı kontrol edildi. Dört regresyon testi eklendi. Üç mevcut test güncel sürümle sonuç girişi ve açık sprintin yeniden test beklemesi kuralına uyarlandı. Tamamlanan sprintlerin kapanış bilgilerini koruyan kontroller dahil 67 testin tamamı yerel PostgreSQL'in geçici şemalarında 131,48 saniyede geçti.

## 13 Aralık 2026 · Arayüz ve mobil navigasyon

OpenAI Codex ile koyu lacivert yan menü, mobil menü, sayfa yolu ve ortak SVG ikonlar eklendi. Projelerde adla arama, kart ve liste görünümleri hazırlandı. Kartlardaki ilerleme tamamlanan sprint sayısını toplam sprint sayısına göre gösteriyor. Dashboard ve Live Sprint Board içindeki ilerleme ise gereksinim doğrulama oranını kullanmaya devam ediyor.

Epic ve sprint tabloları küçük ekranlarda satır içeriğini alt alta gösteriyor. Formlar, durum etiketleri, grafikler ve pano sütunları aynı renk ve tipografi düzenine taşındı. Canlı durum yenilemesi etiket rengini de güncelliyor.

Yerel PostgreSQL'in geçici şemalarında mevcut 67 testin tamamı 105,12 saniyede geçti. Gerçek Flask uygulaması örnek verilerle yalnızca yerelde çalıştırıldı. Chrome'da 320, 390, 1024 ve 1440 piksel genişliklerde incelenen sayfalarda yatay taşma görülmedi. Proje arama, listeye geçiş, mobil menü ve manuel pano yenileme sınandı. Son mobil CSS düzenlemelerinden sonra 320 ve 390 pikselde ilgili ekranlar tekrar kontrol edildi. 13 ekran görüntüsü proje dışında saklandı. Önizleme kapatıldı ve geçici şema kaldırıldı.

## 13 Aralık 2026 · Giriş sistemi (marka değişikliğinden önce)

OpenAI Codex ile o zamanki adı Tracker olan uygulama için masaüstü ve mobil giriş ekranı, şifreyi gösterme seçeneği, menüde kullanıcı adı ve rol bilgisi ile çıkış düğmesi eklendi. Yönetici ve kullanıcı hesapları sunucu tarafında `create-user` komutuyla açılıyor. Hazır şifre veya herkese açık kayıt yolu eklenmedi. Proje oluşturma, proje bilgilerini düzenleme ve proje, epic veya senaryo arşivleme işlemleri yöneticilere ayrıldı. Mevcut projelerde epic, gereksinim, sprint ve test çalışmaları iki role de açık.

Parolalar rastgele salt ve PBKDF2-HMAC-SHA256 ile saklanıyor. Sekiz saatlik oturumların kimlik özetleri, kullanıcı rolleri ve giriş sınırları PostgreSQL'de tutuluyor. Başarılı girişte oturum ve CSRF değeri yenileniyor. Çıkış sunucudaki oturumu geçersiz kılıyor. Giriş, çıkış ve proje formları CSRF kontrolünden geçiyor. Proje ekranları ve canlı durum sorguları kimlik doğrulaması gerektiriyor.

Mevcut testlerde proje oturumları gerçek giriş formuyla açıldı. Dokuz yeni test anonim erişimi, komut satırından hesap açmayı, parola saklamayı, rol kısıtlarını, oturum süresini, çıkış ve CSRF kontrollerini, güvenli geri dönüşü, giriş sınırlarını ve readiness davranışını kapsıyor. Yerel PostgreSQL'in geçici şemalarında 67 mevcut ve 9 yeni testin tamamı 205,98 saniyede geçti.

Chrome'da 320, 390, 800 ve 1440 piksel genişliklerde yönlendirme, form düzeni ve şifre görünürlüğü sınandı. Yerel önizleme kopyasında mevcut proje ve test kayıtlarının sayıları korundu. Hesap oluşturulmadan `/healthz` ve `/readyz` HTTP 200, korumalı proje listesi HTTP 303 döndürdü. Canlı ortama işlem yapılmadı.

## 13 Aralık 2026 · TrackFlow marka güncellemesi

OpenAI Codex ile giriş ekranı, sol menü, tarayıcı sekme başlıkları, komut satırı bildirimleri ve README dosyası TrackFlow adına uyarlandı. “Requirements · Sprints · Tests” alt başlığı eklendi. Lacivert ve mor palet korundu. Bu aşamada TF simgesi hem marka adının yanında hem de favicon olarak kullanıldı.

Teknik paket adları, JSON servis adı, veritabanı şeması ve bağlantı ayarları korundu. Chrome’da yerel giriş ekranı 320, 390, 800 ve 1440 piksel genişlikte, örnek verilerle oluşturulan sol menü 320, 390 ve 1280 piksel genişlikte incelendi. Alt başlığın masaüstünde iki satıra bölünmesi giderildi. Mevcut 76 test geçici yerel PostgreSQL şemalarında 209,54 saniyede geçti.

## 13 Aralık 2026 · Giriş ekranı ve menüde marka adı

OpenAI Codex ile giriş ekranı ve sol menüde TrackFlow yazısının yanındaki TF simgesi kaldırıldı. Ortak marka şablonunda ad ve “Requirements · Sprints · Tests” alt başlığı korundu. Hizalama ve boşluklar düzenlendi. Tarayıcı sekmesinde SVG favicon kullanılmaya devam ediyor. Teknik paket adı `tracker` olarak kaldı.

## 13 Aralık 2026 · Ders gereksinimlerinin denetimi

OpenAI Codex ile TermProject.pptx, dersin GitHub yönergeleri ve CENG413 VibeHub ders transkripti kaynak kod, testler ve belgelerle karşılaştırıldı. Panonun 30 saniyelik yenileme süresi ile gereksinim ve sprint planındaki 5 saniyelik sorgular arasındaki fark belirlendi. Önceki CI ve yayın kayıtlarının güncel entegrasyon için yeterli kanıt sağlamadığı kaydedildi. Bu incelemede kod değiştirilmedi ve canlı ortama erişilmedi.

## 13 Aralık 2026 · Live Sprint Board yenileme süresi

OpenAI Codex ile görünür panonun otomatik yenileme aralığı 30 saniyeden 5 saniyeye indirildi. Pano etiketi ve README güncellendi. Yerel PostgreSQL üzerinde `tests/test_projects.py` içinden `-k "board or live_status"` ile seçilen 12 testin tamamı 35,94 saniyede geçti. Aynı dosyadaki diğer 38 test seçimin dışında kaldı.

Yerel uygulamada iki Chrome sekmesiyle deneme yapıldı. İlk sekmeden Sprint 1 için önce başarısız, ardından başarılı test sonucu kaydedildi. İkinci sekmede sırasıyla pano, gereksinim listesi ve sprint planı kontrol edildi. Her üç ekranda da durum elle yenilemeden “Başarısız” ve ardından “Doğrulandı” oldu. Pano ilerlemesi %0’dan %100’e çıktı. İki pano sorgusu arasında 4,999 saniye ölçüldü. Sprint 2 “Test bekliyor” durumunda ve %0’da kaldı. Geçici PostgreSQL test şeması deneme sonunda kaldırıldı.

## 13 Aralık 2026 · README ve AI günlüğünün güncellenmesi

**Araç ve görev.** OpenAI Codex ile yerel `integration/project-tracker-emir` dalındaki TrackFlow sürümünün kurulum, kullanıcı yönetimi ve doğrulama kayıtları gözden geçirildi.

**Değişiklikler.** README başlığından TF simgesi kaldırıldı. Windows ve macOS/Linux kurulum adımları, ilk yönetici hesabı, roller, test kapsamları ve VibeHub geçiş kontrolleri açıklandı. Eski GitHub Actions çalıştırması ve ekip tarafından bildirilen yayın ayrı kaydedildi. AI günlüğüne marka düzenlemesi ve ders gereksinimlerinin denetimi eklendi.

**Hata ve düzeltme.** Önceki metin, ilk PR'ın başarılı GitHub Actions sonucunu güncel çalışmalarla birlikte veriyor ve günlüğün sonunda yayını sürüm belirtmeden bekliyor gösteriyordu. Sonuçlar ilgili commit veya sürümle eşleştirildi. Pano değişikliğinden sonra geçen 12 test, 76 testlik grubun bir alt kümesi olarak belirtildi.

**Kontrol.** `init-db --help` ve `create-user --help` ile Flask komutları ve rol seçenekleri kontrol edildi. `pytest --collect-only` 76 test buldu. Bu belge çalışmasında testler yeniden çalıştırılmadı. Kurulum, imaj derleme ve dağıtım yapılmadı.

## Sürümlere göre doğrulama kayıtları

| Sürüm | Kayıt |
| --- | --- |
| İlk PR · `21a7575` | 12 Aralık'ta yerel 21/21 test 11,93 saniyede geçti. Docker imajı 32,6 saniyede derlendi. UID 65532, PostgreSQL bağlantısı ve web arayüzü kontrol edildi. Yerel `/healthz` ve `/readyz` HTTP 200 döndürdü. [GitHub Actions #2](https://github.com/emirkahyaogluu/ceng413-term-project/actions/runs/48982700681) başarılıydı. O tarihte VibeHub yayını bekliyordu. |
| Önceki VibeHub sürümü · `20261213.3` | Ekip `feature/project-tracker` çalışmaları kapsamında bu sürümün yayımlandığını bildirdi. Bu kaydın canlı ortamda bağımsız doğrulaması yapılmadı. |
| TrackFlow · `5d251d5` sonrası yerel değişiklikler | Marka güncellemesinde 76/76 test geçti. Sonraki pano değişikliğinde 12/12 seçili test ve iki sekmeli Chrome kontrolü geçti. Bu aşamadan sonraki yerel doğrulama aşağıda kayıtlıdır. |

## 13 Aralık 2026 · Docker taban imajının güvenlik karşılaştırması

OpenAI Codex ile yedek dalındaki `3348a96` içeriği entegrasyon çalışma dizinine aktarıldı. 57 dosyanın eşleşmesi kontrol edildi. Aynı Python 3.14.11 ve Trivy 0.77.0 güvenlik veritabanıyla Bookworm'da 243 paket bulgusu (2 kritik, 13 yüksek), Trixie'de 190 (0 kritik, 47 yüksek) görüldü. Trixie yüksek bulguları artırdığı için Alpine 3.25 de denendi. Her iki Docker aşamasında Alpine seçildi. Paket güncellemesi ve kullanıcı oluşturma komutları uyarlandı.

Son imajın açık ve gizli bilgi taramalarında eşleşme çıkmadı. Trivy'nin destek takviminde Alpine 3.25 görünmediği için Alpine güvenlik kayıtlarıyla ayrıca 199 sürüm karşılaştırması yapıldı. Düzeltme sürümünün altında kalan paket saptanmadı. Güvenlik istisnası eklenmedi.

İzole PostgreSQL 16.15 ile 76 test 213,92 saniyede geçti. İlk açılışta ve yeniden başlatmada 65532:65532 kullanıcı ve grup kimliği, giriş ekranı, health ve readiness için HTTP 200 doğrulandı. Dokuz tablodan 13 tabloya geçişte 19 örnek kayıt korundu. Yeniden başlatma sonrasında 13 tablonun içeriği aynı kaldı. CI ve VibeHub yayını bu yerel kontrole dahil değildi.

## 13 Aralık 2026 · İlk yönetici hesabı ve ekip devri

OpenAI Codex ile ilk yönetici kurulumunu `init-db` komutuna ekledik. Kurulum yalnızca ilgili gizli ortam değişkeni verildiğinde çalışır. Mevcut yönetici varsa veya kullanıcı adı alınmışsa işlem hesabı değiştirmeden sonlanır. Aynı anda başlayan servislerin aynı hesabı oluşturmaması için kontrol ve ekleme sırasında tabloyu kilitledik.

Üç yeni testle birlikte 79 yerel test geçti. GitHub Actions ve VibeHub kontrollerinden sonra `078b730` sürümünü yayımladık. Başlangıç kaydı hesap oluşturmayı, oturum açma sonrası proje ekranı da erişimi doğruladı. İlk kurulum ve sonraki yayın adımlarını README’ye ekledik.

## 13 Aralık 2026 · Alışveriş sepeti demosu ve teslim kontrolü

**Araç ve görev.** OpenAI Codex ile [ders sunumundaki](https://github.com/mehmet-kahraman/okan-uni-ceng413/tree/main/Term%20Project) beş zorunlu özellik grubunu `ce36b5f` sürümünün kodu ve testleriyle karşılaştırdık. Sunum FR-01–24 maddelerini grup düzeyinde özetlediği için her maddeyi ayrı ayrı doğrulanmış saymadık.

**Demo.** Codex üç gereksinim, kabul kriterleri ve iki adımlı senaryolar önerdi. Ekip kayıtları TrackFlow’a girdi. [Örnek sprintte](README.md#online-shopping-system) iki senaryo için sonuç kaydedildi, üçüncüsü beklemede bırakıldı. Ekran görüntülerinde panodaki üç durum ile Dashboard’daki %33 doğrulama, %100 kapsam ve %50 test başarısı birbiriyle uyumluydu.

**Hata ve düzeltme.** Önceki README güncellemesinde ilk yönetici kurulumunu eklerken yayın kontrol listesinde `init-db` komutunun hiç kullanıcı oluşturmadığını söyleyen eski maddeyi bırakmıştık. [Kurulum kodunu](tracker/db.py) ve [ilk yönetici testlerini](tests/test_initial_admin.py) inceleyerek bu maddeyi düzelttik. İlk yönetici ile ek kullanıcıların nasıl oluşturulduğunu ayrı ayrı açıkladık.

**Doğrulama.** Aynı sürümde daha önce 79 test geçti. Teslim kontrolünde ilk yönetici ve sonuç hesaplama testlerinden 10’unu yeniden çalıştırdık, tamamı geçti. Canlı ortamda `/healthz` ve `/readyz` HTTP 200 döndürdü. Oturumsuz `/projects/` isteği `/login` sayfasına yönlendi. Bu belge güncellemesinde uygulama kodu ve canlı kayıtlar değiştirilmedi.

## 14 Aralık 2026 · Türkçe ve İngilizce arayüz

**Araç ve görev.** OpenAI Codex ile giriş ekranına ve üst çubuğa TR/EN seçimi ekledik. Dil tercihi tarayıcı çerezinde tutuluyor. Sprint panosunun üç sütunu, kayıtlı kullanıcı metinleri ve veritabanı şeması korundu.

**Hata ve düzeltme.** İlk testte Türkçe durum etiketi sayfa kodunda fazladan görünüyordu. Canlı güncelleme için ek çeviri etiketlerini yalnızca İngilizce sayfalarda ürettik. İki yeni testte sorgu parametrelerini çok değerli yapıyı koruyarak karşılaştırdık.

**Doğrulama.** Yerel PostgreSQL ortamında 81 test geçti. Yeni testler dil tercihinin tarayıcıya özel olduğunu, giriş hedefinin, aramanın, sprint seçiminin, kullanıcı metinlerinin ve sonuçların korunduğunu denetliyor. JavaScript sözdizimi kontrol edildi. Pano yenilemesi, durum çevirisi ve kaydedilmemiş değişiklik uyarısı Node üzerinde taklit DOM ile denendi. Ayrı bir yerel test şemasındaki örnek verilerle tarayıcıda giriş ekranı, sprint panosu ve Dashboard iki dilde incelendi. Dil değişiminde sprint seçimi ve 1/3 doğrulama oranı korundu. İlk kontrolde masaüstünde sprint adının sonu seçim kutusunda kesildi. Kutunun genişliğini içeriğe göre ayarladık ve dar ekranlarda düğmeyi alt satıra aldık. 1440 ve 390 piksel genişlikte her iki dilde de “Sprint 1 - Shopping Cart Management · #1” tam göründü. Canlı ortama dağıtım yapılmadı.
