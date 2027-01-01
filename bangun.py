#!/usr/bin/env python3
"""Membangun situs MasHIRO Labs ke folder keluaran/. Hanya memakai pustaka bawaan Python.

  python3 bangun.py                situs siap terbit
  python3 bangun.py --pratinjau    semua laman dalam satu index.html, untuk artifact
  python3 bangun.py --contoh-rilis mengisi data rilis palsu untuk memeriksa tampilan setelah terbit (jangan diterbitkan)
"""
import base64, copy, hashlib, html, json, os, re, shutil, sys
from pathlib import Path

AKAR = Path(__file__).parent
PRATINJAU, CONTOH = "--pratinjau" in sys.argv, "--contoh-rilis" in sys.argv
KELUAR = AKAR / ("pratinjau" if PRATINJAU else "contoh-rilis" if CONTOH else "keluaran")
baca = lambda p: json.loads((AKAR / p).read_text("utf-8"))
SITUS = baca("situs.json")
ISI = {b: baca(f"isi/{b}.json") for b in SITUS["bahasa"]}
APL = {a: baca(f"aplikasi/{a}/aplikasi.json") | {"teks": {b: baca(f"aplikasi/{a}/{b}.json") for b in ISI}} for a in SITUS["aplikasi"]}
if CONTOH:
    def tiruan(nama, ringkas):
        t = copy.deepcopy(APL["rakit"]); t["ikon"] = "logo.svg"
        for b in ISI: t["teks"][b]["nama"] = nama; t["teks"][b]["laman"] |= {"judul": nama, "ringkas": ringkas}
        return t
    APL |= {f"contoh-{i}": tiruan(f"Contoh {i}", "Aplikasi contoh untuk memeriksa tata letak katalog.") for i in (1, 2, 3)}
    APL["rakit"] |= {"uptodown": "https://contoh.invalid/uptodown", "rilis": {"versi": "1.0.0", "tanggal": "2027-01-15", "ukuran_mb": 12.5,
        "sha256": "0123456789abcdef" * 4, "unduh": "https://contoh.invalid/rakit.apk", "catatan": {b: ["Contoh catatan versi."] for b in ISI}}}
# Kunci laman: nama laman umum, atau "<aplikasi>", "<aplikasi>/panduan", "<aplikasi>/privasi".
URUT = ["beranda", "katalog", "privasi_situs"] + [a + s for a in APL for s in ("", "/panduan", "/privasi")]


def periksa():
    """Menghentikan build bila terjemahan tidak lengkap atau data rilis tidak masuk akal."""
    def bentuk(x):
        if isinstance(x, dict): return {k: bentuk(v) for k, v in x.items()}
        if isinstance(x, list): return [bentuk(v) for v in x]
        return sorted(re.findall(r"\{\w+\}", x)) if isinstance(x, str) else x
    for nama, teks in [("isi", ISI)] + [(f"aplikasi/{a}", x["teks"]) for a, x in APL.items()]:
        for b, isi in teks.items():
            assert bentuk(isi) == bentuk(teks["id"]), f"Struktur atau placeholder {nama}/{b}.json berbeda dari {nama}/id.json"
            for h, x in isi.items():
                if isinstance(x, dict) and "judul_tab" in x:
                    assert len(x["judul_tab"]) <= 65, f"{nama}/{b} {h}: judul tab terlalu panjang"
                    assert len(x["deskripsi"]) <= 170, f"{nama}/{b} {h}: deskripsi terlalu panjang"
    for a, x in APL.items():
        if r := x["rilis"]:
            assert r["unduh"].startswith("https://") and re.fullmatch(r"[0-9a-f]{64}", r["sha256"]) and set(r["catatan"]) >= set(ISI), f"Data rilis {a} belum lengkap"
            if r["unduh"].startswith(SITUS["alamat"] + "/unduh/"):
                isi = (AKAR / r["unduh"].removeprefix(SITUS["alamat"] + "/")).read_bytes()
                assert hashlib.sha256(isi).hexdigest() == r["sha256"] and abs(len(isi) / 1e6 - r["ukuran_mb"]) < 0.1, f"Berkas unduhan {a} tidak cocok dengan SHA-256 atau ukurannya"


def e(t): return html.escape(str(t), quote=True)

def ikon(nama):
    s = re.sub(r"<!--.*?-->|\s+class=\"[^\"]*\"", "", (AKAR / f"ikon/{nama}.svg").read_text("utf-8"), flags=re.S)
    kelas = "i arah" if nama in ("arrow-right", "chevron-right") else "i"  # ikon berarah dicerminkan di bahasa kanan ke kiri
    return re.sub(r"\s+", " ", s).strip().replace("<svg", f'<svg class="{kelas}" aria-hidden="true"', 1)

