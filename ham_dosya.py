"""
HAM DOSYA — haftalık Claude görevinin yazdığı veri/ham/YYYY-AA-GG.json dosyasını okur ve denetler.

Beklenen biçim (GOREV.md'de de anlatılıyor):
{
  "tarih": "2026-12-21",
  "arama_sayisi": 37,
  "okunamayanlar": [{"kaynak": "Goethe-Institut Ankara", "neden": "sayfa açılmadı"}],
  "ilanlar": [
    {"baslik": "...", "bolum": "yarisma", "aciklama": "...",
     "son_basvuru": "2027-01-15", "etkinlik_tarihi": null, "sergi_bitis": null, "bilet_satis": null,
     "yer": "Online", "ankara_disi": false, "ucret": "Ücretsiz", "kimler": "Lisans öğrencileri",
     "link": "https://...", "kaynak": "Web araması", "kaynak_url": "https://..."}
  ]
}
"""
import json
from datetime import date
from pathlib import Path

import ayarlar
from tarih_dogrulama import TARIH_ALANLARI

METIN_ALANLARI = ["aciklama", "yer", "ucret", "kimler", "kaynak", "kaynak_url"]


def oku(yol: Path) -> tuple[dict, list[str]]:
    """
    Dosyayı okuyup temizler. Dönüş: (temiz veri, sorunlar listesi).
    Bozuk ilanlar atılır, bozuk tarihler boşaltılır; her biri sorunlar listesine yazılır.
    """
    sorunlar: list[str] = []
    try:
        ham = json.loads(Path(yol).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        return {"ilanlar": [], "okunamayanlar": [], "arama_sayisi": 0}, [f"Dosya okunamadı: {e}"]

    temiz = {
        "tarih": ham.get("tarih"),
        "arama_sayisi": ham.get("arama_sayisi") if isinstance(ham.get("arama_sayisi"), int) else 0,
        "okunamayanlar": [],
        "ilanlar": [],
    }
    for o in ham.get("okunamayanlar") or []:
        if isinstance(o, dict) and o.get("kaynak"):
            temiz["okunamayanlar"].append((str(o["kaynak"]), str(o.get("neden") or "nedeni yazılmamış")))

    for n, i in enumerate(ham.get("ilanlar") or [], 1):
        if not isinstance(i, dict):
            sorunlar.append(f"{n}. ilan bir nesne değil, atlandı")
            continue
        baslik = str(i.get("baslik") or "").strip()
        link = str(i.get("link") or "").strip()
        bolum = i.get("bolum")
        if not baslik or not link.startswith(("http://", "https://")):
            sorunlar.append(f"{n}. ilanda başlık ya da geçerli link yok, atlandı")
            continue
        if bolum not in ayarlar.BOLUMLER:
            sorunlar.append(f"{n}. ilanın bölümü geçersiz ({bolum!r}), atlandı")
            continue
        ilan = {"baslik": baslik, "bolum": bolum, "link": link,
                "ankara_disi": bool(i.get("ankara_disi"))}
        for alan in METIN_ALANLARI:
            deger = i.get(alan)
            ilan[alan] = str(deger).strip() if deger not in (None, "") else None
        for alan in TARIH_ALANLARI:
            deger = i.get(alan)
            if deger in (None, ""):
                ilan[alan] = None
                continue
            try:
                date.fromisoformat(str(deger))
                ilan[alan] = str(deger)
            except ValueError:
                sorunlar.append(f"'{baslik[:40]}' → {alan} tarihi YYYY-AA-GG değil ({deger!r}), boş bırakıldı")
                ilan[alan] = None
        ilan["kaynak"] = ilan["kaynak"] or "Web araması"
        temiz["ilanlar"].append(ilan)
    return temiz, sorunlar


if __name__ == "__main__":
    # Kullanım: python3 ham_dosya.py veri/ham/2026-12-21.json
    # (Ek kütüphane gerektirmez; Claude görevi dosyayı göndermeden önce bununla denetler.)
    import sys
    veri, sorunlar = oku(Path(sys.argv[1]))
    print(f"{len(veri['ilanlar'])} geçerli ilan, {len(veri['okunamayanlar'])} okunamayan kaynak, "
          f"{veri['arama_sayisi']} arama.")
    for s in sorunlar:
        print(f"SORUN: {s}")
    print("Dosya geçerli." if not sorunlar else "Sorunları düzeltip tekrar denetle.")
    sys.exit(1 if sorunlar else 0)
