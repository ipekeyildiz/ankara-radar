"""
TARİH DOĞRULAMA — hiçbir tarih uydurulmasın diye.

Claude bir ilan için "son başvuru 15 Ocak 2027" dediğinde, bu tarihin ilan sayfasının
metninde gerçekten yazıp yazmadığına bakarız (15 Ocak, 15.01.2027, 2027-01-15,
January 15 ... gibi biçimlerin hepsi denenir). Bulunamazsa o alan "doğrulanamadı" olarak işaretlenir.
"""
import re
from datetime import date

AYLAR_TR = ["ocak", "subat", "mart", "nisan", "mayis", "haziran",
            "temmuz", "agustos", "eylul", "ekim", "kasim", "aralik"]
AYLAR_EN = ["january", "february", "march", "april", "may", "june",
            "july", "august", "september", "october", "november", "december"]
AYLAR_DE = ["januar", "februar", "marz", "april", "mai", "juni",
            "juli", "august", "september", "oktober", "november", "dezember"]

_TR_HARF = str.maketrans("çğıöşüâîûÇĞİIÖŞÜ", "cgiosuaiucgiiosu")


def normallestir(metin: str) -> str:
    """Türkçe harfleri sadeleştirir, küçük harfe çevirir, boşlukları teke indirir."""
    metin = metin.translate(_TR_HARF).lower().replace("ä", "a")
    return " ".join(metin.split())


def _desenler(t: date) -> list[str]:
    g, a, y = t.day, t.month, t.year
    ay_adlari = [AYLAR_TR[a - 1], AYLAR_EN[a - 1], AYLAR_EN[a - 1][:3], AYLAR_DE[a - 1]]
    gun = rf"0?{g}"
    desenler = [
        rf"\b{y}-{a:02d}-{g:02d}\b",                       # 2027-01-15
        rf"\b{gun}\s*[./-]\s*0?{a}\s*[./-]\s*({y}|{y % 100})\b",  # 15.01.2027 / 15/1/27
    ]
    for ad in ay_adlari:
        desenler += [
            rf"\b{gun}(\.|st|nd|rd|th)?\s+{ad}\b",            # 15 ocak / 15th january / 15. januar
            rf"\b{ad}\.?\s+{gun}(st|nd|rd|th)?\b",            # january 15
            rf"\b{gun}\s*[-–]\s*\d{{1,2}}\s+{ad}\b",          # 15-17 ocak (aralığın başı)
            rf"\b\d{{1,2}}\s*[-–]\s*{gun}\s+{ad}\b",          # 13-15 ocak (aralığın sonu)
        ]
    return desenler


def tarih_metinde_var_mi(iso_tarih: str, metin_normal: str) -> bool:
    try:
        t = date.fromisoformat(iso_tarih)
    except (TypeError, ValueError):
        return False
    return any(re.search(d, metin_normal) for d in _desenler(t))


TARIH_ALANLARI = ["son_basvuru", "etkinlik_tarihi", "sergi_bitis", "bilet_satis"]


def ilani_dogrula(ilan: dict, kanit_metinleri: list[str]) -> None:
    """
    İlandaki her tarih alanını verilen metinlerde arar.
    Bulunamayanları ilan["dogrulanamadi"] listesine ekler (ilan yerinde değişir).
    """
    normal = [normallestir(m) for m in kanit_metinleri if m]
    dogrulanamadi = []
    for alan in TARIH_ALANLARI:
        deger = ilan.get(alan)
        if not deger:
            continue
        try:
            date.fromisoformat(deger)
        except ValueError:
            ilan[alan] = None  # bozuk tarih biçimi: hiç yazmamak, uydurmaktan iyidir
            continue
        if not any(tarih_metinde_var_mi(deger, m) for m in normal):
            dogrulanamadi.append(alan)
    ilan["dogrulanamadi"] = dogrulanamadi
