"""
ÇEKİCİ — bir web sayfasını indirip düz metne çevirir.

Bağlantıları kaybetmemek için her linki metnin içine "yazı (adres)" biçiminde koyar;
böylece Claude her ilanın kendi sayfasının adresini görebilir.
"""
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

TARAYICI_BASLIKLARI = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/130 Safari/537.36"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
}

# Bundan kısa metin dönen sayfa büyük ihtimalle içeriğini JavaScript ile yüklüyor.
EN_AZ_METIN = 500
# Claude'a gönderilecek en uzun metin (karakter). Daha uzunsa kısaltılır ve bu kaydedilir.
EN_FAZLA_METIN = 60_000


def html_to_metin(html: bytes | str, taban_url: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for etiket in soup(["script", "style", "noscript", "svg", "iframe"]):
        etiket.decompose()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith(("javascript:", "mailto:", "tel:", "#")):
            continue
        yazi = a.get_text(" ", strip=True)
        if yazi:
            a.replace_with(f"{yazi} ({urljoin(taban_url, href)})")
    metin = soup.get_text("\n")
    satirlar = [" ".join(s.split()) for s in metin.splitlines()]
    return "\n".join(s for s in satirlar if s)


def _meta_yonlendirme(html: bytes, taban_url: str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    meta = soup.find("meta", attrs={"http-equiv": re.compile("refresh", re.I)})
    if meta and "url=" in meta.get("content", "").lower():
        hedef = meta["content"].split("=", 1)[1].strip(" '\"")
        if hedef and "%" not in hedef and "{" not in hedef:
            return urljoin(taban_url, hedef)
    return None


def sayfa_oku(url: str) -> tuple[str | None, str | None]:
    """
    Sayfayı okur. Dönüş: (metin, hata).
    Başarılıysa hata None olur; başarısızsa metin None olur ve hata nedenini söyler.
    """
    try:
        r = requests.get(url, headers=TARAYICI_BASLIKLARI, timeout=25)
        if r.status_code >= 400:
            return None, f"site {r.status_code} hatası verdi"
        yonlendirme = _meta_yonlendirme(r.content, r.url)
        if yonlendirme and yonlendirme != r.url:
            r = requests.get(yonlendirme, headers=TARAYICI_BASLIKLARI, timeout=25)
            if r.status_code >= 400:
                return None, f"site {r.status_code} hatası verdi"
        metin = html_to_metin(r.content, r.url)
    except requests.exceptions.SSLError:
        return None, "sitenin güvenlik sertifikası doğrulanamadı"
    except requests.exceptions.Timeout:
        return None, "site zamanında cevap vermedi"
    except requests.exceptions.RequestException as e:
        return None, f"bağlantı kurulamadı ({type(e).__name__})"
    if len(metin) < EN_AZ_METIN:
        return None, "sayfa neredeyse boş geldi (içerik JavaScript ile yükleniyor olabilir)"
    return metin, None


def kisalt(metin: str) -> tuple[str, bool]:
    if len(metin) <= EN_FAZLA_METIN:
        return metin, False
    return metin[:EN_FAZLA_METIN], True


# ---------------------------------------------------------------------------
# Gerçek tarayıcıyla okuma (yedek yol)
#   Bazı siteler içeriğini JavaScript ile yüklüyor, bazılarının sertifika zinciri eksik.
#   Düz okuma başarısız olunca sayfa, görünmez bir Chromium tarayıcısında açılıp okunur.
#   Playwright kurulu değilse bu adım sessizce atlanır.
# ---------------------------------------------------------------------------
TARAYICI_BEKLEME_MS = 4000  # sayfa yüklendikten sonra JavaScript'in içeriği getirmesi için bekleme


def tarayici_ile_oku(urller: list[str]) -> dict[str, tuple[str | None, str | None]]:
    """Adres listesini tek bir tarayıcıyla sırayla açar. Dönüş: {url: (metin, hata)}."""
    sonuc: dict[str, tuple[str | None, str | None]] = {}
    if not urller:
        return sonuc
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {u: (None, "tarayıcı yedeği kurulu değil") for u in urller}
    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        # Yalnızca herkese açık sayfaları okuyoruz; eksik sertifika zinciri okumayı engellemesin.
        baglam = tarayici.new_context(locale="tr-TR", ignore_https_errors=True,
                                      user_agent=TARAYICI_BASLIKLARI["User-Agent"])
        for url in urller:
            sayfa = baglam.new_page()
            try:
                yanit = sayfa.goto(url, wait_until="load", timeout=45_000)
                sayfa.wait_for_timeout(TARAYICI_BEKLEME_MS)
                if yanit is not None and yanit.status >= 400:
                    sonuc[url] = (None, f"site {yanit.status} hatası verdi")
                else:
                    metin = html_to_metin(sayfa.content(), sayfa.url)
                    if len(metin) < EN_AZ_METIN:
                        sonuc[url] = (None, "sayfa tarayıcıyla da boş geldi")
                    else:
                        sonuc[url] = (metin, None)
            except Exception as e:  # zaman aşımı, adres bulunamadı vb.
                sonuc[url] = (None, f"tarayıcıyla da açılamadı ({str(e).splitlines()[0][:80]})")
            finally:
                sayfa.close()
        tarayici.close()
    return sonuc


def toplu_oku(urller: list[str], es_zamanli: int = 6,
              hep_tarayici: set[str] | None = None) -> dict[str, tuple[str | None, str | None]]:
    """Önce hızlı düz okuma; olmayanları (ve hep_tarayici'dakileri) tarayıcıyla okur."""
    from concurrent.futures import ThreadPoolExecutor
    urller = list(dict.fromkeys(urller))
    hep_tarayici = hep_tarayici or set()
    with ThreadPoolExecutor(max_workers=es_zamanli) as havuz:
        sonuc = dict(zip(urller, havuz.map(sayfa_oku, urller)))
    tekrar = [u for u, (metin, hata) in sonuc.items()
              if u in hep_tarayici or (not metin and "404" not in (hata or ""))]
    for url, (metin, hata) in tarayici_ile_oku(tekrar).items():
        if metin:
            sonuc[url] = (metin, None)
        elif sonuc[url][0]:
            pass  # tarayıcı başarısız ama düz okuma bir şey getirmişti: onu koru
        elif hata != "tarayıcı yedeği kurulu değil":
            sonuc[url] = (None, f"{sonuc[url][1]}; {hata}")
    return sonuc
