# Akıllı Kalem

Fareyle yazdığın bozuk harfi anlar, yerine hep aynı görünen düzgün el yazısını koyar. İnternet gerekmez.

## Gerekenler
- Windows 10 veya 11
- [Python 3.12 veya daha yenisi](https://www.python.org/downloads/)
- Önerilir: `pip install numpy` (daha hızlı çalışır ve yazını daha iyi öğrenir; olmadan da açılır)

## Açmak
`AkilliKalem.pyw` dosyasına çift tıkla. Araçlar ekranın sağında açılır.

## Yazmak
1. **Akıllı yazı** seçiliyken ekranın herhangi bir yerine yaz ve bekle (0,8 sn). Yazı düzelir.
2. Yazının devamını hemen sağına yazarsan aynı kelimeye eklenir. Biraz boşluk bırakırsan yeni kelime olur.
3. Yanlış okuduysa altta çıkan seçeneklerden doğrusuna tıkla. Sonradan düzeltmek için yazıya **sağ tıkla**.
   Program her düzeltmeden öğrenir.

## Doğruluğu artırmak (önemli)
Dişli düğmesi → **Alıştırma**. İstenen harfleri kendi farenle yaz. Bir tur 68 karakterdir; **3 tur** önerilir.
Program senin yazışını öğrenir ve gerçek doğruluk yüzdesini gösterir.

- Harfleri birbirine değdirmeden, kitap harfi gibi ayrı yaz.
- Yalnız sayı yazacaksan dişliden **Sayı ve işlem**'i seç.

## Araçlar
| Araç | Görevi |
|---|---|
| Fare (Esc) | Alttaki programları kullanırsın, yazılar ekranda kalır |
| Kalem, Fosforlu | Dönüştürmeden serbest çizim |
| Şekil | Çizgi, ok, dikdörtgen, daire, üçgen (Shift: düzgün) |
| Silgi | Üzerinden geçtiğin öğeyi siler |
| Taşı | Sürükler; yazıda fare tekerleği boyu değiştirir |
| Küçük düğmeler | Geri al (Ctrl+Z), yinele (Ctrl+Y), beyaz / kara tahta, hepsini temizle, resim kaydet, ayarlar |

Ctrl+Alt+K her yerden kalem ile fare arasında geçiş yapar.

## Bilinmesi gerekenler
- Yalnız başına yazılan O ile 0 ya da I ile l aynı şekildir; program boyuna ve yanındaki harflere bakarak seçer.
- Yalnızca ana ekranda çalışır.
- Kişisel kayıtlar `data` klasöründedir ve bilgisayardan çıkmaz. Öğrendiklerini sıfırlamak için `data/ogrenilenler.json` dosyasını sil.

## Geliştirme
- `python test/olcum.py model/sakli2.bin` doğruluğu hiç görülmemiş yazılarla ölçer.
- `python test/uygulama_testi.py <klasör>` ve `python test/gercek_fare_testi.py <resim.png>` programı dener.
- `python egitim/egit.py model/harfler.bin 560` modeli yeniden eğitir (numpy ve pygame ister).
- `python paketle.py` paylaşım zip'ini `dist/` klasöründe oluşturur.

## Lisans
Telif hakkı © 2026 [Mehmet-Atc](https://github.com/Mehmet-Atc). [MIT Lisansı](LICENSE) ile paylaşılmıştır.

Bu uygulamayı kullanabilir, değiştirebilir ve paylaşabilirsin. Şartı: telif hakkı satırını ve lisans metnini
kopyalarda korumak. Paylaşırken kaynak olarak **Mehmet-Atc – Akıllı Kalem** yazman rica olunur.
