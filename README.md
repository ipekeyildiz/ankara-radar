# 📡 Ankara Radar

Her çarşamba akşamı yarışma, fırsat, eğitim, buluşma ve Ankara sanat etkinliklerini
tarayıp Telegram'a özet gönderen kişisel araç. **Ek ücret yok:** Araştırmayı Claude
aboneliğinle çalışan zamanlanmış bir görev yapıyor, gerisini ücretsiz GitHub Actions yapıyor.

## Nasıl çalışıyor?

```
Çarşamba 17:00   GitHub Actions "Sayfaları indir" (ücretsiz)
                 kaynaklar.py'deki siteleri indirip veri/sayfalar/ klasörüne metin olarak yazar
                 (Claude'un bulut ortamı bu sitelere doğrudan bağlanamıyor)
        ↓
Çarşamba 18:30   Claude bulut görevi (aboneliğinle)
                 GOREV.md'yi uygular: veri/sayfalar/ metinlerini okur, web'de arar (en fazla 40 arama)
                 → veri/ham/YYYY-AA-GG.json dosyasını GitHub'a gönderir
        ↓
hemen ardından   GitHub Actions "İşle ve Telegram'a gönder" (ücretsiz)
                 → her tarihi ilan sayfasında arar, bulamazsa "(doğrulanamadı)" diye işaretler
                 → eski ilanlarla birleştirir, tarihi geçenleri arşive taşır
                 → özeti Telegram'a gönderir
        ↓
Çarşamba 20:30   GitHub Actions "Nöbetçi"
                 → o gün tarama gelmediyse Telegram'a uyarı gönderir
```

Telegram özetinin sırası: 🔥 *Bu hafta kaçırma* (7 gün içindeki son tarihler), sonra beş bölüm
(her birinden en fazla 5 ilan), en altta ⚠️ *Okunamayan kaynaklar*. Tam liste HTML olarak eklenir.

## Dosyalar

| Dosya | Ne işe yarar |
|---|---|
| `ayarlar.py` | Profilin, bölümler, arama bütçesi: **değiştirmek istediğin her şey burada** |
| `kaynaklar.py` | Her hafta okunan sabit siteler |
| `GOREV.md` | Claude'un haftalık görev talimatı |
| `radar.py` | Doğrulama, birleştirme, özet (GitHub Actions çalıştırır) |
| `veri/sayfalar/` | Sabit kaynakların bu haftaki metinleri (GitHub Actions indirir) |
| `veri/ham/` | Claude'un her hafta bulduğu ham sonuçlar |
| `veri/ilanlar.json` | Aktif ilanlar |
| `veri/arsiv.json` | Tarihi geçmiş ilanlar |
| `veri/son_calisma.json` | Son çalışmanın kaydı: okunamayan kaynaklar, biçim sorunları |
| `.github/workflows/` | GitHub Actions dosyaları |
| `.env` | Bilgisayarındaki Telegram bilgileri (GitHub'a **gitmez**) |

## Bilgisayarda deneme

```bash
.venv/bin/python radar.py --isle veri/ham/DOSYA.json --deneme   # Telegram yerine ekrana yazar
.venv/bin/python radar.py --sadece-kaynaklar                    # siteler okunuyor mu?
python3 ham_dosya.py veri/ham/DOSYA.json                         # ham dosyanın biçim denetimi
```

## Gizli bilgiler

Telegram bilgileri kodda yok. Bilgisayarda `.env` dosyasından, GitHub'da
**Settings → Secrets and variables → Actions** altındaki `TELEGRAM_BOT_TOKEN` ve
`TELEGRAM_CHAT_ID` kayıtlarından okunur.

## Durum ve sıradaki adımlar

- [x] 1. Haftalık tarama (Claude bulut görevi + doğrulama, birleştirme, arşiv)
- [x] 2. Haftalık Telegram özeti + "tarama gelmedi" uyarısı
- [ ] Kurulum: Telegram botu, GitHub deposu, zamanlanmış görev
- [ ] 3. Takip edilen ilanlar için `.ics` takvim dosyası (7 gün / 2 gün / son gün hatırlatmaları)
- [ ] 4. Samsung Tab S4 için web paneli (GitHub Pages)
