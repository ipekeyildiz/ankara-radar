"""
ÖZET — haftalık Telegram mesajını ve ekteki tam listeyi (HTML dosyası) hazırlar ve gönderir.

Mesajın sırası:
  0. Başlık + tek satır özet (kaç ilan, kaç yeni, kaçının son günü bu hafta)
  1. 🔥 Bu hafta kaçırma  (7 gün içindeki son başvuru / bilet satışı / sergi son günü / etkinlik)
  2. Beş bölüm, her birinden en fazla 5 ilan (yalnızca tarihi olanlar); boş bölümler tek satırda
  3. 📌 Tarihi belli değil — katlanır kutu
  4. ⚠️ Okunamayan kaynaklar — tek satır, yalnızca adlar
  5. Dipnot: işaretlerin anlamı ve istatistik
"""
import html
import os
from datetime import date, timedelta
from pathlib import Path

import requests

import ayarlar

BOLUM_BASINA = 5
TARIHSIZ_SINIR = 12  # "Tarihi belli değil" listesinde Telegram'da gösterilecek en fazla ilan
TELEGRAM_SINIR = 3900  # Telegram'ın 4096 karakter sınırının biraz altı

AYLAR = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]
GUNLER = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]

ALAN_ADI = {
    "son_basvuru": "Son başvuru",
    "bilet_satis": "Bilet satışı başlıyor",
    "sergi_bitis": "Sergi son gün",
    "etkinlik_tarihi": "Etkinlik",
}


def tarih_yaz(iso: str, gun_adi: bool = False) -> str:
    t = date.fromisoformat(iso)
    metin = f"{t.day} {AYLAR[t.month - 1]} {t.year}"
    return f"{metin} {GUNLER[t.weekday()]}" if gun_adi else metin


def tarihli_mi(ilan: dict) -> bool:
    """İlanda son başvuru / etkinlik / sergi bitişi / bilet satışı tarihlerinden en az biri var mı?"""
    return any(ilan.get(a) for a in ALAN_ADI)


def _yakin_tarih(ilan: dict, bugun: date, gun: int = 7) -> tuple[str, str] | None:
    """İlanın önümüzdeki 'gun' gün içindeki en erken önemli tarihini döndürür."""
    sinir = (bugun + timedelta(days=gun)).isoformat()
    adaylar = [(ilan[a], a) for a in ALAN_ADI if ilan.get(a) and bugun.isoformat() <= ilan[a] <= sinir]
    return min(adaylar) if adaylar else None


def _siralama_anahtari(ilan: dict, bugun: date):
    yeni = ilan.get("ilk_gorulme") == bugun.isoformat()
    gelecek = [ilan[a] for a in ALAN_ADI if ilan.get(a) and ilan[a] >= bugun.isoformat()]
    return (not yeni, min(gelecek) if gelecek else "9999")


# ---------------------------------------------------------------------------
# Telegram mesajı — sade biçim
#   • Her ilan 2 satır: başlık (tıklanabilir) + tek satır ayrıntı
#   • Kalan gün sayısı yazılır ("12 gün kaldı"), yıl yalnızca uzak tarihlerde yazılır
#   • Doğrulanamayan tarih kısa bir "⚠︎" ile işaretlenir; anlamı mesajın sonunda bir kez açıklanır
#   • Tarihsizler katlanır kutuda (dokununca açılır); okunamayan kaynaklar tek kısa satırda
# ---------------------------------------------------------------------------
KISA_ALAN = {
    "son_basvuru": "Son başvuru",
    "bilet_satis": "Bilet satışı",
    "sergi_bitis": "Sergi son gün",
    "etkinlik_tarihi": "Etkinlik",
}
UZUN_GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
UZUN_AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
              "Eylül", "Ekim", "Kasım", "Aralık"]
DOGRULANAMADI = "⚠︎"


def _kisa_tarih(iso: str, bugun: date) -> str:
    t = date.fromisoformat(iso)
    metin = f"{t.day} {AYLAR[t.month - 1]}"
    return metin + (f" {t.year}" if (t - bugun).days > 300 else "")


def _kalan(iso: str, bugun: date) -> str:
    gun = (date.fromisoformat(iso) - bugun).days
    if gun == 0:
        return "bugün"
    if gun == 1:
        return "yarın"
    return f"{gun} gün kaldı" if 0 < gun <= 45 else ""


