"""
VERİTABANI — ilanların biriktiği JSON dosyaları.

veri/ilanlar.json : hâlâ geçerli ilanlar
veri/arsiv.json   : tarihi geçmiş ilanlar (silinmez, buraya taşınır)

Aynı ilan farklı haftalarda ya da farklı kaynaklardan tekrar gelirse birleştirilir:
aynı link ya da aynı bölümde çok benzer başlık = aynı ilan.
"""
import base64
import hashlib
import json
from datetime import date, timedelta
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from tarih_dogrulama import TARIH_ALANLARI, normallestir

VERI_KLASORU = Path(__file__).parent / "veri"
ILANLAR = VERI_KLASORU / "ilanlar.json"
ARSIV = VERI_KLASORU / "arsiv.json"

# Hiç tarihi olmayan bir ilan bu kadar gün boyunca hiç görülmezse arşive gider.
GORULMEDEN_ARSIV_GUN = 28


def yukle(yol: Path) -> list[dict]:
    if not yol.exists():
        return []
    return json.loads(yol.read_text(encoding="utf-8"))


def kaydet(yol: Path, ilanlar: list[dict]) -> None:
    yol.parent.mkdir(exist_ok=True)
    yol.write_text(json.dumps(ilanlar, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def link_normal(url: str) -> str:
    try:
        p = urlsplit(url.strip())
        yol = p.path.rstrip("/")
        return urlunsplit(("", p.netloc.lower().removeprefix("www."), yol, "", ""))
    except ValueError:
        return url.strip().lower()


def kimlik_uret(ilan: dict) -> str:
    """İlana 5 karakterlik kısa bir kod verir (ör. K3F9A). Aynı link hep aynı kodu alır."""
    anahtar = link_normal(ilan.get("link", "")) + "|" + normallestir(ilan.get("baslik", ""))
    ozet = hashlib.sha1(anahtar.encode()).digest()
    return base64.b32encode(ozet).decode()[:5]


def _ayni_mi(a: dict, b: dict) -> bool:
    la, lb = link_normal(a.get("link", "")), link_normal(b.get("link", ""))
    # Linkler aynıysa ve link bir ana sayfa değilse ("//site.com/ilan-adi" gibi) aynı ilandır
    if la and la == lb and len(la.split("/")) > 3:
        return SequenceMatcher(None, normallestir(a["baslik"]), normallestir(b["baslik"])).ratio() > 0.5
    if a.get("bolum") != b.get("bolum"):
        return False
    return SequenceMatcher(None, normallestir(a["baslik"]), normallestir(b["baslik"])).ratio() >= 0.85


def _alanlari_birlestir(eski: dict, yeni: dict) -> None:
    eski_dog = set(eski.get("dogrulanamadi", []))
    yeni_dog = set(yeni.get("dogrulanamadi", []))
    sonuc_dog = set()
    for alan in TARIH_ALANLARI:
        e, y = eski.get(alan), yeni.get(alan)
        e_dogru = e and alan not in eski_dog
        y_dogru = y and alan not in yeni_dog
        # Yeni değer alınır; tek istisna: eski değer doğrulanmışken yenisi doğrulanamamışsa.
        if y and not (e_dogru and not y_dogru):
            eski[alan] = y
            if not y_dogru:
                sonuc_dog.add(alan)
        elif e and not e_dogru:
            sonuc_dog.add(alan)
    eski["dogrulanamadi"] = sorted(sonuc_dog)
    for alan in ["aciklama", "yer", "ucret", "kimler"]:
        if yeni.get(alan) and not eski.get(alan):
            eski[alan] = yeni[alan]


def birlestir(mevcut: list[dict], yeniler: list[dict], bugun: date) -> int:
    """
    Yeni bulunan ilanları mevcut listeye ekler ya da var olanlarla birleştirir.
    'mevcut' listesi yerinde değişir. Dönüş: gerçekten yeni olan ilan sayısı.
    """
    bugun_s = bugun.isoformat()
    yeni_sayisi = 0
    for y in yeniler:
        eslesen = next((m for m in mevcut if _ayni_mi(m, y)), None)
        if eslesen:
            _alanlari_birlestir(eslesen, y)
            eslesen["son_gorulme"] = bugun_s
            continue
        y = dict(y)
        y["id"] = kimlik_uret(y)
        while any(m["id"] == y["id"] for m in mevcut):  # çok küçük ihtimal ama kod çakışmasın
            y["id"] = kimlik_uret({**y, "baslik": y["baslik"] + "*"})
        y["ilk_gorulme"] = bugun_s
        y["son_gorulme"] = bugun_s
        y["takip"] = False
        mevcut.append(y)
        yeni_sayisi += 1
    return yeni_sayisi


def gecmis_mi(ilan: dict, bugun: date) -> bool:
    tarihler = [ilan.get(a) for a in ("son_basvuru", "etkinlik_tarihi", "sergi_bitis") if ilan.get(a)]
    if tarihler:
        return max(tarihler) < bugun.isoformat()
    son = date.fromisoformat(ilan.get("son_gorulme", bugun.isoformat()))
    return bugun - son > timedelta(days=GORULMEDEN_ARSIV_GUN)


def arsivle(ilanlar: list[dict], arsiv: list[dict], bugun: date) -> tuple[list[dict], int]:
    kalan, giden = [], 0
    for ilan in ilanlar:
        if gecmis_mi(ilan, bugun):
            ilan["arsive_alinma"] = bugun.isoformat()
            arsiv.append(ilan)
            giden += 1
        else:
            kalan.append(ilan)
    return kalan, giden
