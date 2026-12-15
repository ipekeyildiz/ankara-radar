# Ankara Radar — haftalık tarama görevi

Bu dosya, her çarşamba 18:30'da (İstanbul) çalışan Claude bulut görevinin talimatıdır.
Görev: Ankara'da yaşayan bir üniversite öğrencisi için güncel fırsatları bulmak ve
sonuçları **tek bir JSON dosyası** olarak depoya göndermek. Tarih doğrulama, birleştirme
ve Telegram'a gönderme işini GitHub Actions yapar; sen bunlara dokunma.

## 0. Hazırlık

1. Bugünün İstanbul tarihini al: `TZ=Europe/Istanbul date +%F` (aşağıda BUGUN).
2. `ayarlar.py` dosyasını oku: `PROFIL` (kişi ve kurallar), `BOLUMLER` (5 bölüm ve kapsamları),
   `ARAMA_PAYI` ve `TOPLAM_ARAMA_BUTCESI`.
3. `kaynaklar.py` dosyasını oku: her hafta okunacak sabit siteler.
4. `veri/ilanlar.json` dosyasına göz at: zaten bilinen ilanlar. Bunları yeniden bulmak için
   arama harcama; ama karşına çıkarlarsa yeni bilgiyle (ör. tarih) yine listeye ekle.

## 1. Sabit kaynaklar

`kaynaklar.py` içindeki her siteyi WebFetch ile aç. Profile uyan, hâlâ geçerli ilanları çıkar.
- İlanın kendi sayfası varsa ve tarihler ana sayfada yazmıyorsa, o sayfayı da WebFetch ile aç.
- Site açılmazsa ya da boş gelirse, nedenini kısa yazarak `okunamayanlar` listesine ekle.
  Sessizce atlama.

## 2. Web araması

Her bölüm için WebSearch ile ara (Türkçe ve İngilizce sorguları karıştır).
- Bölüm başına en fazla `ARAMA_PAYI` kadar, toplamda en fazla `TOPLAM_ARAMA_BUTCESI` (40) arama.
  **Yaptığın aramaları say.**
- Umut verici sonuçların ilan sayfasını WebFetch ile aç ve tarihleri oradan oku.
- Resmi kaynakları (kurumun kendi sitesi, üniversite, ajans) haber ya da derleme sitelerine tercih et.
- Bir bölüm için 6-15 gerçekten uygun ilan hedefle. Az ama doğru, çok ama şüpheliden iyidir.

## 3. Kurallar (çok önemli)

- **Hiçbir tarihi uydurma.** Bir tarih açtığın sayfada açıkça yazmıyorsa `null` yaz.
  Gün ve ay yazıp yıl yazmıyorsa, BUGUN'den sonraki ilk uygun yılı kullan.
- Tarihleri `YYYY-AA-GG` biçiminde yaz.
- Son başvurusu ve etkinliği geçmiş olanları alma.
- `PROFIL` içindeki kurallara uy: Udemy vb. indirim kampanyası yok; Ankara dışında yüz yüze
  olanlar yalnızca ulusal ölçekteyse ya da ulaşım/konaklama karşılanıyorsa; yurt dışı programlar
  her zaman uygun. Ankara dışı ve yurt dışı olanlarda `"ankara_disi": true` yaz.
- Haber, ihale, akademik/idari personel alımı gibi öğrenciye fırsat olmayanları alma.

## 4. Sonuç dosyası

`veri/ham/BUGUN.json` dosyasını şu biçimde yaz (örnek değerlerle):

```json
{
  "tarih": "2026-12-21",
  "arama_sayisi": 37,
  "okunamayanlar": [
    {"kaynak": "Goethe-Institut Ankara", "neden": "sayfa 403 hatası verdi"}
  ],
  "ilanlar": [
    {
      "baslik": "İlanın adı",
      "bolum": "yarisma",
      "aciklama": "En fazla 2 cümle, Türkçe.",
      "son_basvuru": "2027-01-15",
      "etkinlik_tarihi": null,
      "sergi_bitis": null,
      "bilet_satis": null,
      "yer": "CerModern / Online / İstanbul / Almanya",
      "ankara_disi": false,
      "ucret": "Ücretsiz (öğrenciye %50 indirim)",
      "kimler": "Lisans öğrencileri",
      "link": "https://ilanin-kendi-sayfasi",
      "kaynak": "Web araması",
      "kaynak_url": "https://tarihi-okudugun-sayfa"
    }
  ]
}
```

Alanlar:
- `bolum`: `yarisma`, `firsat`, `egitim`, `bulusma` ya da `sanat`.
- `son_basvuru`: başvuru/kayıt için son gün. `etkinlik_tarihi`: etkinliğin (başlangıç) günü.
  `sergi_bitis`: serginin son açık günü. `bilet_satis`: biletlerin satışa çıkacağı gün
  (zaten satıştaysa `null`).
- `kaynak`: sabit kaynaktan geldiyse `kaynaklar.py`'deki adı, aramadan geldiyse `"Web araması"`.
- `kaynak_url`: tarihleri okuduğun sayfa (`link` ile aynıysa yine yaz).
- Bilinmeyen metin alanları için `null` yaz.

Yazdıktan sonra denetle ve sorun kalmayana kadar düzelt:

```bash
python3 ham_dosya.py veri/ham/BUGUN.json
```

## 5. Gönderme

Yalnızca `veri/ham/BUGUN.json` dosyasını ekle. Başka hiçbir dosyayı değiştirme.

```bash
git add veri/ham/BUGUN.json
git commit -m "Haftalık tarama: BUGUN"
git push origin HEAD:main || git push origin HEAD
```

Son mesajında kısaca şunları yaz: kaç ilan bulundu (bölüm bölüm), kaç arama yapıldı,
hangi kaynaklar okunamadı ve dosya hangi dala gönderildi.
