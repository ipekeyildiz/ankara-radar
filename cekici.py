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
