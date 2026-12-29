# Ticket RPA Demo

Talep yönetim ekranında iki işi otomatik yapan bir Robot Framework botu:

1. **Talep kapatma:** talebi üstüne alır, kapanış mesajını yazar ve kapatır.
2. **Talep yönlendirme:** talebin konusunu ve açıklamasını okur, doğru kişiye yönlendirir. Emin değilse talebi insana bırakır.

Depodaki bütün talepler, kişiler, prosedür belgeleri ve ekran uydurmadır. Hiçbir kurumun gerçek bilgisini içermez.

## Kurulum

64 bit Windows ve Python 3.11-3.15 gerekir. Paket sürümleri ve özetleri `requirements.txt` içinde kilitlidir, indirilen dosya farklıysa pip kurmaz.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Çalıştırma

Önce deneme ekranını aç, açık kalsın:

```powershell
python demo_app.py
```

Sonra ikinci bir terminalde:

```powershell
python -m robot -v TICKET_NUMBER:1010 close_ticket.robot
python -m robot -v TICKETS:1003-1012-1017-1030 route_tickets.robot
python -m robot -v LIMIT:30 route_tickets.robot
```

| Seçenek | Ne yapar? |
|---|---|
| `-v DRY_RUN:yes` | Kararı yazar ama hiçbir talebi yönlendirmez |
| `-v ROUTER:llm` | Kararı yerel modele verdirir (`keyword`, `llm`, `hybrid`) |
| `-v ADVICE:yes` | Yönlendirilen talep için belgelere dayalı teknik öneri yazar, model gerekir |
| `-v LIMIT:30` | Listenin başından kaç talebe bakılacağı |
| `-v TICKETS:1003-1012` | Sadece bu talepler |
| `-v DELAY:0s` | Adımlar arasındaki beklemeyi kaldırır |

## Yönlendirme nasıl karar veriyor?

Her kişinin `people.json` içinde bir kelime listesi var.

- En çok kelimesi tutan kişi seçilir.
- Hiç kelime tutmazsa talep insana kalır.
- Farklı kelimelerle eşitlik varsa talep insana kalır.
- Aynı kelimelerle eşitlik varsa o kişilerden biri rastgele seçilir.

Bot her talepte hangi kelimelerin tuttuğunu terminale yazar, kararı `decisions.csv` dosyasına kaydeder.

## Yerel model denemesi

`llm_router.py`, aynı kararı bilgisayarda çalışan bir modele sordurur. [Ollama](https://ollama.com) ve `gemma4:12b` modeli gerekir. Talep metni bilgisayardan çıkmaz.

```powershell
python -m robot -v ROUTER:llm -v TICKETS:1003-1012-1017-1030 route_tickets.robot
python -m robot -v ROUTER:hybrid -v LIMIT:30 route_tickets.robot
```

`hybrid` önce kelimelere bakar, karar çıkmazsa modele sorar.

## Belgelere dayalı teknik öneri (RAG)

`knowledge` klasöründe uydurma prosedür belgeleri var. `knowledge_search.py` talebe en yakın üç bölümü bulur, `advisor.py` bunları modele verir. Model sadece bu bölümlerden adım yazar ve her adımın yanında kaynağı görünür. Kaynağı olmayan adım atılır.

```powershell
python advisor.py "Bilgisayarım ağa bağlanmıyor, kablo takılı."
python advisor.py --compare "Bilgisayarım ağa bağlanmıyor, kablo takılı."
```

`--compare` modelin belgesiz cevabını da gösterir. Öneriler teknik kişiye yardım içindir, bot hiçbirini uygulamaz.

## Karşılaştırma

İki yönteme aynı 48 uydurma talep verildi. Doğru karar, talebi doğru kişiye göndermek ya da ne istendiği belli değilse insana bırakmaktır.

| Yöntem | Doğru | Karar veremeyip insana bırakılan | Yanlış kişi |
|---|---|---|---|
| Kelime eşleştirme | 27 | 19 | 2 |
| Yerel model (`gemma4:12b`) | 48 | 0 | 0 |
| Önce kelime, sonra model | 46 | 0 | 2 |

Örnek: "Masam taşındıktan sonra hiçbir sunucuya ulaşamıyorum" talebinde kelime yöntemi tanıdığı bir kelime bulamadı. Model ağ sorunu olduğunu anlayıp doğru kişiyi seçti.

Bütün talepler ve kararların nedenleri `demo_report.html` dosyasında. Depoyu indirip çift tıklayınca tarayıcıda açılır, internet gerekmez.

Bu sonuçlar uydurma taleplere aittir. Gerçek başarı, kime gittiği bilinen eski taleplerle ayrıca ölçülmelidir.

Denemeyi tekrarlamak ve raporu yeniden üretmek için:

```powershell
python compare.py keyword gemma
python report.py
```

Yeni rapor `comparison_report.html` dosyasına yazılır ve git'e eklenmez.

`hard_scenarios.json` daha zor 24 talep içerir: yazım hataları, olumsuz cümleler, uzun hikâyeler ve modeli kandırmaya çalışan metinler. Kelime yöntemi bunlarda 9 doğru, 9 insana bırakılan ve 6 yanlış sonuç verdi.

```powershell
python compare.py keyword gemma --scenarios hard_scenarios.json
```

## Gerçek ortama geçiş

`local` klasörü git'e eklenmez. Gerçek bilgiler sadece orada durur:

- `local/people.json`: gerçek kişi listesi. Varsa depodaki uydurma liste yerine bu kullanılır.
- `local/knowledge/`: gerçek belgeler.
- `local/company_screen.resource`: gerçek ekranın alan adresleri. `demo_screen.resource` kopyalanıp adresler değiştirilir, `-v SCREEN:local/company_screen` ile seçilir.

İlk denemeler `-v DRY_RUN:yes` ile yapılmalı. `log.html`, `output.xml`, `decisions.csv` ve `comparison.csv` talep bilgisi içerir, paylaşılmamalıdır.

## Testler

```powershell
python -m unittest
```

## Dosyalar

| Dosya | Görevi |
|---|---|
| `demo_app.py`, `sample_tickets.json` | Deneme amaçlı talep ekranı ve talepleri |
| `close_ticket.robot` | Talep kapatma botu |
| `route_tickets.robot` | Yönlendirme botu |
| `ticket_app.resource` | İki botun ortak ekran adımları |
| `demo_screen.resource` | Deneme ekranındaki alanların adresleri |
| `people.json` | Kişiler, sorumlulukları ve kelimeleri |
| `keyword_router.py` | Kelime eşleştirme |
| `llm_router.py`, `hybrid_router.py` | Yerel modelle yönlendirme |
| `local_model.py` | Ollama ile konuşan kısım |
| `knowledge/`, `knowledge_search.py`, `advisor.py` | Belgeler, belge arama ve teknik öneri |
| `decision_log.py` | Kararları kaydeder |
| `compare.py`, `scenarios.json`, `hard_scenarios.json` | Yöntemleri karşılaştırır |
| `report.py`, `report_template.html`, `demo_report.html` | Sonuçları okunur sayfaya çevirir, hazır örnek |
| `project_files.py` | Dosya yolları ve CSV yazımı |
| `test_project.py` | Otomatik testler |
| `hover_inspector.py` | Fare bir alanın üstünde durunca o alanın adresini gösterir |
