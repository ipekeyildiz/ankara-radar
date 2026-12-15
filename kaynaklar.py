"""
SABİT KAYNAKLAR — her hafta doğrudan okunan siteler.

Yeni bir site eklemek için listeye bir satır daha ekle:
    {"ad": "Görünen ad", "url": "https://...", "bolum": "sanat"},

bolum şunlardan biri olmalı: yarisma, firsat, egitim, bulusma, sanat
(Sayfada başka bölüme ait ilan çıkarsa Claude onu doğru bölüme koyar; bu sadece ipucu.)
"""

KAYNAKLAR = [
    # --- Sanat ve kültür (Ankara) ---
    {"ad": "CerModern", "url": "https://www.cermodern.org/", "bolum": "sanat"},
    {"ad": "CSO Ada Ankara", "url": "https://www.cso.gov.tr/", "bolum": "sanat"},
    {"ad": "Devlet Opera ve Balesi", "url": "https://www.operabale.gov.tr/", "bolum": "sanat"},
    {"ad": "Devlet Tiyatroları", "url": "https://www.devlettiyatrolari.gov.tr/", "bolum": "sanat"},
    {"ad": "Goethe-Institut Ankara", "url": "https://www.goethe.de/ins/tr/tr/sta/ank/ver.cfm", "bolum": "sanat"},
    {"ad": "Institut français Ankara", "url": "https://www.ifturquie.org/ankara/", "bolum": "sanat"},
    {"ad": "Çankaya Belediyesi", "url": "https://www.cankaya.bel.tr/", "bolum": "sanat"},
    # --- Fırsatlar ---
    {"ad": "TÜBİTAK duyuruları", "url": "https://tubitak.gov.tr/tr/duyuru", "bolum": "firsat"},
    {"ad": "Ulusal Ajans (Erasmus+)", "url": "https://www.ua.gov.tr/", "bolum": "firsat"},
    {"ad": "Hacettepe duyuruları", "url": "https://www.hacettepe.edu.tr/duyurular/", "bolum": "firsat"},
    {"ad": "Hacettepe EEM bölümü", "url": "https://www.ee.hacettepe.edu.tr/", "bolum": "firsat"},
    {"ad": "Ankara Üniversitesi duyuruları", "url": "https://www.ankara.edu.tr/duyurular", "bolum": "firsat"},
    # --- Yarışmalar ---
    {"ad": "Teknofest yarışmaları", "url": "https://www.teknofest.org/tr/competitions/", "bolum": "yarisma"},
    # --- Buluşmalar (teknokentler) ---
    {"ad": "Hacettepe Teknokent", "url": "https://www.hacettepeteknokent.com.tr/", "bolum": "bulusma"},
    {"ad": "Ankara Üniversitesi Teknokent", "url": "https://www.ankarateknokent.com/", "bolum": "bulusma"},
    {"ad": "ODTÜ Teknokent", "url": "https://odtuteknokent.com.tr/", "bolum": "bulusma"},
    {"ad": "Gazi Teknopark", "url": "https://www.gaziteknopark.com.tr/", "bolum": "bulusma"},
]
