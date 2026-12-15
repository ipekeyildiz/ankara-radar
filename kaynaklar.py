"""
SABİT KAYNAKLAR — her hafta doğrudan okunan siteler.

Yeni bir site eklemek için listeye bir satır daha ekle:
    {"ad": "Görünen ad", "url": "https://...", "bolum": "sanat"},
Site içeriğini JavaScript ile yükleyip düz okumada boş/eksik geliyorsa "tarayici": True ekle.

bolum şunlardan biri olmalı: yarisma, firsat, egitim, bulusma, sanat
(Sayfada başka bölüme ait ilan çıkarsa Claude onu doğru bölüme koyar; bu sadece ipucu.)
"""

# Not: Bir site düz okumayla açılmazsa (JavaScript, sertifika sorunu) GitHub Actions onu
# görünmez bir tarayıcıyla bir kez daha dener. CSO'nun adresi her sezon değişir (2026-2027).
KAYNAKLAR = [
    # --- Sanat ve kültür (Ankara) ---
    {"ad": "CerModern", "url": "https://www.cermodern.org/", "bolum": "sanat"},
    {"ad": "CSO Ada Ankara konserleri", "url": "https://cso.ktb.gov.tr/TR-326525/2026---2027-denizbank-konserleri.html", "bolum": "sanat"},
    {"ad": "Devlet Opera ve Balesi programı", "url": "https://www.operabale.gov.tr/tr/program", "bolum": "sanat"},
    {"ad": "Devlet Tiyatroları programı", "url": "https://www.devtiyatro.gov.tr/genel-program", "bolum": "sanat", "tarayici": True},
    {"ad": "Institut français Ankara", "url": "https://www.ifturquie.org/ankara/", "bolum": "sanat"},
    {"ad": "Çankaya Belediyesi", "url": "https://www.cankaya.bel.tr/", "bolum": "sanat"},
    {"ad": "Ankara Büyükşehir etkinlikleri", "url": "https://www.ankara.bel.tr/etkinlikler", "bolum": "sanat"},
    {"ad": "Biletinial Ankara konserleri", "url": "https://www.biletinial.com/tr-tr/muzik/ankara", "bolum": "sanat"},
    # --- Fırsatlar ---
    {"ad": "TÜBİTAK duyuruları", "url": "https://tubitak.gov.tr/tr/duyuru", "bolum": "firsat"},
    {"ad": "Ulusal Ajans (Erasmus+)", "url": "https://www.ua.gov.tr/", "bolum": "firsat"},
    {"ad": "Hacettepe güncel duyurular", "url": "https://www.hacettepe.edu.tr/duyurular/guncel-duyurular", "bolum": "firsat"},
    {"ad": "Hacettepe EEM bölümü", "url": "https://www.ee.hacettepe.edu.tr/", "bolum": "firsat"},
    {"ad": "Ankara Üniversitesi kurum dışı duyurular", "url": "https://www.ankara.edu.tr/kategori/duyurular/kurum-disi-duyurular/1", "bolum": "firsat"},
    # --- Yarışmalar ---
    {"ad": "Teknofest yarışmaları", "url": "https://www.teknofest.org/tr/competitions/", "bolum": "yarisma"},
    # --- Eğitimler ve öğrenci etkinlikleri ---
    {"ad": "Youthall etkinlikleri", "url": "https://www.youthall.com/tr/events/", "bolum": "egitim"},
    {"ad": "Anbean Kampüs etkinlikleri", "url": "https://anbeankampus.co/etkinlikler/", "bolum": "bulusma"},
    # --- Buluşmalar (teknokentler) ---
    {"ad": "Hacettepe Teknokent", "url": "https://www.hacettepeteknokent.com.tr/", "bolum": "bulusma"},
    {"ad": "Ankara Üniversitesi Teknokent", "url": "https://www.ankarateknokent.com/", "bolum": "bulusma"},
    {"ad": "ODTÜ Teknokent", "url": "https://odtuteknokent.com.tr/", "bolum": "bulusma"},
    {"ad": "Gazi Teknopark", "url": "https://www.gaziteknopark.com.tr/", "bolum": "bulusma"},
]

# Otomatik okumayı tamamen engelleyen siteler: Claude bunları web aramasıyla tarar.
# Okunamayanlar listesine YAZILMAZ; aramayla bulunanlar normal ilan olarak gelir.
ARAMA_ILE_TARANAN = [
    {"ad": "Goethe-Institut Ankara", "arama": "Goethe-Institut Ankara etkinlik", "bolum": "sanat"},
]
