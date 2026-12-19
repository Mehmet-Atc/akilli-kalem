# Akıllı Kalem – Tasarım ve plan (2026-12-19)

## Amaç
Fatih Kalem gibi ekranın üstüne çizen, ama fareyle yazılan bozuk harfi anlayıp yerine
her zaman aynı görünen düzgün harfi koyan bir program.

## Nasıl çalışacak
1. Kullanıcı fareyle yazar, kısa bir ara verir.
2. Yazı temizlenir (titreme azaltılır) ve Windows'un Türkçe el yazısı tanıyıcısına verilir (internetsiz).
3. Harfin boyu, satırdaki komşuları ve kullanıcının önceki düzeltmeleri de hesaba katılır.
4. Çizim silinir, aynı yere aynı boyda düzgün el yazısı harfi konur. Devamı yazılınca satıra eklenir.
5. Yanlışsa yazıya tıklanıp doğru seçenek seçilir; program bunu öğrenir.

## Değerlendirilen yollar
| Yol | Artı | Eksi |
|---|---|---|
| **Windows tanıyıcısı + kişisel öğrenme (seçilen)** | Kurulum yok, Türkçe, hızlı | Yalnızca Windows |
| Kendi yapay zekâmızı eğitmek | Tam kontrol | Büyük veri ve kurulum ister, Türkçe harf verisi az |
| İnternetteki bir yapay zekâ servisi | Güçlü | Ücretli, yavaş, ekran yazısı dışarı gider |

## %99 hedefi hakkında
Tek başına yazılan O / o / 0 veya I / l / ı / 1 aynı şekildir; çizimden ayırt edilemez.
Bunlar boy ve komşu harflerle çözülür. Doğruluk yapay bozuk yazılarla ölçülür; gerçek sonuç
programdaki alıştırma ekranında kullanıcının kendi faresiyle ölçülür.

## Adımlar
1. Tanıma motoru (`src/Motor.cs`) ve ölçüm programı (`test/Olcum.cs`)
2. Kişisel öğrenme (`src/Ogrenme.cs`)
3. Ekran üstü uygulama: akıllı yazı, serbest kalem, fosforlu, şekil, silgi, taşıma, fare modu,
   beyaz tahta, geri al / yinele, temizle, PNG kaydet (`src/Uygulama.cs`)
4. Alıştırma ve doğruluk ekranı
5. Gerçek pencerede deneme

## Güncelleme (aynı gün)
Windows tanıyıcısı tek harfte yetersiz kaldığı için kendi modelimiz eğitildi; Windows yalnızca kelimelerde ikinci görüştür.
İmzasız .exe engellendiği için C# yerine Python kullanıldı. Yukarıdaki `src/*.cs` yolları artık `eski_csharp/` içindedir,
güncel kod `kalem/` klasöründedir.
