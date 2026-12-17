"""
ANKARA RADAR — ana program.

Haftalık akış:
  0. Çarşamba 17:00'de GitHub Actions sabit kaynakların sayfalarını indirip metin olarak
     veri/sayfalar/ klasörüne kaydeder (python radar.py --sayfalari-indir). Claude'un bulut
     ortamı çoğu siteye bağlanamadığı için siteleri Claude yerine GitHub okur.
  1. Çarşamba 18:30'da Claude (aboneliğinle çalışan zamanlanmış bulut görevi) GOREV.md'yi
     uygular: veri/sayfalar/ metinlerini okur, web'de arar, bulduklarını
     veri/ham/YYYY-AA-GG.json dosyasına yazar ve GitHub'a gönderir.
  2. Bu dosya GitHub'a gelince GitHub Actions şunu çalıştırır:
         python radar.py --isle veri/ham/YYYY-AA-GG.json
     → her tarihi ilan sayfasında arar, doğrulanamayanı işaretler,
     → eski ilanlarla birleştirir, tarihi geçenleri arşive taşır,
     → özeti Telegram'a gönderir.
  3. Çarşamba 20:30'da GitHub Actions bir kez daha bakar: o gün ham dosya gelmediyse
     Telegram'a "bu hafta tarama gelmedi" yazar (python radar.py --nobetci).

Bilgisayarında denemek için:
    .venv/bin/python radar.py --isle veri/ham/DOSYA.json --deneme   # Telegram yerine ekrana
    .venv/bin/python radar.py --kontrol veri/ham/DOSYA.json         # sadece biçim denetimi
    .venv/bin/python radar.py --sadece-kaynaklar                    # siteler okunuyor mu?
    .venv/bin/python radar.py --sayfalari-indir                     # siteleri veri/sayfalar/'a indir
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import cekici
import ham_dosya
import ozet
import veritabani
from kaynaklar import KAYNAKLAR
from tarih_dogrulama import ilani_dogrula

KOK = Path(__file__).parent
ISTANBUL = ZoneInfo("Europe/Istanbul")


def env_dosyasini_yukle() -> None:
    """Bilgisayarda çalışırken Telegram bilgilerini .env dosyasından okur (GitHub'da gerek yok)."""
    yol = KOK / ".env"
    if not yol.exists():
        return
    for satir in yol.read_text(encoding="utf-8").splitlines():
        satir = satir.strip()
        if satir and not satir.startswith("#") and "=" in satir:
            anahtar, deger = satir.split("=", 1)
            if deger.strip():
                os.environ.setdefault(anahtar.strip(), deger.strip().strip('"').strip("'"))


def log(mesaj: str) -> None:
    print(f"[{datetime.now(ISTANBUL):%H:%M:%S}] {mesaj}", flush=True)


def bugun():
    return datetime.now(ISTANBUL).date()


# ---------------------------------------------------------------------------
def tarihleri_dogrula(ilanlar: list[dict]) -> None:
    """Her ilanın linkini (ve varsa kaynak sayfasını) açıp tarihleri sayfa metninde arar."""
    adresler = {u for i in ilanlar for u in (i.get("link"), i.get("kaynak_url")) if u}
    log(f"Tarih doğrulaması için {len(adresler)} sayfa açılıyor…")
    metinler = {u: m for u, (m, _) in cekici.toplu_oku(list(adresler), es_zamanli=8).items()}
    acilamayan = sum(1 for m in metinler.values() if not m)
    log(f"  {len(adresler) - acilamayan} sayfa açıldı, {acilamayan} sayfa açılamadı")
    for ilan in ilanlar:
        kanitlar = [metinler.get(ilan.get("link")), metinler.get(ilan.get("kaynak_url"))]
        ilani_dogrula(ilan, [k for k in kanitlar if k])


def isle(ham_yolu: Path, deneme: bool) -> int:
    veri, sorunlar = ham_dosya.oku(ham_yolu)
    for s in sorunlar:
        log(f"  ! {s}")
    gun = bugun()
    ilanlar = veri["ilanlar"]
    log(f"{ham_yolu.name}: {len(ilanlar)} ilan, {veri['arama_sayisi']} arama")

    tarihleri_dogrula(ilanlar)
    ilanlar = [i for i in ilanlar if not veritabani.gecmis_mi({**i, "son_gorulme": gun.isoformat()}, gun)]

    mevcut = veritabani.yukle(veritabani.ILANLAR)
    arsiv = veritabani.yukle(veritabani.ARSIV)
    yeni_sayisi = veritabani.birlestir(mevcut, ilanlar, gun)
    mevcut, arsive_giden = veritabani.arsivle(mevcut, arsiv, gun)
    veritabani.kaydet(veritabani.ILANLAR, mevcut)
    veritabani.kaydet(veritabani.ARSIV, arsiv)

    okunamayanlar = list(veri["okunamayanlar"])
    if sorunlar and any("Dosya okunamadı" in s for s in sorunlar):
        okunamayanlar.insert(0, ("⛔ Haftalık tarama dosyası", sorunlar[0]))
    elif sorunlar:
        okunamayanlar.append(("Tarama dosyası", f"{len(sorunlar)} biçim sorunu (bozuk ilan atıldı ya da "
                                                "bozuk tarih boşaltıldı; ayrıntı: veri/son_calisma.json)"))
    istatistik = {"yeni": yeni_sayisi, "toplam": len(mevcut), "arsiv": arsive_giden,
                  "arama": veri["arama_sayisi"]}
    (veritabani.VERI_KLASORU / "son_calisma.json").write_text(json.dumps({
        "tarih": datetime.now(ISTANBUL).isoformat(timespec="minutes"),
        "ham_dosya": ham_yolu.name, **istatistik,
        "okunamayanlar": [{"kaynak": a, "neden": n} for a, n in okunamayanlar],
        "bicim_sorunlari": sorunlar,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    parcalar = ozet.telegram_metni(mevcut, gun, okunamayanlar, istatistik)
    rapor = ozet.html_rapor(mevcut, gun, KOK / "cikti" / f"ankara-radar-{gun.isoformat()}.html")
    if deneme:
        print("\n" + "=" * 60 + "\nTELEGRAM'A GİDECEK MESAJ (deneme)\n" + "=" * 60)
        print("\n\n----- (yeni mesaj) -----\n\n".join(parcalar))
        print(f"\nTam liste: {rapor}")
    else:
        ozet.telegrama_gonder(parcalar, rapor)
        log("Telegram'a gönderildi.")
    return 0


def kontrol(ham_yolu: Path) -> int:
    veri, sorunlar = ham_dosya.oku(ham_yolu)
    print(f"{len(veri['ilanlar'])} geçerli ilan, {len(veri['okunamayanlar'])} okunamayan kaynak, "
          f"{veri['arama_sayisi']} arama.")
    for s in sorunlar:
        print(f"SORUN: {s}")
    print("Dosya geçerli." if not sorunlar else "Sorunları düzeltip tekrar kontrol et.")
    return 1 if sorunlar else 0


def nobetci() -> int:
    """
    Çarşamba akşamı: o çarşambanın ham dosyası gelmediyse Telegram'a uyarı gönderir.
    GitHub zamanlanmış işleri saatlerce geciktirebiliyor; nöbetçi gece yarısından sonra
    çalışsa bile "bugün" yerine en son çarşambanın dosyasına bakar (sahte alarm olmasın).
    """
    gun = bugun()
    carsamba = gun - timedelta(days=(gun.weekday() - 2) % 7)   # 2 = çarşamba
    beklenen = veritabani.VERI_KLASORU / "ham" / f"{carsamba.isoformat()}.json"
    if beklenen.exists():
        log("Bu haftanın taraması gelmiş, sorun yok.")
        return 0
    log("Bu haftanın taraması gelmemiş, uyarı gönderiliyor.")
    ozet.telegrama_gonder([
        "⚠️ <b>Ankara Radar</b>: Bu çarşamba Claude taraması GitHub'a ulaşmadı.\n"
        "Olası nedenler: Claude kullanım limiti dolmuş olabilir ya da zamanlanmış görev "
        "kapalı olabilir. Kontrol: claude.ai/code/routines"], rapor=None)
    return 0


SAYFA_KLASORU = KOK / "veri" / "sayfalar"


def _dosya_adi(ad: str) -> str:
    sade = ad.translate(str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")).lower()
    return "".join(c if c.isalnum() else "-" for c in sade).strip("-") + ".txt"


def sayfalari_indir() -> int:
    """
    Sabit kaynakların sayfalarını indirir ve veri/sayfalar/ klasörüne metin olarak yazar.
    Claude görevi bu dosyaları okur. durum.json hangi sitenin okunup okunamadığını söyler.
    """
    SAYFA_KLASORU.mkdir(parents=True, exist_ok=True)
    for eski in SAYFA_KLASORU.glob("*.txt"):
        eski.unlink()
    okunan = cekici.toplu_oku([k["url"] for k in KAYNAKLAR],
                              hep_tarayici={k["url"] for k in KAYNAKLAR if k.get("tarayici")})
    sonuclar = [okunan[k["url"]] for k in KAYNAKLAR]
    durum = {"tarih": bugun().isoformat(),
             "zaman": datetime.now(ISTANBUL).isoformat(timespec="minutes"), "kaynaklar": []}
    for k, (metin, hata) in zip(KAYNAKLAR, sonuclar):
        kayit = {"ad": k["ad"], "url": k["url"], "bolum": k["bolum"], "dosya": None, "hata": hata}
        if metin:
            metin, kisaldi = cekici.kisalt(metin)
            dosya = _dosya_adi(k["ad"])
            (SAYFA_KLASORU / dosya).write_text(f"KAYNAK: {k['ad']}\nADRES: {k['url']}\n\n{metin}\n",
                                               encoding="utf-8")
            kayit["dosya"] = dosya
            kayit["kisaltildi"] = kisaldi
            log(f"✓ {k['ad']}: {len(metin)} karakter → {dosya}")
        else:
            log(f"✗ {k['ad']}: {hata}")
        durum["kaynaklar"].append(kayit)
    (SAYFA_KLASORU / "durum.json").write_text(json.dumps(durum, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8")
    okunan = sum(1 for d in durum["kaynaklar"] if d["dosya"])
    print(f"\n{okunan} / {len(KAYNAKLAR)} kaynak okundu.")
    return 0


def sadece_kaynaklar() -> int:
    okunamayan = 0
    sonuc = cekici.toplu_oku([k["url"] for k in KAYNAKLAR])
    for k in KAYNAKLAR:
        metin, hata = sonuc[k["url"]]
        if hata:
            okunamayan += 1
            log(f"✗ {k['ad']}: {hata}")
        else:
            log(f"✓ {k['ad']}: {len(metin)} karakter")
    print(f"\nOkunamayan: {okunamayan} / {len(KAYNAKLAR)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Ankara Radar")
    grup = ap.add_mutually_exclusive_group(required=True)
    grup.add_argument("--isle", type=Path, metavar="HAM_DOSYA", help="Ham dosyayı işle ve özeti gönder")
    grup.add_argument("--kontrol", type=Path, metavar="HAM_DOSYA", help="Ham dosyanın biçimini denetle")
    grup.add_argument("--nobetci", action="store_true", help="Bugünün taraması geldi mi bak")
    grup.add_argument("--sadece-kaynaklar", action="store_true", help="Siteler okunuyor mu dene")
    grup.add_argument("--sayfalari-indir", action="store_true", help="Sabit kaynakları veri/sayfalar/'a indir")
    ap.add_argument("--deneme", action="store_true", help="Telegram'a gönderme, ekrana yaz")
    args = ap.parse_args()
    env_dosyasini_yukle()

    if args.isle:
        return isle(args.isle, args.deneme)
    if args.kontrol:
        return kontrol(args.kontrol)
    if args.nobetci:
        return nobetci()
    if args.sayfalari_indir:
        return sayfalari_indir()
    return sadece_kaynaklar()


if __name__ == "__main__":
    sys.exit(main())
