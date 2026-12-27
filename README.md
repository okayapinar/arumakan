# arumakan

Bir satranç pozisyonunun Stockfish puanını, sembolik regresyonla bulunan **kısa ve okunabilir bir formülle** yaklaşık olarak ifade eden deney.

## Sonuçlar

100.000 Lichess pozisyonu (Kasım 2026 oyunları) Stockfish ile derinlik 12'de puanlandı. Formül bunların 53 bin sakin pozisyonundan öğrenildi, hiç görmediği 13 bin pozisyonda test edildi. PySR'a 10 dakika arama süresi verildi.

### Bulunan formül

```
puan = 7.93 · tanh(d_knight + d_bishop + 0.253·d_pawn + 1.48·d_rook + 2.96·d_queen)
     + 0.156 · d_king_shield
     + 0.0779 · (d_mobility + d_passed_rank)
     + 0.275
```

Puan piyon birimindedir ve hamle sırası olan tarafın bakışındandır; `d_` ile başlayan her özellik "biz − rakip" farkıdır.

- **Materyal `tanh` içinde, at biriminde sayılıyor:** at = fil = 1, kale 1.48, vezir 2.96, piyon 0.25. `tanh` puanı doyurur: bir piyon üstünlüğü yaklaşık +2.0, bir hafif taş +6.0, bir kale +7.2, bir vezir +7.9 eder ve materyalin katkısı 7.93'ü geçemez. Stockfish'in puanı da böyle davranır: oyun bir kez kazanılmışsa fazladan materyal puanı pek değiştirmez.
- **Konum terimleri `tanh` dışında toplanıyor:** şaha bitişik her piyon +0.16; taşların gidebildiği her fazladan kare ve geçer piyonların ilerlediği her yatay +0.08.
- **Sabit:** bütün farklar sıfırken hamledeki taraf +0.27 önde sayılır (hamle sırasının değeri).

17 özellikten 8'i formüle girdi.

### Doğruluk (test pozisyonları)

| | MAE (santipiyon) | R² |
|---|---|---|
| Klasik 1-3-3-5-9 | 195 | 0.652 |
| Doğrusal regresyon, yalnızca materyal | 184 | 0.682 |
| Doğrusal regresyon, tüm özellikler | 173 | 0.727 |
| **Sembolik regresyon formülü** | **146** | **0.767** |
| Gradient boosting, tüm özellikler (üst sınır) | 138 | 0.798 |

MAE, tahminin Stockfish puanından ortalama kaç santipiyon saptığıdır. Gradient boosting aynı özelliklerden yüzlerce karar ağacı kurar: okunamaz, ama bu özelliklerle ulaşılabilecek isabetin kabaca tavanını gösterir. Formül, 17 özelliğin hepsini kullanan doğrusal regresyon ile bu tavan arasındaki farkın yaklaşık dörtte üçünü kapatıyor.

Kazanç, bir tarafın belirgin üstün olduğu pozisyonlardan geliyor (Stockfish puanı ±3 piyonun dışında; testin %42'si): burada formülün hatası 200, doğrusal regresyonunki 284 santipiyon. Dengeli pozisyonlarda (puan ±1 piyonun içinde; testin %37'si) formül basit referanslardan daha isabetli değil: hatası 86 santipiyon, doğrusal regresyonunki 75, klasik sayımınki 52.

### Motor maçı

Formül, `engine.py` içindeki küçük alpha-beta motorunda eval fonksiyonu olarak klasik 1-3-3-5-9 materyal sayımına karşı oynatıldı (200 oyun, arama derinliği 2, her açılış iki renkle birer kez):

**145 galibiyet · 20 beraberlik · 35 mağlubiyet → skor %77.5, Elo farkı +215** (%95 aralık: +165 … +274)

### Sonucu belirleyen iki ayar