def _kisalt(metin: str | None, n: int = 32) -> str | None:
    if not metin:
        return None
    return metin if len(metin) <= n else metin[: n - 1].rstrip() + "…"


def _baslik_satiri(ilan: dict, bugun: date, on_ek: str = "•") -> str:
    e = html.escape
    yeni = " 🆕" if ilan.get("ilk_gorulme") == bugun.isoformat() else ""
    disari = " 📍" if ilan.get("ankara_disi") else ""
    return f'{on_ek} <a href="{e(ilan["link"], quote=True)}"><b>{e(ilan["baslik"])}</b></a>{yeni}{disari}'


def _ayrinti_satiri(ilan: dict, bugun: date, sadece_alan: str | None = None) -> str:
    parcalar = []
    gelecek = sorted((ilan[a], a) for a in ALAN_ADI if ilan.get(a) and ilan[a] >= bugun.isoformat())
    ilk = gelecek[0][1] if gelecek else None
    for alan in ALAN_ADI:
        if not ilan.get(alan) or (sadece_alan and alan != sadece_alan):
            continue
        p = f"{KISA_ALAN[alan]} {_kisa_tarih(ilan[alan], bugun)}"
        if alan in ilan.get("dogrulanamadi", []):
            p += f" {DOGRULANAMADI}"
        if alan == ilk and not sadece_alan and _kalan(ilan[alan], bugun):
            p += f" ({_kalan(ilan[alan], bugun)})"
        parcalar.append(p)
    parcalar += [x for x in [_kisalt(ilan.get("yer")), _kisalt(ilan.get("ucret"), 28)] if x]
    return "      " + html.escape(" · ".join(parcalar))


