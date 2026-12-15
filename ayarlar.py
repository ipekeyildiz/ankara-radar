"""
AYARLAR — Ankara Radar'ın davranışını değiştirmek istediğinde ilk bakacağın dosya.

Burada kod mantığı yok, sadece "ne aransın, kime göre aransın, ne kadar aransın"
bilgileri var. Haftalık Claude görevi (GOREV.md) de bu dosyayı okuyarak çalışır.
Bir şeyi değiştirdikten sonra GitHub'a göndermen yeterli.
"""

# ---------------------------------------------------------------------------
# Arama bütçesi (Claude aboneliğinin kullanım hakkını korumak için)
# ---------------------------------------------------------------------------
# Bir haftalık çalıştırmada yapılabilecek en fazla web araması.
TOPLAM_ARAMA_BUTCESI = 40

# Bölümlere göre arama payı (toplamı TOPLAM_ARAMA_BUTCESI'ni geçmemeli).
ARAMA_PAYI = {
    "yarisma": 10,
    "firsat": 10,
    "egitim": 8,
    "bulusma": 6,
    "sanat": 6,
}

# ---------------------------------------------------------------------------
# Bölümler
# ---------------------------------------------------------------------------
BOLUMLER = {
    "yarisma": {
        "ad": "🏆 Yarışmalar",
        "tarif": (
            "Yarışmalar: Teknofest, hackathon'lar, IEEE (öğrenci kolu, bölge, global) yarışmaları, "
            "case yarışmaları, sunum yarışmaları, sanatsal yarışmalar (resim, çizim, fotoğraf, "
            "öykü/deneme/şiir yazma). Kapsam geniş tutulsun."
        ),
    },
    "firsat": {
        "ad": "🎯 Fırsatlar",
        "tarif": (
            "Fırsatlar: TÜBİTAK 2209-A/2209-B ve diğer öğrenci destekleri, staj ve genç yetenek "
            "programları, burslar, Erasmus+/değişim programları (staj hareketliliği dahil), "
            "yurt dışı yaz/kış programları, Avrupa Dayanışma Programı, gençlik değişimleri."
        ),
    },
    "egitim": {
        "ad": "📚 Eğitimler ve ilanlar",
        "tarif": (
            "Eğitimler: bootcamp'ler, ücretsiz/burslu sertifika programları, yaz okulları, dil "
            "kursları (İngilizce, Almanca, Rusça), ayrıca stajyer ve yeni mezun/öğrenci iş alım "
            "ilanları (son başvuru tarihi çok önemli). Udemy vb. indirim kampanyalarını ALMA."
        ),
    },
    "bulusma": {
        "ad": "🤝 Buluşmalar",
        "tarif": (
            "Buluşmalar (Ankara): teknokent etkinlikleri (ODTÜ Teknokent, Hacettepe Teknokent, "
            "Bilkent Cyberpark, Gazi Teknopark, Ankara Üniversitesi Teknokent), meetup'lar, "
            "üniversite kulübü konuşmaları, kariyer günleri, IEEE etkinlikleri."
        ),
    },
    "sanat": {
        "ad": "🎨 Sanat ve kültür (Ankara)",
        "tarif": (
            "Sanat ve kültür (Ankara): sergiler, konserler, tiyatro, opera/bale, film festivalleri, "
            "kitap fuarları, fotoğraf sergileri ve atölyeleri. Sergilerin ne zamana kadar açık "
            "olduğu ve biletlerin ne zaman satışa çıktığı özellikle önemli. Öğrenci indirimi varsa yaz."
        ),
    },
}

# ---------------------------------------------------------------------------
# Kişisel profil — Claude ilanları buna göre seçiyor
# ---------------------------------------------------------------------------
PROFIL = """
Kullanıcı Ankara Çankaya'da yaşayan bir üniversite öğrencisi.
- Ana okul: Hacettepe Üniversitesi Elektrik-Elektronik Mühendisliği, 3. sınıf, tahmini mezuniyet 2029.
- Ayrıca Ankara Üniversitesi'nde ön lisans öğrencisi; bu yalnızca Ankara Üniversitesi
  öğrencilerine özel fırsatlar için önemli (o bölümün dersleri ilgisini çekmiyor).
- İlgi alanları: fotoğrafçılık, resim, çizim, yazı yazmak, okumak, yoga; ayrıca veri,
  tasarım, yazılım, biyomedikal. Elektronik alanında yeni, her seviyeye açık.
- Diller: İngilizce B2 (İngilizce ilanlar uygun), Almanca A2, Rusça A1-A2.

Kurallar:
- Ankara'daki veya online olanlar her zaman uygun.
- Ankara dışında yüz yüze olanları YALNIZCA ulusal ölçekteyse (ör. Teknofest finali, büyük
  ulusal yarışma/hackathon) ya da ulaşım/konaklama karşılanıyorsa al; bunları ankara_disi=true işaretle.
- Yurt dışı programlar (Erasmus+, yaz okulları, değişim) her zaman uygun; ankara_disi=true işaretle.
- Udemy ve benzeri kurs indirim kampanyalarını alma.
- Başvurusu/etkinliği geçmiş ilanları alma.
"""