- **`tanh` işlemi.** Yalnızca `+ − ×` ile yapılan 20 dakikalık aramada listedeki en isabetli denklem bile doğrusal regresyonla aynı hatada kaldı (MAE 173), çünkü doymayı ifade edemiyordu.
- **Denklem seçimi.** PySR'ın varsayılan kuralı bu veride yalnızca materyali sayan çok kısa bir denklem seçiyor. `+ − ×` koşusunda seçtiği `d_pawn + 5.32·(d_knight + d_bishop + d_rook + d_queen)` formülü klasik sayımdan kötüydü: MAE 204, R² 0.567, maçta −56 Elo. Notebook artık listedeki en düşük hatalı denklemi alıyor; uzunluğunu `maxsize` (30 düğüm) sınırlıyor.

Arama rastgele olduğundan sayılar koşudan koşuya biraz değişir. Aynı veriyle tekrarlanan koşularda 30 düğümlü formülün test MAE'si 146 santipiyon civarında, maç sonucu +215 ile +238 Elo arasında kaldı.

## Dosyalar

| Dosya | İçerik |
|---|---|
| [pipeline.ipynb](pipeline.ipynb) | Bütün akış: pozisyon toplama → Stockfish puanları → özellikler → sembolik regresyon → test → motor maçı |
| [features.py](features.py) | Bir pozisyonu sayısal özelliklere çevirir |
| [engine.py](engine.py) | Formülü eval fonksiyonu olarak kullanan küçük alpha-beta motoru |

Notebook'un ürettiği veriler (`data/`) ve Stockfish (`engines/`) depoya girmez.

## Kurulum

1. Bağımlılıklar: `uv sync`
2. Stockfish'i [resmi sürümlerden](https://github.com/official-stockfish/Stockfish/releases) indirip `engines/stockfish/` altına açın. Yol farklıysa notebook'un ilk hücresindeki `STOCKFISH` değerini değiştirin.
3. PySR ilk kullanımda Julia'yı kendisi kurar (bir kereye mahsus, 5-10 dakika): `uv run python -c "import pysr"`

## Çalıştırma

`pipeline.ipynb` dosyasını VS Code ya da Jupyter'da açın, kernel olarak projenin `.venv` ortamını seçin ve hücreleri sırayla çalıştırın. Bütün ayarlar (pozisyon sayısı, Stockfish derinliği, sembolik regresyon süresi, maç sayısı) ilk hücrededir.

Varsayılan ayarlarla baştan sona yaklaşık 30 dakika sürer (16 çekirdekli bir makinede): pozisyonlar ~3 dk, Stockfish puanları ~12 dk, sembolik regresyon 10 dk, maç ~4 dk. Pozisyonlar ve puanlar `data/` altında hazırsa yaklaşık 15 dakika. Sembolik regresyon hücresi çıktı vermeden çalışır ve `SR_MINUTES` dakika sonra kendiliğinden biter; o sırada bulunan denklemler `data/pysr/` altındaki `hall_of_fame.csv` dosyasından izlenebilir.

Pozisyonlar ve Stockfish puanları `data/` altına kaydedilir ve notebook yeniden çalıştırıldığında tekrar hesaplanmaz. Ayarları değiştirirseniz `data/` klasörünü silin.

## Bilinmesi gerekenler

- Stockfish'te 100 santipiyon tam olarak "bir piyon" değildir; anlamlı olan taşlar arasındaki oranlardır.
- PySR'ın araması rastgeledir: aynı ayarlarla iki koşu farklı ama benzer kalitede formüller verebilir.
- Formül büyük üstünlüklerde doyduğu için, motor zaten kazanılmış pozisyonlarda fazladan materyale neredeyse kayıtsızdır: bir vezir öndeyken fazladan bir kale puanı yalnızca 0.04 artırır, bir karelik hareketlilik ise 0.08.
- Motor saf Python'dur ve yavaştır (düşük arama derinliği). Maç, eval fonksiyonlarını aynı arama altında **birbirine göre** karşılaştırmak içindir; mutlak oyun gücü ölçmez.
