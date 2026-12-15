"""
ÖZET — haftalık Telegram mesajını ve ekteki tam listeyi (HTML dosyası) hazırlar ve gönderir.

Mesajın sırası:
  1. 🔥 Bu hafta kaçırma  (7 gün içindeki son başvuru / bilet satışı / sergi son günü / etkinlik)
  2. Beş bölüm, her birinden en fazla 5 ilan (yalnızca tarihi olanlar)
  3. 📌 Tarihi belli değil: tarihsiz ilanların tek satırlık listesi
  4. ⚠️ Okunamayan kaynaklar ve haftanın istatistiği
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


def _tarih_satiri(ilan: dict, alan: str, gun_adi: bool = False) -> str:
    metin = f"{ALAN_ADI[alan]}: {tarih_yaz(ilan[alan], gun_adi)}"
    if alan in ilan.get("dogrulanamadi", []):
        metin += " (doğrulanamadı)"
    return metin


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


def _ilan_blogu(ilan: dict, bugun: date, vurgulu_alan: str | None = None) -> str:
    e = html.escape
    bas = "🆕 " if ilan.get("ilk_gorulme") == bugun.isoformat() else ""
    satirlar = [f"{bas}<b>{e(ilan['baslik'])}</b>"]
    if ilan.get("ankara_disi"):
        satirlar.append("📍 <i>Ankara dışı ama değerli</i>")
    tarihler = []
    for alan in ALAN_ADI:
        if ilan.get(alan) and (vurgulu_alan is None or alan == vurgulu_alan):
            tarihler.append(_tarih_satiri(ilan, alan, gun_adi=vurgulu_alan is not None))
    if not tarihler and vurgulu_alan is None:
        tarihler.append("Tarih: belirtilmemiş")
    bilgi = tarihler + [x for x in [ilan.get("yer"), ilan.get("ucret")] if x]
    satirlar.append(e(" · ".join(bilgi)))
    satirlar.append(f'<a href="{e(ilan["link"], quote=True)}">İlana git</a> · kod: <code>{ilan["id"]}</code>')
    return "\n".join(satirlar)


def telegram_metni(ilanlar: list[dict], bugun: date, okunamayanlar: list[tuple[str, str]],
                   istatistik: dict) -> list[str]:
    """Mesajı parçalar halinde döndürür (her parça Telegram sınırının altında)."""
    bloklar: list[str] = [f"📡 <b>Ankara Radar</b> — {tarih_yaz(bugun.isoformat())}"]

    # 1. Bu hafta kaçırma
    acil = []
    for ilan in ilanlar:
        yakin = _yakin_tarih(ilan, bugun)
        if yakin:
            acil.append((yakin, ilan))
    acil.sort(key=lambda x: x[0][0])
    acil_idler = {i["id"] for _, i in acil}
    bloklar.append("🔥 <b>BU HAFTA KAÇIRMA</b>")
    if acil:
        bloklar += [_ilan_blogu(i, bugun, vurgulu_alan=alan) for (_, alan), i in acil]
    else:
        bloklar.append("Önümüzdeki 7 günde son tarihi olan ilan yok.")

    # 2. Bölümler
    for kod, bolum in ayarlar.BOLUMLER.items():
        bu_bolum = [i for i in ilanlar
                    if i.get("bolum") == kod and i["id"] not in acil_idler and tarihli_mi(i)]
        bu_bolum.sort(key=lambda i: _siralama_anahtari(i, bugun))
        bloklar.append(f"<b>{bolum['ad']}</b> ({len(bu_bolum)})")
        if not bu_bolum:
            bloklar.append("Şu an bu bölümde (başka) ilan yok.")
        bloklar += [_ilan_blogu(i, bugun) for i in bu_bolum[:BOLUM_BASINA]]
        if len(bu_bolum) > BOLUM_BASINA:
            bloklar.append(f"<i>+{len(bu_bolum) - BOLUM_BASINA} ilan daha → ekteki dosyada</i>")

    # 3. Tarihi belli olmayanlar: kısa, tek satırlık liste
    tarihsiz = [i for i in ilanlar if not tarihli_mi(i)]
    if tarihsiz:
        sira = list(ayarlar.BOLUMLER)
        tarihsiz.sort(key=lambda i: (i.get("ilk_gorulme") != bugun.isoformat(), sira.index(i["bolum"])))
        satirlar = []
        for i in tarihsiz[:TARIHSIZ_SINIR]:
            simge = ayarlar.BOLUMLER[i["bolum"]]["ad"].split()[0]
            yeni = "🆕 " if i.get("ilk_gorulme") == bugun.isoformat() else ""
            disari = " 📍" if i.get("ankara_disi") else ""
            satirlar.append(f'• {simge} {yeni}<a href="{html.escape(i["link"], quote=True)}">'
                            f'{html.escape(i["baslik"])}</a>{disari}')
        if len(tarihsiz) > TARIHSIZ_SINIR:
            satirlar.append(f"<i>+{len(tarihsiz) - TARIHSIZ_SINIR} ilan daha → ekteki dosyada</i>")
        bloklar.append(f"📌 <b>Tarihi belli değil</b> ({len(tarihsiz)})\n" + "\n".join(satirlar))

    # 4. Sorunlar ve istatistik
    if okunamayanlar:
        bloklar.append("⚠️ <b>Okunamayan kaynaklar</b>\n" + "\n".join(
            f"• {html.escape(ad)} — {html.escape(neden)}" for ad, neden in okunamayanlar))
    bloklar.append(
        f"🔎 {istatistik['yeni']} yeni ilan, {istatistik['toplam']} aktif ilan, "
        f"{istatistik['arsiv']} ilan arşive gitti, {istatistik['arama']} web araması."
    )

    # Parçalara böl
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