def telegram_metni(ilanlar: list[dict], bugun: date, okunamayanlar: list[tuple[str, str]],
                   istatistik: dict) -> list[str]:
    """Mesajı parçalar halinde döndürür (her parça Telegram sınırının altında)."""
    e = html.escape
    acil = sorted(((y, i) for i in ilanlar if (y := _yakin_tarih(i, bugun))), key=lambda x: x[0][0])
    acil_idler = {i["id"] for _, i in acil}
    tarihsiz = [i for i in ilanlar if not tarihli_mi(i)]
    yeni_sayi = sum(1 for i in ilanlar if i.get("ilk_gorulme") == bugun.isoformat())

    # Başlık ve tek satırlık özet
    ozet_satiri = [f"{len(ilanlar)} ilan", f"{yeni_sayi} yeni"]
    if acil:
        ozet_satiri.append(f"{len(acil)} tanesinin son günü bu hafta")
    bloklar = [f"📡 <b>Ankara Radar</b>\n{bugun.day} {UZUN_AYLAR[bugun.month - 1]} "
               f"{UZUN_GUNLER[bugun.weekday()]} · " + " · ".join(ozet_satiri)]

    # 1. Bu hafta kaçırma
    if acil:
        satirlar = ["🔥 <b>BU HAFTA KAÇIRMA</b>"]
        for (tarih, alan), i in acil:
            t = date.fromisoformat(tarih)
            ne_zaman = _kalan(tarih, bugun).capitalize() if (t - bugun).days <= 1 else UZUN_GUNLER[t.weekday()]
            satirlar.append(_baslik_satiri(i, bugun, on_ek=f"⏰ <b>{ne_zaman}</b> ·"))
            satirlar.append(_ayrinti_satiri(i, bugun, sadece_alan=alan))
        bloklar.append("\n".join(satirlar))
    else:
        bloklar.append("🔥 <b>BU HAFTA KAÇIRMA</b>\nÖnümüzdeki 7 günde son tarih yok. 🙂")

    # 2. Bölümler (yalnızca tarihi olanlar; boş bölüm tek satır)
    bos = []
    for kod, bolum in ayarlar.BOLUMLER.items():
        bu = [i for i in ilanlar if i.get("bolum") == kod and i["id"] not in acil_idler and tarihli_mi(i)]
        if not bu:
            bos.append(bolum["ad"])
            continue
        bu.sort(key=lambda i: _siralama_anahtari(i, bugun))
        satirlar = [f"<b>{bolum['ad']}</b>  <i>({len(bu)})</i>"]
        for i in bu[:BOLUM_BASINA]:
            satirlar.append(_baslik_satiri(i, bugun))
            satirlar.append(_ayrinti_satiri(i, bugun))
        if len(bu) > BOLUM_BASINA:
            satirlar.append(f"<i>   +{len(bu) - BOLUM_BASINA} ilan daha ekteki dosyada</i>")
        bloklar.append("\n".join(satirlar))
    if bos:
        bloklar.append("<i>Bu hafta tarihli ilan yok: " + e(", ".join(bos)) + "</i>")

    # 3. Tarihi belli değil — katlanır kutu
    if tarihsiz:
        sira = list(ayarlar.BOLUMLER)
        tarihsiz.sort(key=lambda i: (i.get("ilk_gorulme") != bugun.isoformat(), sira.index(i["bolum"])))
        satirlar = []
        for i in tarihsiz[:TARIHSIZ_SINIR]:
            simge = ayarlar.BOLUMLER[i["bolum"]]["ad"].split()[0]
            disari = " 📍" if i.get("ankara_disi") else ""
            satirlar.append(f'{simge} <a href="{e(i["link"], quote=True)}">{e(i["baslik"])}</a>{disari}')
        if len(tarihsiz) > TARIHSIZ_SINIR:
            satirlar.append(f"+{len(tarihsiz) - TARIHSIZ_SINIR} ilan daha ekteki dosyada")
        bloklar.append(f"📌 <b>Tarihi belli değil</b>  <i>({len(tarihsiz)}, açmak için dokun)</i>\n"
                       f"<blockquote expandable>" + "\n".join(satirlar) + "</blockquote>")

    # 4. Okunamayan kaynaklar — tek kısa satır (ayrıntısı veri/son_calisma.json'da)
    if okunamayanlar:
        kritik = [f"<b>{e(ad)}</b>: {e(neden)}" for ad, neden in okunamayanlar if ad.startswith("⛔")]
        adlar = [e(ad) for ad, _ in okunamayanlar if not ad.startswith("⛔")]
        if kritik:
            bloklar.append("\n".join(kritik))
        if adlar:
            bloklar.append(f"<i>⚠️ Bu hafta okunamadı: {', '.join(adlar)}</i>")

    # 5. Dipnot
    dipnot = []
    if any(i.get("dogrulanamadi") for i in ilanlar):
        dipnot.append(f"{DOGRULANAMADI} = tarih ilan sayfasında doğrulanamadı, başvurmadan önce kontrol et")
    dipnot.append("📍 = Ankara dışı ama değerli · 🆕 = bu hafta eklendi")
    dipnot.append(f"🔎 {istatistik['arama']} web araması · {istatistik['arsiv']} ilan arşive gitti · "
                  "tam liste ekteki dosyada")
    bloklar.append("<i>" + e("\n".join(dipnot)) + "</i>")

    # Parçalara böl (bir blok hiçbir zaman ikiye bölünmez)
    parcalar, simdiki = [], ""
    for blok in bloklar:
        if len(simdiki) + len(blok) + 2 > TELEGRAM_SINIR and simdiki:
            parcalar.append(simdiki)
            simdiki = ""
        simdiki += ("\n\n" if simdiki else "") + blok
    if simdiki:
        parcalar.append(simdiki)
    return parcalar


