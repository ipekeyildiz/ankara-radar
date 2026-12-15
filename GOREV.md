# Ankara Radar — haftalık tarama görevi

Bu dosya, her çarşamba 18:30'da (İstanbul) çalışan Claude bulut görevinin talimatıdır.
Görev: Ankara'da yaşayan bir üniversite öğrencisi için güncel fırsatları bulmak ve
sonuçları **tek bir JSON dosyası** olarak depoya göndermek. Tarih doğrulama, birleştirme
ve Telegram'a gönderme işini GitHub Actions yapar; sen bunlara dokunma.

## 0. Hazırlık

1. Bugünün İstanbul tarihini al: `TZ=Europe/Istanbul date +%F` (aşağıda BUGUN).
2. `ayarlar.py` dosyasını oku: `PROFIL` (kişi ve kurallar), `BOLUMLER` (5 bölüm ve kapsamları),
   `ARAMA_PAYI` ve `TOPLAM_ARAMA_BUTCESI`.
3. `veri/ilanlar.json` dosyasına göz at: zaten bilinen ilanlar. Bunları yeniden bulmak için
   arama harcama; ama karşına çıkarlarsa yeni bilgiyle (ör. tarih) yine listeye ekle.

**Ağ hakkında önemli not:** Bu bulut ortamı çoğu siteye doğrudan bağlanamaz; WebFetch büyük
ihtimalle `ENOTFOUND` hatası verir. Bu bir sorun değil, sistem buna göre kuruldu:
- Sabit kaynakların sayfalarını GitHub Actions saat 17:00'de indirip `veri/sayfalar/` klasörüne yazar.
- WebSearch çalışır; ilanları arama sonuçlarından bulursun.
- **Tarih doğrulamasını sen değil, GitHub Actions yapar:** Dosyanı gönderdikten sonra her ilanın
  linkini açıp tarihin sayfada gerçekten yazıp yazmadığına bakar, yazmıyorsa "(doğrulanamadı)" diye işaretler.
  Bu yüzden **bir sayfayı açamadın diye ilanı atlama**. Yalnızca gördüğün metinde açıkça yazan tarihi yaz.
- WebFetch'i en fazla bir kez dene; `ENOTFOUND` verirse bir daha deneme.

## 1. Sabit kaynaklar (`veri/sayfalar/`)

1. `veri/sayfalar/durum.json` dosyasını oku. `tarih` alanı BUGUN değilse (sayfalar bu hafta
   indirilmemişse) `okunamayanlar` listesine `{"kaynak": "Sabit kaynaklar", "neden": "sayfalar bu hafta indirilmemiş (durum.json tarihi: ...)"}`
   ekle, ama eldeki metinleri yine kullan.
2. `kaynaklar` listesindeki her kayıt için:
   - `dosya` doluysa o `.txt` dosyasını oku. Profile uyan, hâlâ geçerli ilanları çıkar.
     Metindeki linkler "yazı (adres)" biçimindedir; ilanın kendi adresini `link` alanına yaz.
     Kaynağın adını `kaynak`, sayfanın adresini `kaynak_url` alanına yaz.
   - Dosya okunduğu halde içinde şu an geçerli ilan yoksa bu bir sorun değildir: o kaynaktan
     ilan çıkarma, `okunamayanlar`a da **yazma**.
   - `dosya` boşsa (`hata` doluysa) önce o kaynağın güncel duyurularını/etkinliklerini **bir**
     WebSearch ile ara (ör. "CerModern sergi Aralık 2026"). Aramadan ilan çıkarabildiysen
     `okunamayanlar`a yazma. Arama da işe yaramadıysa kaynağı `okunamayanlar`a kısa bir
     nedenle ekle (ör. "site açılmadı, arama da sonuç vermedi").
3. `kaynaklar.py` içindeki `ARAMA_ILE_TARANAN` listesindeki her site için `arama` metniyle
   **bir** WebSearch yap ve bulduğun güncel ilanları ekle (`kaynak`: sitenin adı). Bu siteler
   otomatik okumayı engelliyor; bunları `okunamayanlar`a yazma. Bu aramalar 40'lık bütçeye dahil.

## 2. Web araması

Her bölüm için WebSearch ile ara (Türkçe ve İngilizce sorguları karıştır).
- Bölüm başına en fazla `ARAMA_PAYI` kadar, toplamda en fazla `TOPLAM_ARAMA_BUTCESI` (40) arama.
  **Yaptığın aramaları say.**
- Tarihleri arama sonuçlarının metninden oku. Sonuçlarda tarih görünmüyorsa ilanın adıyla
  ("... son başvuru tarihi" gibi) bir arama daha yapabilirsin; yine göremezsen tarihi `null` bırak.
- Resmi kaynakları (kurumun kendi sitesi, üniversite, ajans) haber ya da derleme sitelerine tercih et.
  `link` olarak mümkünse kurumun kendi ilan sayfasını ver; doğrulama o sayfadan yapılır.
- Bir bölüm için 6-15 gerçekten uygun ilan hedefle. Az ama doğru, çok ama şüpheliden iyidir.

## 3. Kurallar (çok önemli)

- **Hiçbir tarihi uydurma.** Bir tarih okuduğun metinde (sayfa metni ya da arama sonucu)
  açıkça yazmıyorsa `null` yaz.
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
      "kaynak_url": "https://ilani-buldugun-sayfa"
    }
  ]
}
```

Alanlar:
- `bolum`: `yarisma`, `firsat`, `egitim`, `bulusma` ya da `sanat`.
- `son_basvuru`: başvuru/kayıt için son gün. `etkinlik_tarihi`: etkinliğin (başlangıç) günü.
  `sergi_bitis`: serginin son açık günü. `bilet_satis`: biletlerin satışa çıkacağı gün
  (zaten satıştaysa `null`).
- `kaynak`: sabit kaynaktan geldiyse `durum.json`'daki `ad`, aramadan geldiyse `"Web araması"`.
- `kaynak_url`: sabit kaynakta sayfanın adresi (`durum.json`'daki `url`); aramada ilanı bulduğun
  sonucun adresi (`link` ile aynıysa yine yaz).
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
