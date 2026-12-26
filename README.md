# arumakan

Bir satranç pozisyonunun Stockfish puanını, sembolik regresyonla bulunan **kısa ve okunabilir bir formülle** yaklaşık olarak ifade eden deney.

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

Varsayılan ayarlarla baştan sona yaklaşık 40 dakika sürer (16 çekirdekli bir makinede): pozisyonlar ~3 dk, Stockfish puanları ~12 dk, sembolik regresyon 20 dk, maç birkaç dk. Sembolik regresyon hücresi çıktı vermeden çalışır ve `SR_MINUTES` dakika sonra kendiliğinden biter; o sırada bulunan denklemler `data/pysr/` altındaki `hall_of_fame.csv` dosyasından izlenebilir.

Pozisyonlar ve Stockfish puanları `data/` altına kaydedilir ve notebook yeniden çalıştırıldığında tekrar hesaplanmaz. Ayarları değiştirirseniz `data/` klasörünü silin.

## Bilinmesi gerekenler

- Stockfish'te 100 santipiyon tam olarak "bir piyon" değildir; anlamlı olan taşlar arasındaki oranlardır.
- PySR'ın araması rastgeledir: aynı ayarlarla iki koşu farklı ama benzer kalitede formüller verebilir.
- Motor saf Python'dur ve yavaştır (düşük arama derinliği). Maç, eval fonksiyonlarını aynı arama altında **birbirine göre** karşılaştırmak içindir; mutlak oyun gücü ölçmez.