def html_rapor(ilanlar: list[dict], bugun: date, yol: Path) -> Path:
    """Tüm aktif ilanların tam listesini telefonda rahat okunacak bir HTML dosyasına yazar."""
    e = html.escape
    parcalar = [f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ankara Radar — {tarih_yaz(bugun.isoformat())}</title>
<style>
body{{font-family:-apple-system,system-ui,sans-serif;max-width:760px;margin:0 auto;padding:16px;line-height:1.45;color:#1d1d1f}}
h1{{font-size:1.4em}} h2{{margin-top:2em;border-bottom:2px solid #eee;padding-bottom:4px}}
.ilan{{border:1px solid #e5e5e5;border-radius:10px;padding:10px 14px;margin:10px 0}}
.baslik{{font-weight:600}} .kucuk{{color:#555;font-size:.92em}} .uyari{{color:#b45309}}
.etiket{{display:inline-block;font-size:.8em;padding:1px 7px;border-radius:6px;background:#eef;margin-right:4px}}
</style></head><body><h1>📡 Ankara Radar — {tarih_yaz(bugun.isoformat())}</h1>"""]
    def kart(i: dict) -> str:
        etiketler = ""
        if i.get("ilk_gorulme") == bugun.isoformat():
            etiketler += '<span class="etiket">🆕 yeni</span>'
        if i.get("ankara_disi"):
            etiketler += '<span class="etiket">📍 Ankara dışı ama değerli</span>'
        if not tarihli_mi(i):
            etiketler += f'<span class="etiket">{e(ayarlar.BOLUMLER[i["bolum"]]["ad"])}</span>'
        tarihler = []
        for alan in ALAN_ADI:
            if i.get(alan):
                t = e(f"{ALAN_ADI[alan]}: {tarih_yaz(i[alan])}")
                if alan in i.get("dogrulanamadi", []):
                    t += ' <span class="uyari">(doğrulanamadı)</span>'
                tarihler.append(t)
        ek = [e(x) for x in [i.get("yer"), i.get("ucret"), i.get("kimler")] if x]
        return (f'<div class="ilan">{etiketler}<div class="baslik">{e(i["baslik"])}</div>'
                f'<div>{e(i.get("aciklama") or "")}</div>'
                f'<div class="kucuk">{" · ".join(tarihler) or "Tarih belirtilmemiş"}</div>'
                f'<div class="kucuk">{" · ".join(ek)}</div>'
                f'<div class="kucuk"><a href="{e(i["link"], quote=True)}">İlana git</a> · '
                f'kaynak: {e(i.get("kaynak") or "")} · kod: {i["id"]}</div></div>')

    for kod, bolum in ayarlar.BOLUMLER.items():
        bu = sorted([i for i in ilanlar if i.get("bolum") == kod and tarihli_mi(i)],
                    key=lambda i: _siralama_anahtari(i, bugun))
        parcalar.append(f"<h2>{e(bolum['ad'])} ({len(bu)})</h2>")
        parcalar += [kart(i) for i in bu]
    tarihsiz = [i for i in ilanlar if not tarihli_mi(i)]
    if tarihsiz:
        sira = list(ayarlar.BOLUMLER)
        tarihsiz.sort(key=lambda i: (i.get("ilk_gorulme") != bugun.isoformat(), sira.index(i["bolum"])))
        parcalar.append(f"<h2>📌 Tarihi belli değil ({len(tarihsiz)})</h2>")
        parcalar += [kart(i) for i in tarihsiz]
    parcalar.append("</body></html>")
    yol.parent.mkdir(exist_ok=True)
    yol.write_text("\n".join(parcalar), encoding="utf-8")
    return yol


# ---------------------------------------------------------------------------
# Telegram'a gönderme
# ---------------------------------------------------------------------------
def _telegram_bilgileri() -> tuple[str, str] | None:
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    return (token, chat) if token and chat else None


def telegrama_gonder(parcalar: list[str], rapor: Path | None) -> None:
    bilgi = _telegram_bilgileri()
    if not bilgi:
        raise RuntimeError("TELEGRAM_BOT_TOKEN veya TELEGRAM_CHAT_ID tanımlı değil")
    token, chat = bilgi
    taban = f"https://api.telegram.org/bot{token}"
    for parca in parcalar:
        r = requests.post(f"{taban}/sendMessage", timeout=30, data={
            "chat_id": chat, "text": parca, "parse_mode": "HTML",
            "disable_web_page_preview": "true"})
        if not r.ok:
            raise RuntimeError(f"Telegram mesajı gönderilemedi: {r.status_code} {r.text[:200]}")
    if rapor is None:
        return
    with open(rapor, "rb") as f:
        r = requests.post(f"{taban}/sendDocument", timeout=60,
                          data={"chat_id": chat, "caption": "Tam liste (tarayıcıda aç)"},
                          files={"document": (rapor.name, f, "text/html")})
    if not r.ok:
        raise RuntimeError(f"Telegram'a dosya gönderilemedi: {r.status_code} {r.text[:200]}")