BULAN = {"id": "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember".split(),
         "en": "January February March April May June July August September October November December".split(),
         "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(),
         "pt": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split(),
         "ru": "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split(),
         "tr": "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split(),
         "ar": "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split(),
         "th": "มกราคม กุมภาพันธ์ มีนาคม เมษายน พฤษภาคม มิถุนายน กรกฎาคม สิงหาคม กันยายน ตุลาคม พฤศจิกายน ธันวาคม".split(),
         "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(),
         "ko": [f"{n}월" for n in range(1, 13)],
         "hi": "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्तूबर नवंबर दिसंबर".split()}
POLA_TANGGAL = {"en": "{b} {h}, {t}", "es": "{h} de {b} de {t}", "pt": "{h} de {b} de {t}", "ru": "{h} {b} {t} г.", "vi": "{h} tháng {m}, {t}",
                "ja": "{t}年{m}月{h}日", "zh": "{t}年{m}月{h}日", "ko": "{t}년 {b} {h}일"}
def tanggal(iso, b):
    t, m, h = map(int, iso.split("-"))
    return POLA_TANGGAL.get(b, "{h} {b} {t}").format(h=h, m=m, t=t, b=BULAN[b][m-1] if b in BULAN else m)

class Laman:
    """Satu laman dalam satu bahasa. Laman umum memakai isi/, laman aplikasi memakai aplikasi/<nama>/."""
    def __init__(s, b, h):
        s.b, s.h, s.t, s.u = b, h, ISI[b], ISI[b]["umum"]
        s.app, s.jenis = (h.split("/") + ["laman"])[:2] if h not in ISI[b] else (None, h)
        s.a = APL.get(s.app)
        s.x = s.a["teks"][b][s.jenis] if s.a else s.t[h]
        s.folder = s.jalur(b, h)

    # ---- Alamat ----
    @staticmethod
    def jalur(b, h):
        t = ISI[b]
        if h == "beranda": return t["awalan"]
        if h in t["slug"]: return t["awalan"] + t["slug"][h] + "/"
        app, _, anak = h.partition("/")
        return f'{t["awalan"]}{t["slug"]["katalog"]}/{app}/' + (APL[app]["teks"][b]["slug"][anak] + "/" if anak else "")
    def ke(s, h, b=None):
        if PRATINJAU: return f'#{b or s.b}-{h.replace("/", "-")}'
        r = os.path.relpath("/" + s.jalur(b or s.b, h), "/" + s.folder) + "/"
        return "./" if r == "./" else r
    def aset(s, p): return "aset/" + p if PRATINJAU else os.path.relpath("/aset/" + p, "/" + s.folder)
    def alamat(s, h=None, b=None): return f'{SITUS["alamat"]}/{s.jalur(b or s.b, h or s.h)}'

    # ---- Potongan ----
    def isi(s, t, a=None):
        a = a or s.a
        return e(str(t).replace("{android}", a["android_min"]) if a else t)
    def teks(s, a): return APL[a]["teks"][s.b]
    def gambar(s, nama, ket, malas=True, mode="auto", ukuran="(min-width:900px) 290px, 62vw", app=None):
        app = app or s.app
        if not (AKAR / f"aset/{app}").exists(): app = "rakit"  # hanya terjadi pada --contoh-rilis
        b = s.layar_bahasa(app)
        src = lambda n: s.aset(f"{app}/{n}-{b}-720.webp")
        srcset = lambda n: s.aset(f"{app}/{n}-{b}-480.webp") + f" 480w, {src(n)} 720w"
        n = nama + ("-gelap" if mode == "gelap" else "")
        gelap = f'<source media="(prefers-color-scheme:dark)" srcset="{srcset(nama + "-gelap")}" sizes="{ukuran}">' if mode == "auto" else ""
        return (f'<picture>{gelap}<img src="{src(n)}" srcset="{srcset(n)}" sizes="{ukuran}" width="720" height="1560" '
                f'alt="{e(ket)}"{" loading=lazy" if malas else ""}></picture>')
    def layar_bahasa(s, app):
        """Bahasa tangkapan layar: bahasa laman bila sudah ada gambarnya, selain itu Inggris."""
        return s.b if (AKAR / f"aset/{app}/beranda-{s.b}-720.webp").exists() else "en"
    def ikon_app(s, a, kelas="ikon-app"):
        return f'<img class="{kelas}" src="{s.aset(APL[a].get("ikon", a + "/ikon.svg"))}" alt="" width="88" height="88">'
    def hp(s, a, kedua, malas=True):
        l = {n: k for n, _, k in s.teks(a)["laman"]["layar"]}
        return f'<div class="hp">{s.gambar("beranda", l["beranda"], malas, "terang", app=a)}{s.gambar(kedua, l[kedua], malas, "gelap", app=a)}</div>'
    def jejak(s, *naik):
        li = "".join(f'<li><a href="{s.ke(h)}">{e(n)}</a>{ikon("chevron-right")}</li>' for h, n in naik)
        return f'<nav class="jejak" aria-label="{e(s.u["jejak"])}"><ol>{li}<li aria-current="page">{e(s.a["teks"][s.b]["nama"] if s.jenis == "laman" else s.u["menu_panduan"] if s.jenis == "panduan" else s.u["privasi"])}</li></ol></nav>'
    def angka(s, n): return str(n) if s.b in ("en", "es", "hi", "ar", "th", "ja", "zh", "ko") else str(n).replace(".", ",")
    def dukung(s): return f'<a class="tombol" href="{SITUS["dukungan"]}">{ikon("hand-heart")}{e(s.u["dukung"])}</a>'
    def tombol_unduh(s):
        r = s.a["rilis"]
        if not r:
            return f'<div class="nanti"><p class="segera">{ikon("clock")}{e(s.u["segera"])}</p><p>{e(s.u["segera_isi"].replace("Rakit", s.a["teks"][s.b]["nama"]))}</p></div>'
        up = f'<a class="tombol garis" href="{e(s.a["uptodown"])}">{e(s.u["uptodown"])}</a>' if s.a["uptodown"] else ""
        return f'<div class="aksi"><a class="tombol" href="{e(r["unduh"])}">{ikon("download")}{e(s.u["unduh"])}</a>{up}</div>'
    def pita_dukung(s):
        d = s.t["beranda"]
        return f'<section class="pita dukung"><div class="isi"><div><h2>{e(d["dukung_judul"])}</h2><p>{e(d["dukung_isi"])}</p></div>{s.dukung()}</div></section>'
    def kartu_app(s, a):
        x, t = APL[a], s.teks(a)
        status = x["rilis"]["versi"] if x["rilis"] else s.u["segera"]
        return (f'<li><a class="kartu" href="{s.ke(a)}">{s.ikon_app(a)}<div><h2>{e(t["nama"])}</h2><p>{e(t["laman"]["ringkas"])}</p>'
                f'<ul class="lencana"><li>{e(t["laman"]["kategori"])}</li><li>{s.isi(s.u["android_ke_atas"], x)}</li><li>{e(status)}</li></ul></div>{ikon("arrow-right")}</a></li>')

    # ---- Kerangka ----
    def data(s):
        org = {"@type": "Organization", "@id": SITUS["alamat"] + "/#org", "name": SITUS["nama"], "url": SITUS["alamat"] + "/", "logo": SITUS["alamat"] + "/aset/logo-512.png",
               "email": SITUS["kontak"], "sameAs": [SITUS["github"], SITUS["dukungan"]]}
        g = [org]
        if s.h == "beranda":
            g.append({"@type": "WebSite", "name": SITUS["nama"], "url": s.alamat(), "inLanguage": s.b, "publisher": {"@id": org["@id"]}})
        else:
            jejak = [(SITUS["nama"], "beranda")] + ([(s.u["menu_aplikasi"], "katalog")] if s.a else []) + ([(s.a["teks"][s.b]["nama"], s.app)] if s.a and s.jenis != "laman" else [])
            jejak.append((s.a["teks"][s.b]["nama"] if s.jenis == "laman" else s.x["judul"], s.h))
            g.append({"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": s.alamat(h)} for i, (n, h) in enumerate(jejak, 1)]})
        if s.h == "katalog":
            g.append({"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i, "url": s.alamat(a), "name": s.teks(a)["nama"]} for i, a in enumerate(APL, 1)]})
        if s.jenis == "laman":
            app = {"@type": "SoftwareApplication", "name": s.x["judul"], "alternateName": s.a["teks"][s.b]["nama"], "url": s.alamat(),
                   "description": s.x["deskripsi"].replace("{android}", s.a["android_min"]), "operatingSystem": f'Android {s.a["android_min"]}+',
                   "applicationCategory": "UtilitiesApplication", "inLanguage": s.a["bahasa"], "author": {"@id": org["@id"]},
                   "image": f'{SITUS["alamat"]}/aset/{s.app}/ikon-512.png', "screenshot": [f'{SITUS["alamat"]}/aset/{s.app}/{n}-{s.layar_bahasa(s.app)}-720.webp' for n, *_ in s.x["layar"]],
                   "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
            if r := s.a["rilis"]:
                app |= {"softwareVersion": r["versi"], "downloadUrl": r["unduh"], "fileSize": f'{r["ukuran_mb"]} MB', "datePublished": r["tanggal"]}
            g.append(app)
        return json.dumps({"@context": "https://schema.org", "@graph": g}, ensure_ascii=False).replace("<", "\\u003c")

    def kepala(s):
        og = f'{SITUS["alamat"]}/aset/bagikan-{s.app or "beranda"}-{s.b}.png'
        alt = "".join(f'<link rel="alternate" hreflang="{b}" href="{s.alamat(b=b)}">' for b in ISI) + f'<link rel="alternate" hreflang="x-default" href="{s.alamat(b=SITUS["utama"])}">'
        judul, des = e(s.x["judul_tab"]), s.isi(s.x["deskripsi"])
        verif = f'<meta name="google-site-verification" content="{e(SITUS["verifikasi_google"])}">' if s.h == "beranda" else ""
        return (f'<meta charset="utf-8"><title>{judul}</title><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{des}">'
                f'{verif}{"<meta name=robots content=noindex>" if CONTOH else ""}<link rel="canonical" href="{s.alamat()}">{alt}'
                f'<meta property="og:type" content="website"><meta property="og:site_name" content="{SITUS["nama"]}"><meta property="og:title" content="{judul}"><meta property="og:description" content="{des}">'
                f'<meta property="og:url" content="{s.alamat()}"><meta property="og:locale" content="{s.t["og"]}"><meta property="og:image" content="{og}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">'
                f'<meta name="color-scheme" content="light dark"><meta name="theme-color" content="#ffffff" media="(prefers-color-scheme:light)"><meta name="theme-color" content="#0e1415" media="(prefers-color-scheme:dark)">'
                f'<link rel="icon" href="{s.aset("logo.svg")}" type="image/svg+xml"><link rel="apple-touch-icon" href="{s.aset("logo-192.png")}">'
                f'<link rel="preload" href="{s.aset("huruf/jakarta-700.woff2")}" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="{s.aset("gaya.css")}">'
                f'<script type="application/ld+json">{s.data()}</script>')

    def html(s):
        fungsi = s.laman_app if s.jenis == "laman" else getattr(s, s.jenis)
        bhs = "".join(f'<li><a href="{s.ke(s.h, b)}" hreflang="{b}" lang="{b}"{" aria-current=true" if b == s.b else ""}>{e(t["nama"])}</a></li>' for b, t in ISI.items())
        bagian = "beranda" if s.h == "beranda" else "panduan" if s.jenis == "panduan" else "katalog" if s.h == "katalog" or s.a else ""
        utama = next(iter(APL))
        nav = "".join(f'<a href="{s.ke(h)}"{" aria-current=" + ("page" if h == s.h else "true") if k == bagian else ""}>{e(s.u[j])}</a>'
                      for k, h, j in (("beranda", "beranda", "menu_beranda"), ("katalog", "katalog", "menu_aplikasi"), ("panduan", utama + "/panduan", "menu_panduan")))
        tawaran = "" if s.h != "beranda" else "".join(f'<a class="tawaran" hidden lang="{b}" href="{s.ke("beranda", b)}">{e(t["umum"]["tawaran"])}{ikon("arrow-right")}</a>' for b, t in ISI.items() if b != s.b)
        skrip = "" if not tawaran else '<script>for(const b of navigator.languages||[]){const k=b.slice(0,2).replace("in","id");if(k===document.documentElement.lang)break;const a=document.querySelector(`.tawaran[lang="${k}"]`);if(a){a.hidden=false;break}}</script>'
        merek = f'<img src="{s.aset("logo.svg")}" alt="" width="32" height="32">{SITUS["nama"]}'
        li = lambda *d: "".join(f'<li><a href="{h}">{e(n)}</a></li>' for h, n in d)
        return f'''<!DOCTYPE html>
<html lang="{s.b}" dir="{s.t["arah"]}"><head>{s.kepala()}</head>
<body class="l-{s.jenis}"><a class="lewati" href="#isi">{e(s.u["lewati"])}</a>{tawaran}
<header><a class="merek" href="{s.ke("beranda")}">{merek}</a>
<nav class="menu">{nav}</nav>
<details class="bahasa"><summary aria-label="{e(s.u["bahasa"])}: {e(s.t["nama"])}">{ikon("languages")}<span>{e(s.t["nama"])}</span>{ikon("chevron-down")}</summary><ul>{bhs}</ul></details></header>
<main id="isi">{fungsi()}</main>
<footer><div class="isi kolom"><div class="tentang"><p class="merek">{merek}</p><p>{e(s.u["kaki"])}</p><a class="surel" href="mailto:{SITUS["kontak"]}">{ikon("mail")}{SITUS["kontak"]}</a></div>
<div><h2>{e(s.u["kaki_aplikasi"])}</h2><ul>{li(*[(s.ke(a), s.teks(a)["nama"]) for a in list(APL)[:5]], (s.ke("katalog"), s.u["semua_aplikasi"]))}</ul></div>
<div><h2>{e(s.u["kaki_bantuan"])}</h2><ul>{li(*[(s.ke(a + "/panduan"), s.teks(a)["panduan"]["judul"]) for a in list(APL)[:4]], ("mailto:" + SITUS["kontak"], s.u["kirim_email"]))}</ul></div>
<div><h2>{e(s.u["kaki_tentang"])}</h2><ul>{li((SITUS["dukungan"], s.u["dukung"]), (SITUS["github"], "GitHub"), (s.ke("privasi_situs"), s.u["privasi_situs"]))}</ul></div></div>
<div class="isi dasar"><p>© {SITUS["diperbarui"][:4]} {SITUS["nama"]}. {e(s.u["hak"])}</p><p>{e(s.u["merek_dagang"])}</p></div></footer>{skrip}</body></html>'''

    # ---- Laman umum ----
    def beranda(s):
        x = s.x
        unggulan, lain = list(APL)[0], list(APL)[1:7]
        f = s.teks(unggulan)
        ubin = [f'<i class="besar-ubin">{s.ikon_app(unggulan, "")}</i>'] + [f"<i>{s.ikon_app(a, '')}</i>" for a in lain]
        ubin += ["<i></i>"] * (17 - len(ubin))
        janji = "".join(f'<li>{ikon(i)}<h3>{e(j)}</h3><p>{e(k)}</p></li>' for i, j, k in x["janji"])
        panduan = "".join(f'<li><a class="kartu" href="{s.ke(a + "/panduan")}">{ikon("book-open")}<div><h3>{e(s.teks(a)["panduan"]["judul"])}</h3><p>{e(s.teks(a)["panduan"]["deskripsi"])}</p></div>{ikon("arrow-right")}</a></li>' for a in list(APL)[:4])
        lainnya = f'<section class="pita lembut"><div class="isi"><div class="judul-baris"><h2>{e(x["lain_judul"])}</h2><a class="tautan" href="{s.ke("katalog")}">{e(x["lihat_semua"])}{ikon("arrow-right")}</a></div><ul class="katalog">{"".join(s.kartu_app(a) for a in lain)}</ul></div></section>' if lain else ""
        return f'''<section class="pita muka"><div class="isi"><div class="teks"><h1>{e(x["judul"])}</h1><p class="besar">{e(x["pembuka"])}</p><div class="aksi"><a class="tombol" href="{s.ke("katalog")}">{e(x["lihat_semua"])}{ikon("arrow-right")}</a></div></div><div class="rak" role="img" aria-label="{e(x["gambar"])}">{"".join(ubin)}</div></div></section>
<section class="pita tua"><div class="isi dua"><div class="teks"><div class="nama-app">{s.ikon_app(unggulan)}<div><b>{e(f["nama"])}</b><span>{e(f["laman"]["kategori"])}</span></div></div><h2>{e(x["app_judul"])}</h2><p class="besar">{e(x["app_isi"])}</p><div class="aksi"><a class="tombol" href="{s.ke(unggulan)}">{e(x["app_tombol"])}{ikon("arrow-right")}</a></div></div>{s.hp(unggulan, "rincian")}</div></section>{lainnya}
<section class="pita"><div class="isi"><h2>{e(x["janji_judul"])}</h2><ul class="janji">{janji}</ul></div></section>
<section class="pita lembut"><div class="isi dua-teks"><div><h2>{e(x["panduan_judul"])}</h2><p>{e(x["panduan_isi"])}</p></div><ul class="panduan">{panduan}</ul></div></section>{s.pita_dukung()}'''

    def katalog(s):
        x = s.x
        return f'''<section class="pita muka ringkas"><div class="isi"><h1>{e(x["judul"])}</h1><p class="besar">{e(x["pembuka"])}</p></div></section>
<section class="pita"><div class="isi"><ul class="katalog">{"".join(s.kartu_app(a) for a in APL)}</ul><p class="kecil catatan">{e(x["catatan"])}</p></div></section>{s.pita_dukung()}'''

    def privasi_situs(s):
        x = s.x
        bag = "".join(f'<h2>{e(j)}</h2>{"".join(f"<p>{e(p)}</p>" for p in ps)}' for j, ps in x["bagian"])
        app = "".join(f'<li><a class="tautan" href="{s.ke(a + "/privasi")}">{e(s.teks(a)["privasi"]["judul"])}{ikon("arrow-right")}</a></li>' for a in APL)
        return f'''<article><section class="pita muka ringkas"><div class="isi sempit"><h1>{e(x["judul"])}</h1><p class="besar">{e(x["pembuka"])}</p></div></section>
<section class="pita"><div class="isi sempit naskah">{bag}<h2>{e(x["aplikasi"])}</h2><ul>{app}</ul>{s.kontak()}</div></section></article>'''
    def kontak(s): return f'<h2>{e(s.u["kontak"])}</h2><p>{e(s.t["privasi_situs"]["kontak_isi"])} <a href="mailto:{SITUS["kontak"]}">{SITUS["kontak"]}</a></p>'

    # ---- Laman aplikasi ----
    def laman_app(s):
        x, r, d = s.x, s.a["rilis"], s.x["rincian"]
        status = (d["versi"], r["versi"]) if r else (x["fakta"]["status"], x["fakta"]["status_uji"])
        fakta = [status] + ([(d["ukuran"], s.angka(r["ukuran_mb"]) + " MB")] if r else []) + [(d["android"], s.a["android_min"]), (x["fakta"]["kategori"], x["kategori"]), (d["bahasa"], d["bahasa_nilai"])]
        bagian = {}
        bagian["layar"] = f'''<div class="isi"><h2>{e(x["layar_judul"])}</h2></div><ul class="geser" tabindex="0" aria-label="{e(x["layar_judul"])}">{"".join(f'<li><figure>{s.gambar(n, k, malas=i > 1)}<figcaption>{e(j)}</figcaption></figure></li>' for i, (n, j, k) in enumerate(x["layar"]))}</ul><div class="isi"><p class="kecil">{e(x["layar_catatan"])}</p></div>'''
        bagian["fitur"] = f'''<div class="isi"><div class="dua-teks pengantar"><h2>{e(x["tentang_judul"])}</h2><div>{"".join(f"<p>{e(p)}</p>" for p in x["tentang"])}</div></div><h2>{e(x["fitur_judul"])}</h2><ul class="fitur">{"".join(f'<li>{ikon(i)}<div><h3>{e(j)}</h3><p>{e(k)}</p></div></li>' for i, j, k in x["fitur"])}</ul></div>'''
        if "gagal" in x:
            bagian["gagal"] = f'''<div class="isi dua-teks"><div class="lekat"><h2>{e(x["gagal_judul"])}</h2><p class="besar">{e(x["gagal_isi"])}</p></div><ul class="gagal">{"".join(f'<li><h3>{e(a)}</h3><p>{e(b)}</p></li>' for a, b in x["gagal"])}</ul></div>'''
        if "format" in x:
            fmt = "".join(f'<tr><th scope="row">{e(a)}</th><td>{e(b)}</td><td><span class="{"ya" if c else "tidak"}">{ikon("check" if c else "ban")}{e(x["format_ya"] if c else x["format_tidak"])}</span></td></tr>' for a, b, c in x["format"])
            bagian["format"] = f'''<div class="isi"><h2>{e(x["format_judul"])}</h2><table class="format"><thead><tr>{"".join(f"<th scope=col>{e(k)}</th>" for k in x["format_kepala"])}</tr></thead><tbody>{fmt}</tbody></table></div>'''
        bagian["pasang"] = f'''<div class="isi"><h2>{e(x["pasang_judul"])}</h2><ol class="langkah empat">{"".join(f"<li><h3>{e(a)}</h3><p>{e(b)}</p></li>" for a, b in x["pasang"])}</ol><a class="tautan" href="{s.ke(s.app + "/panduan")}">{e(x["pasang_tautan"])}{ikon("arrow-right")}</a></div>'''
        izin = "".join(f'<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>' for a, b in x["izin"])
        bagian["izin"] = f'''<div class="isi dua-teks"><div class="lekat"><h2>{e(x["izin_judul"])}</h2><p>{e(x["izin_isi"])}</p><a class="tautan" href="{s.ke(s.app + "/privasi")}">{e(s.u["privasi"])}{ikon("arrow-right")}</a></div><dl class="izin">{izin}</dl></div>'''
        baris = ([(d["versi"], r["versi"]), (d["tanggal"], tanggal(r["tanggal"], s.b)), (d["ukuran"], s.angka(r["ukuran_mb"]) + " MB")] if r else []) + [
            (d["android"], s.a["android_min"]), (d["arsitektur"], ", ".join(s.a["arsitektur"])), (d["bahasa"], d["bahasa_nilai"]), (d["harga"], d["harga_nilai"]), (d["pembuat"], SITUS["nama"]), (s.u["kontak"], SITUS["kontak"]), (d["paket"], s.a["paket"])] + ([(d["sha"], r["sha256"])] if r else [])
        catatan = f'<h3 class="baru">{e(x["catatan_judul"].replace("{versi}", r["versi"]))}</h3><ul class="titik">{"".join(f"<li>{e(c)}</li>" for c in r["catatan"][s.b])}</ul>' if r else ""
        bagian["rincian"] = f'''<div class="isi dua-teks"><div><h2>{e(x["rincian_judul"])}</h2>{catatan}</div><dl class="rinci">{"".join(f"<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>" for a, b in baris)}</dl></div>'''
        bagian["tanya"] = f'''<div class="isi dua-teks"><h2>{e(x["tanya_judul"])}</h2><div class="tanya">{"".join(f'<details><summary>{e(a)}{ikon("chevron-down")}</summary><p>{e(b)}</p></details>' for a, b in x["tanya"])}</div></div>'''
        warna = {"layar": "lembut galeri", "gagal": "pastel", "pasang": "lembut", "rincian": "lembut"}
        return f'''<section class="pita tua muka-app"><div class="isi">{s.jejak(("katalog", s.u["menu_aplikasi"]))}<div class="dua"><div class="teks">{s.ikon_app(s.app)}<h1>{e(x["judul"])}</h1><p class="besar">{e(x["pembuka"])}</p>{s.tombol_unduh()}</div>{s.hp(s.app, "gagal", False)}</div></div></section>
<dl class="fakta">{"".join(f"<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>" for a, b in fakta)}</dl>
<nav class="jangkar" aria-label="{e(x["bagian_label"])}"><div>{"".join(f'<a href="#{k}">{e(x["bagian"][k])}</a>' for k in bagian)}</div></nav>
{"".join(f'<section id="{k}" class="pita {warna.get(k, "")}">{v}</section>' for k, v in bagian.items())}{s.pita_dukung()}'''

    def panduan(s):
        x = s.x
        baris = lambda k: "".join(f'<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>' for a, b in x[k])
        komputer = f'<section class="pita lembut"><div class="isi sempit"><h2>{e(x["komputer_judul"])}</h2><p>{e(x["komputer"])}</p><pre dir="ltr"><code>adb install-multiple base.apk split_config.arm64_v8a.apk split_config.xxhdpi.apk</code></pre></div></section>' if "komputer" in x else ""
        return f'''<article><section class="pita muka ringkas"><div class="isi sempit">{s.jejak(("katalog", s.u["menu_aplikasi"]), (s.app, s.a["teks"][s.b]["nama"]))}<h1>{e(x["judul"])}</h1><p class="besar">{e(x["pembuka"])}</p></div></section>
<section class="pita"><div class="isi sempit"><h2>{e(x["langkah_judul"])}</h2><ol class="langkah">{"".join(f"<li><h3>{e(a)}</h3><p>{e(b)}</p></li>" for a, b in x["langkah"])}</ol><a class="tombol" href="{s.ke(s.app)}">{e(x["tombol"])}{ikon("arrow-right")}</a></div></section>
<section class="pita lembut"><div class="isi sempit"><h2>{e(x["isi_judul"])}</h2><dl class="izin">{baris("isi")}</dl></div></section>
<section class="pita"><div class="isi sempit"><h2>{e(x["masalah_judul"])}</h2><dl class="izin">{baris("masalah")}</dl></div></section>{komputer}</article>'''

    def privasi(s):
        x = s.x
        bag = "".join(f'<h2>{e(j)}</h2>{"".join(f"<p>{e(p)}</p>" for p in ps)}' for j, ps in x["bagian"])
        return f'''<article><section class="pita muka ringkas"><div class="isi sempit">{s.jejak(("katalog", s.u["menu_aplikasi"]), (s.app, s.a["teks"][s.b]["nama"]))}<h1>{e(x["judul"])}</h1><p class="besar">{e(x["pembuka"])}</p><p class="kecil">{e(x["berlaku"].replace("{tanggal}", tanggal(SITUS["diperbarui"], s.b)))}</p></div></section>
<section class="pita"><div class="isi sempit naskah">{bag}{s.kontak()}</div></section></article>'''

def tulis(jalur, isi):
    p = KELUAR / jalur; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(isi, "utf-8")

def pratinjau():
    """Semua laman dalam satu berkas; tautan antarlaman memakai #bahasa-laman."""
    css = re.sub(r"url\((huruf/[^)]+)\)", lambda m: "url(data:font/woff2;base64," + base64.b64encode((AKAR / "aset" / m[1]).read_bytes()).decode() + ")", (AKAR / "gaya.css").read_text("utf-8"))
    semua = ""
    for b in ISI:
        for h in URUT:
            x = Laman(b, h).html()
            x = re.search(r"<body[^>]*>(.*)</body>", x, re.S)[1].replace('id="isi"', "").replace('<a class="lewati" href="#isi">', '<a class="lewati" hidden>')
            x = re.sub(r'<a class="tawaran".*?</a>|<script>.*?</script>', "", x, flags=re.S)
            semua += f'<div class="l-{h.split("/")[-1]}" data-laman="{b}-{h.replace("/", "-")}" lang="{b}" hidden>{x}</div>'
    tulis("index.html", f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8"><title>Pratinjau situs MasHIRO Labs</title>
<meta name="claude:search" content="Pratinjau situs unduhan MasHIRO Labs: beranda, laman aplikasi Rakit (pemasang XAPK, APKM, APKS), panduan memasang XAPK, dan kebijakan privasi, dalam empat belas bahasa.">
<meta name="viewport" content="width=device-width,initial-scale=1"><style>{css}</style></head><body>{semua}
<script>{{const d=[...document.querySelectorAll('[data-laman]')],t=()=>{{const n=location.hash.slice(1),k=d.find(x=>x.dataset.laman===n)||d.find(x=>x.dataset.laman==='id-beranda');d.forEach(x=>x.hidden=x!==k);document.documentElement.lang=k.lang;scrollTo(0,0)}};
addEventListener('hashchange',t);t();document.addEventListener('click',e=>{{const a=e.target.closest('.jangkar a');if(a){{e.preventDefault();a.closest('[data-laman]').querySelector('#'+a.hash.slice(1)).scrollIntoView()}}}})}}</script></body></html>""")
    shutil.rmtree(KELUAR / "aset/huruf"); (KELUAR / "aset/gaya.css").unlink()
    for p in KELUAR.glob("aset/*.png"): p.unlink()


def bangun():
    periksa()
    if KELUAR.exists(): shutil.rmtree(KELUAR)
    shutil.copytree(AKAR / "aset", KELUAR / "aset")
    if (AKAR / "unduh").exists(): shutil.copytree(AKAR / "unduh", KELUAR / "unduh")
    shutil.copy(AKAR / "gaya.css", KELUAR / "aset/gaya.css")
    if PRATINJAU: return pratinjau()
    peta = []
    for b in ISI:
        for h in URUT:
            l = Laman(b, h)
            tulis(l.folder + "index.html", l.html())
            alt = "".join(f'<xhtml:link rel="alternate" hreflang="{a}" href="{l.alamat(b=a)}"/>' for a in ISI) + f'<xhtml:link rel="alternate" hreflang="x-default" href="{l.alamat(b=SITUS["utama"])}"/>'
            peta.append(f'<url><loc>{l.alamat()}</loc><lastmod>{SITUS["diperbarui"]}</lastmod>{alt}</url>')
    tulis("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">' + "".join(peta) + "</urlset>")
    tulis("robots.txt", f'User-agent: *\nAllow: /\nSitemap: {SITUS["alamat"]}/sitemap.xml\n')
    tulis(".nojekyll", "")
    shutil.copy(AKAR / "ikon/LISENSI-lucide.txt", KELUAR / "aset/LISENSI-lucide.txt")
    tulis("README.md", f"# {SITUS['nama']}\n\n{SITUS['alamat']}\n\nCabang ini dibuat otomatis. Sumbernya ada di cabang `sumber`.\n")
    salah = "".join(f'<div lang="{b}"{"" if b == SITUS["utama"] else " hidden"}><h1>{e(t["umum"]["salah"])}</h1><p>{e(t["umum"]["salah_isi"])}</p><a class="tombol" href="/{t["awalan"]}">{e(t["umum"]["ke_beranda"])}</a></div>' for b, t in ISI.items())
    tulis("404.html", f'<!DOCTYPE html><html lang="{SITUS["utama"]}"><head><meta charset="utf-8"><title>404 · {SITUS["nama"]}</title><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><link rel="stylesheet" href="/aset/gaya.css"></head><body><header><a class="merek" href="/">{SITUS["nama"]}</a></header><main class="pita salah"><div class="isi sempit">{salah}</div></main><script>for(const b of navigator.languages||[]){{const k=b.slice(0,2).replace("in","id"),d=document.querySelector(`div[lang="${{k}}"]`);if(d){{for(const x of document.querySelectorAll("div[lang]"))x.hidden=x!==d;break}}}}</script></body></html>')

bangun()
print("Selesai:", KELUAR)
