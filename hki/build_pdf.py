#!/usr/bin/env python3
"""Builds the attachment PDF for the copyright (hak cipta) application of AKSA.

Run:  python3 hki/build_pdf.py
Edit the CONFIG block below (names, dates), drop screenshots into hki/screenshots/
named S01.png ... S15.png (or .jpg), and run again.
"""
import os
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont as RLTTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Flowable, Frame, Image,
                                KeepTogether, NextPageTemplate, PageBreak, PageTemplate,
                                Paragraph, Preformatted, Spacer, Table, TableStyle)

# ---------------------------------------------------------------- CONFIG ----
CONFIG = {
    "judul": "AKSA – Aplikasi Pemindai dan Transliterasi Aksara Bali Berbasis Android",
    "pencipta": ["[Nama Lengkap Pencipta 1]", "[Nama Lengkap Pencipta 2]"],
    "pemegang": "[Nama Pemegang Hak Cipta – sesuai kesepakatan / aturan Sentra HKI]",
    "institusi": "[Nama Program Studi, Fakultas, Universitas]",
    "tanggal_umum": "[Tanggal sidang skripsi / publikasi pertama, mis. 12 Juni 2026]",
    "tempat_umum": "[Kota tempat pertama kali diumumkan]",
    "tahun": "2026",
}
# -----------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "Aksa3_fix/app/src/main/java/com/mari/aksa"
RES = ROOT / "Aksa3_fix/app/src/main"
SHOTS = Path(__file__).resolve().parent / "screenshots"
OUT = Path(__file__).resolve().parent / "Lampiran_HakCipta_Program_Komputer_AKSA.pdf"

ORANGE = colors.HexColor("#FFA41A")
DARK = colors.HexColor("#222222")
GREY = colors.HexColor("#666666")
LIGHT = colors.HexColor("#FFF4E3")
CODEBG = colors.HexColor("#F7F7F7")

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
LIB_DIR = "/usr/share/fonts/truetype/liberation"
pdfmetrics.registerFont(RLTTFont("Sans", f"{LIB_DIR}/LiberationSans-Regular.ttf"))
pdfmetrics.registerFont(RLTTFont("Sans-Bold", f"{LIB_DIR}/LiberationSans-Bold.ttf"))
pdfmetrics.registerFont(RLTTFont("Sans-Oblique", f"{LIB_DIR}/LiberationSans-Italic.ttf"))
_MONO = RLTTFont("Mono", f"{FONT_DIR}/DejaVuSansMono.ttf")
pdfmetrics.registerFont(_MONO)
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans-Oblique",
                              boldItalic="Sans-Bold")
MONO_CMAP = set(_MONO.face.charToGlyph.keys())

# ----------------------------------------------------------------- styles ---
S = {
    "body": ParagraphStyle("body", fontName="Sans", fontSize=9.5, leading=14, textColor=DARK,
                           spaceAfter=5),
    "small": ParagraphStyle("small", fontName="Sans", fontSize=8, leading=11, textColor=GREY),
    "h1": ParagraphStyle("h1", fontName="Sans-Bold", fontSize=15, leading=20, textColor=DARK,
                         spaceBefore=4, spaceAfter=10),
    "h2": ParagraphStyle("h2", fontName="Sans-Bold", fontSize=11.5, leading=16, textColor=DARK,
                         spaceBefore=10, spaceAfter=5),
    "h3": ParagraphStyle("h3", fontName="Sans-Bold", fontSize=9.5, leading=13, textColor=DARK,
                         spaceBefore=8, spaceAfter=3),
    "bullet": ParagraphStyle("bullet", fontName="Sans", fontSize=9.5, leading=14, textColor=DARK,
                             leftIndent=14, bulletIndent=3, spaceAfter=2),
    "cell": ParagraphStyle("cell", fontName="Sans", fontSize=8.5, leading=11.5, textColor=DARK),
    "cellb": ParagraphStyle("cellb", fontName="Sans-Bold", fontSize=8.5, leading=11.5,
                            textColor=DARK),
    "cellmono": ParagraphStyle("cellmono", fontName="Mono", fontSize=7.8, leading=11,
                               textColor=DARK),
    "code": ParagraphStyle("code", fontName="Mono", fontSize=6.9, leading=8.6, textColor=DARK),
    "caption": ParagraphStyle("caption", fontName="Sans", fontSize=7.8, leading=10,
                              textColor=GREY, alignment=TA_CENTER),
    "filehead": ParagraphStyle("filehead", fontName="Mono", fontSize=8, leading=10,
                               textColor=colors.white),
}


def P(text, style="body"):
    if style == "h2":
        kt = KeepTogether([CondPageBreak(55 * mm), Paragraph(text, S[style])])
        kt._is_h2 = True
        return kt
    return Paragraph(text, S[style])


def bullets(items, style="bullet"):
    return [Paragraph(t, S[style], bulletText="•") for t in items]


def numbered(items):
    return [Paragraph(t, S["bullet"], bulletText=f"{i}.") for i, t in enumerate(items, 1)]


def table(rows, widths, header=True, mono_col=None):
    data = []
    for r, row in enumerate(rows):
        cells = []
        for c, v in enumerate(row):
            st = "cellb" if (header and r == 0) else ("cellmono" if c == mono_col else "cell")
            cells.append(Paragraph(v, S[st]))
        data.append(cells)
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D0D0D0")),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), LIGHT))
    t.setStyle(TableStyle(style))
    return t


def kv_table(rows, w1=48 * mm, w2=None):
    w2 = w2 or (CONTENT_W - w1)
    data = [[Paragraph(k, S["cellb"]), Paragraph(v, S["cell"])] for k, v in rows]
    t = Table(data, colWidths=[w1, w2])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (0, -1), LIGHT),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D0D0D0")),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


# ------------------------------------------------------------- page setup ---
PAGE_W, PAGE_H = A4
MARGIN_X = 20 * mm
CONTENT_W = PAGE_W - 2 * MARGIN_X


def on_page(canv, doc):
    canv.saveState()
    canv.setStrokeColor(ORANGE)
    canv.setLineWidth(1.2)
    canv.line(MARGIN_X, PAGE_H - 14 * mm, PAGE_W - MARGIN_X, PAGE_H - 14 * mm)
    canv.setFont("Sans", 7.5)
    canv.setFillColor(GREY)
    canv.drawString(MARGIN_X, PAGE_H - 12 * mm,
                    "AKSA – Lampiran Permohonan Pencatatan Hak Cipta (Program Komputer)")
    canv.drawRightString(PAGE_W - MARGIN_X, 10 * mm, f"Halaman {doc.page}")
    canv.drawString(MARGIN_X, 10 * mm, f"© {CONFIG['tahun']} {' & '.join(CONFIG['pencipta'])}")
    canv.restoreState()


def on_cover(canv, doc):
    canv.saveState()
    canv.setFillColor(ORANGE)
    canv.rect(0, PAGE_H - 9 * mm, PAGE_W, 9 * mm, stroke=0, fill=1)
    canv.rect(0, 0, PAGE_W, 9 * mm, stroke=0, fill=1)
    canv.restoreState()


# --------------------------------------------------------- code rendering ---
def clean_line(s):
    s = s.replace("\t", "    ")
    return "".join(ch if (ord(ch) in MONO_CMAP or ch == " ") else "" for ch in s).rstrip()


CODE_COLS = 108  # characters per printed row at 6.9pt mono in the content width


def code_block(lines, start_no):
    """lines: list of source lines; start_no: line number of the first line."""
    out = []
    width = len(str(start_no + len(lines)))
    for i, raw in enumerate(lines):
        no = start_no + i
        s = clean_line(raw)
        avail = CODE_COLS - width - 3
        chunks = [s[j:j + avail] for j in range(0, max(len(s), 1), avail)] or [""]
        for k, ch in enumerate(chunks):
            prefix = f"{no:>{width}} │ " if k == 0 else " " * width + " ↪ "
            out.append(prefix + ch)
    return out


class CodeBox(Preformatted):
    """Preformatted with a light background; splits across pages."""

    def draw(self):
        self.canv.saveState()
        self.canv.setFillColor(CODEBG)
        self.canv.rect(-4, -3, self.width + 8, self.height + 5, stroke=0, fill=1)
        self.canv.restoreState()
        super().draw()


def file_header(path, note):
    t = Table([[Paragraph(path, S["filehead"]), Paragraph(note, ParagraphStyle(
        "fh2", parent=S["filehead"], fontName="Sans", alignment=2))]],
        colWidths=[CONTENT_W * 0.66, CONTENT_W * 0.34])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), DARK),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def read_src(rel):
    return (SRC / rel).read_text(encoding="utf-8").splitlines()


def find_line(lines, marker, start=0):
    for i in range(start, len(lines)):
        if marker in lines[i]:
            return i
    raise ValueError(f"marker not found: {marker}")


def code_section(rel, ranges=None, desc=None):
    """ranges: list of (first_idx, last_idx_inclusive) 0-based; None = whole file."""
    lines = read_src(rel)
    total = len(lines)
    if ranges is None:
        ranges = [(0, total - 1)]
        note = f"berkas lengkap · {total} baris"
    else:
        shown = sum(b - a + 1 for a, b in ranges)
        note = f"cuplikan {shown} dari {total} baris"
    flow = [CondPageBreak(60 * mm), file_header(f"com/mari/aksa/{rel}", note)]
    if desc:
        flow.append(Spacer(1, 3))
        flow.append(P(desc, "small"))
    flow.append(Spacer(1, 4))
    for n, (a, b) in enumerate(ranges):
        if n > 0:
            flow.append(P(f"<i>… baris {ranges[n - 1][1] + 2}–{a} tidak ditampilkan …</i>",
                          "small"))
        block = code_block(lines[a:b + 1], a + 1)
        flow.append(CodeBox("\n".join(block), S["code"]))
        flow.append(Spacer(1, 6))
    return flow


# ------------------------------------------------------------ screenshots ---
class ShotPlaceholder(Flowable):
    def __init__(self, w, h, code, label):
        super().__init__()
        self.w, self.h, self.code, self.label = w, h, code, label

    def wrap(self, *a):
        return self.w, self.h

    def draw(self):
        c = self.canv
        c.saveState()
        c.setFillColor(colors.HexColor("#F2F2F2"))
        c.setStrokeColor(colors.HexColor("#BBBBBB"))
        c.setDash(3, 3)
        c.roundRect(0, 0, self.w, self.h, 10, stroke=1, fill=1)
        c.setFillColor(GREY)
        c.setFont("Sans-Bold", 11)
        c.drawCentredString(self.w / 2, self.h / 2 + 8, f"[ {self.code} ]")
        c.setFont("Sans", 7.5)
        c.drawCentredString(self.w / 2, self.h / 2 - 8, "tangkapan layar")
        c.drawCentredString(self.w / 2, self.h / 2 - 19, "menyusul")
        c.restoreState()


def find_shot(code):
    for ext in (".png", ".jpg", ".jpeg", ".PNG", ".JPG", ".JPEG"):
        p = SHOTS / f"{code}{ext}"
        if p.exists():
            return p
    return None


SHOW_PLACEHOLDERS = False  # True: draw a gray box for screenshots not supplied yet
CACHE = Path(os.environ.get("TMPDIR", "/tmp")) / "aksa_hki_shots"
FIG_NO = [0]


def prepared(p):
    """Downscale big screenshots so the PDF stays small; returns a path to embed."""
    from PIL import Image as PILImage
    im = PILImage.open(p)
    if im.width <= 800:
        return p, im.size
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / (p.stem + ".jpg")
    h = round(im.height * 720 / im.width)
    im.convert("RGB").resize((720, h), PILImage.LANCZOS).save(out, "JPEG", quality=85)
    return out, (720, h)


def shot(code, label, w=50 * mm, max_h=100 * mm):
    p = find_shot(code)
    if p:
        src, (iw, ih) = prepared(p)
        h = w * ih / iw
        if h > max_h:
            h = max_h
            w2 = h * iw / ih
        else:
            w2 = w
        img = Image(str(src), width=w2, height=h)
    else:
        img = ShotPlaceholder(w, max_h, code, label)
    FIG_NO[0] += 1
    return [img, Spacer(1, 3), Paragraph(f"<b>Gambar {FIG_NO[0]}.</b> {label}", S["caption"])]


def shot_row(*specs):
    """specs: (code, label) or (code, label, width) tuples, up to 4 per row.
    Screenshots not yet supplied are left out unless SHOW_PLACEHOLDERS is True."""
    specs = [sp for sp in specs if SHOW_PLACEHOLDERS or find_shot(sp[0])]
    if not specs:
        return Spacer(1, 4)
    n = len(specs)
    colw = CONTENT_W / max(n, 3)
    w = min(50 * mm, colw - 6 * mm)
    cells = [shot(sp[0], sp[1], w=sp[2] if len(sp) > 2 else w) for sp in specs]
    t = Table([cells], colWidths=[colw] * n)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
                           ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                           ("TOPPADDING", (0, 0), (-1, -1), 6),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
    return t  # plain Table: a nested KeepTogether would force a page break


# ---------------------------------------------------------------- content ---
def loc(rel):
    return len(read_src(rel))


def build():
    story = []

    # ===== COVER =====
    story.append(Spacer(1, 22 * mm))
    story.append(Paragraph("LAMPIRAN PERMOHONAN PENCATATAN CIPTAAN", ParagraphStyle(
        "c0", fontName="Sans-Bold", fontSize=10, leading=14, textColor=GREY, alignment=TA_CENTER)))
    story.append(Paragraph("Jenis Ciptaan: Program Komputer", ParagraphStyle(
        "c0b", fontName="Sans", fontSize=10, leading=14, textColor=GREY, alignment=TA_CENTER)))
    story.append(Spacer(1, 12 * mm))
    logo = RES / "res/drawable/splashscreen_2.png"
    story.append(Image(str(logo), width=62 * mm, height=62 * mm))
    story.append(Spacer(1, 10 * mm))
    story.append(Paragraph(CONFIG["judul"], ParagraphStyle(
        "c1", fontName="Sans-Bold", fontSize=18, leading=25, textColor=DARK, alignment=TA_CENTER)))
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph("Versi 1.0 · Platform Android", ParagraphStyle(
        "c2", fontName="Sans", fontSize=10.5, leading=14, textColor=GREY, alignment=TA_CENTER)))
    story.append(Spacer(1, 14 * mm))
    story.append(Paragraph("Isi dokumen: Uraian Ciptaan · Cuplikan Kode Sumber · "
                           "Panduan Penggunaan", ParagraphStyle(
        "c3", fontName="Sans", fontSize=9, leading=13, textColor=GREY, alignment=TA_CENTER)))
    story.append(Spacer(1, 12 * mm))
    cover_rows = [["Pencipta", "<br/>".join(f"{i}. {n}" for i, n in enumerate(CONFIG["pencipta"], 1))],
                  ["Pemegang Hak Cipta", CONFIG["pemegang"]],
                  ["Institusi", CONFIG["institusi"]],
                  ["Pertama kali diumumkan", f"{CONFIG['tanggal_umum']}, {CONFIG['tempat_umum']}"]]
    story.append(kv_table(cover_rows, w1=48 * mm, w2=110 * mm))
    story.append(NextPageTemplate("main"))
    story.append(PageBreak())

    # ===== 1. INFORMASI CIPTAAN =====
    story.append(P("1. Informasi Ciptaan", "h1"))
    story.append(kv_table([
        ["Judul ciptaan", CONFIG["judul"]],
        ["Jenis ciptaan", "Program Komputer"],
        ["Nama aplikasi", "AKSA (fitur pemindai: <i>Aksa Lens</i>)"],
        ["Versi", "1.0 (versionCode 1)"],
        ["Pencipta", ", ".join(CONFIG["pencipta"])],
        ["Pemegang hak cipta", CONFIG["pemegang"]],
        ["Tanggal dan tempat pertama kali diumumkan",
         f"{CONFIG['tanggal_umum']}, {CONFIG['tempat_umum']}"],
        ["Bahasa pemrograman", "Kotlin (aplikasi Android); Python (pelatihan dan konversi model)"],
        ["Bahasa antarmuka", "Bahasa Indonesia (bawaan) dan Bahasa Inggris"],
    ]))
    story.append(Spacer(1, 8))

    story.append(P("2. Uraian Singkat Ciptaan", "h1"))
    story.append(P(
        "AKSA adalah aplikasi Android untuk mengenali dan mentransliterasikan <b>aksara Bali</b> ke "
        "huruf Latin. Pengguna cukup mengarahkan kamera ponsel ke tulisan aksara Bali (atau memilih "
        "foto dari galeri). Aplikasi kemudian menandai setiap aksara yang terdeteksi dengan kotak "
        "pembatas dan menampilkan hasil bacaannya dalam huruf Latin di atas setiap baris tulisan. "
        "Seluruh proses berjalan langsung di perangkat (<i>on-device</i>), tanpa koneksi internet."))
    story.append(P(
        "Aplikasi ini dibuat untuk mendukung pembelajaran dan pelestarian aksara Bali. Selain "
        "pemindai, AKSA menyediakan kamus aksara Bali bergambar beserta keterangan dwibahasa, dan "
        "panduan interaktif bagi pengguna baru."))
    story.append(P("Fitur utama:", "h3"))
    story += bullets([
        "<b>Pemindaian langsung (real-time):</b> deteksi aksara dari pratinjau kamera dengan "
        "kotak pembatas dan teks transliterasi Latin per baris.",
        "<b>Pemindaian dari foto:</b> ambil foto atau pilih gambar dari galeri, potong/putar "
        "gambar, lalu tampilkan hasil deteksi pada halaman hasil.",
        "<b>Mesin transliterasi berbasis aturan:</b> menyusun hasil deteksi menjadi suku kata "
        "dengan memperhitungkan posisi <i>gantungan</i>, <i>pangangge</i> suara (ulu, suku, "
        "pepet, taleng, tedong), <i>pangangge</i> tengenan (surang, cecek, bisah, adeg-adeg), "
        "aksara suara, dan angka Bali.",
        "<b>Kamus aksara Bali:</b> 58 entri bergambar dengan padanan Latin, deskripsi dalam "
        "Bahasa Indonesia dan Inggris, pencarian, serta pratinjau gambar.",
        "<b>Pengaturan:</b> pilihan bahasa aplikasi, halaman Tentang Aplikasi, dan menu untuk "
        "membuka kembali panduan.",
        "<b>Panduan interaktif:</b> tur sorotan (<i>spotlight</i>) pada halaman Beranda, Kamus, "
        "dan Pengaturan saat aplikasi pertama kali dibuka.",
        "<b>Kontrol kamera:</b> lampu kilat (flash) dan pergantian kamera depan/belakang.",
    ])

    story.append(P("3. Spesifikasi Teknis", "h1"))
    story.append(kv_table([
        ["Platform", "Android 7.0 (API 24) atau lebih baru; target API 35"],
        ["Antarmuka pengguna", "Jetpack Compose (Material 3), Navigation Compose"],
        ["Kamera", "CameraX (Preview, ImageCapture, ImageAnalysis)"],
        ["Inferensi", "TensorFlow Lite 2.13 – model deteksi objek YOLO11s hasil pelatihan "
                      "sendiri, masukan 640 × 640 piksel, 72 kelas aksara"],
        ["Pengolahan gambar", "Letterbox persegi 640 × 640, koreksi orientasi EXIF, "
                              "editor potong uCrop"],
        ["Pasca-pemrosesan", "Filter confidence dan Non-Maximum Suppression (NMS) yang "
                             "diimplementasikan sendiri"],
        ["Data kamus", "Berkas JSON lokal (aksara_bali_data.json) dibaca dengan Gson"],
        ["Penyimpanan preferensi", "SharedPreferences (bahasa dan status panduan)"],
        ["Izin aplikasi", "CAMERA, READ_MEDIA_IMAGES. Tidak ada izin internet."],
    ]))

    story.append(P("4. Arsitektur dan Alur Kerja Program", "h1"))
    story.append(P("Alur pemrosesan dari gambar masukan sampai teks Latin:"))
    flow_rows = [["Tahap", "Proses", "Berkas"],
                 ["1", "Ambil bingkai dari kamera (real-time setiap ±350 ms) atau foto/galeri "
                       "yang sudah dipotong pengguna", "HomePage.kt"],
                 ["2", "Koreksi orientasi, ubah ukuran dan letterbox ke 640 × 640, normalisasi "
                       "piksel ke 0–1", "ImageUtils.kt"],
                 ["3", "Inferensi model YOLO TFLite → tensor [1, 76, 8400]", "Utils.kt"],
                 ["4", "Transpos tensor, pilih kelas terbaik, filter confidence, NMS, skala ke "
                       "koordinat gambar", "YoloPostProcessor.kt"],
                 ["5", "Normalisasi label dan penetapan peran simbol (aksara dasar, gantungan, "
                       "vokal, tanda atas, tanda akhir, angka)", "AksaraRules.kt"],
                 ["6", "Gating confidence per peran, sanitasi duplikat, NMS per identitas",
                  "PyPipeline.kt"],
                 ["7", "Pengelompokan simbol menjadi baris tulisan (best-match, absorb, heal) dan "
                       "penyaringan baris", "PyPipeline.kt"],
                 ["8", "Perbaikan kekeliruan model yang umum (ha→gantungan-la, angka 3→o-kara, "
                       "gantungan-pa→gantungan-sa)", "PyPipeline.kt"],
                 ["9", "Penempelan tanda ke aksara dasar dengan skor afinitas geometris",
                  "Spatial.kt, PyPipeline.kt"],
                 ["10", "Penyusunan suku kata (onset + gantungan + vokal + koda), penyisipan spasi "
                        "berdasarkan jarak", "PyPipeline.kt"],
                 ["11", "Gambar kotak deteksi dan panel teks Latin di atas setiap baris",
                  "DetectionBoxUI.kt"]]
    story.append(table(flow_rows, [14 * mm, CONTENT_W - 14 * mm - 42 * mm, 42 * mm], mono_col=2))

    # ===== 5. STRUKTUR KODE =====
    story.append(PageBreak())
    story.append(P("5. Struktur Kode Sumber", "h1"))
    story.append(P("Kode sumber aplikasi berada di paket <font face='Mono'>com.mari.aksa</font>. "
                   "Tabel berikut menunjukkan seluruh berkas Kotlin beserta fungsinya."))
    files = [
        ("MainActivity.kt", "Activity utama; menerapkan bahasa dan memuat MainScreen"),
        ("SplassScreen.kt", "Layar pembuka (splash) dengan logo"),
        ("Contants.kt", "Konstanta: berkas model, rute, ukuran masukan, 72 nama kelas"),
        ("LocaleHelper.kt", "Penyimpanan dan penerapan bahasa aplikasi (id/en)"),
        ("page/buttombar/MainScreen.kt", "Kerangka navigasi (NavHost) dan bilah navigasi bawah"),
        ("page/buttombar/BottomNavBar.kt", "Bilah navigasi Beranda/Kamus"),
        ("page/HomePage.kt", "Halaman Aksa Lens: kamera, deteksi real-time, galeri, potong gambar"),
        ("page/ResultPage.kt", "Halaman hasil deteksi dari foto"),
        ("page/dictionary/DictionaryPage.kt", "Halaman kamus: daftar, pencarian, pratinjau gambar"),
        ("page/dictionary/DictionaryViewModel.kt", "Pemuatan data kamus dan logika pencarian"),
        ("page/dictionary/DictionaryViewModelFactory.kt", "Factory ViewModel kamus"),
        ("page/dictionary/KamusResponse.kt", "Model data entri kamus"),
        ("page/setting/SettingPage.kt", "Halaman pengaturan dan dialog pilihan bahasa"),
        ("page/setting/AboutPage.kt", "Halaman Tentang Aplikasi"),
        ("components/DetectionBoxUI.kt", "Overlay kotak deteksi dan panel transliterasi"),
        ("translit/AksaraRules.kt", "Aturan aksara Bali: peran simbol, alias label, pemetaan Latin"),
        ("translit/Spatial.kt", "Aturan geometri posisi tanda dan skor afinitas"),
        ("translit/PyPipeline.kt", "Mesin transliterasi: sanitasi, baris, perbaikan, suku kata"),
        ("utils/Utils.kt", "Menjalankan inferensi TFLite"),
        ("utils/ImageUtils.kt", "Prapemrosesan gambar (letterbox 640, konversi tensor)"),
        ("utils/YoloPostProcessor.kt", "Decode keluaran YOLO dan NMS"),
        ("utils/BitmapExt.kt, utils/ImageProxyExt.kt", "Ekstensi utilitas Bitmap dan ImageProxy"),
        ("tutorial/GuideOverlay.kt, GuideOverlayRect.kt", "Overlay panduan interaktif (lingkaran/kotak)"),
        ("tutorial/TutorialRouter.kt", "Status dan urutan panduan antarhalaman"),
        ("ui/theme/*.kt", "Tema, warna, dan tipografi"),
    ]
    rows = [["Berkas", "Fungsi", "Baris"]]
    total_loc = 0
    for f, d in files:
        n = 0
        for part in f.split(", "):
            part = part.strip()
            if part.startswith("GuideOverlayRect"):
                part = "tutorial/" + part
            if part.endswith("*.kt"):
                n += sum(len(p.read_text().splitlines()) for p in (SRC / "ui/theme").glob("*.kt"))
            else:
                n += loc(part)
        total_loc += n
        rows.append([f, d, str(n)])
    rows.append(["<b>Total</b>", "", f"<b>{total_loc}</b>"])
    story.append(table(rows, [68 * mm, CONTENT_W - 68 * mm - 14 * mm, 14 * mm], mono_col=0))
    story.append(Spacer(1, 6))
    story.append(P("Sumber daya pendukung: AndroidManifest.xml, berkas string dwibahasa "
                   "(values/strings.xml, values-in/strings.xml), 58 gambar aksara untuk kamus, dan "
                   "data kamus aksara_bali_data.json. Skrip Python pendukung pelatihan model "
                   "(augmentasi data, pembagian dataset terstratifikasi, penyematan metadata TFLite) "
                   "juga dibuat oleh pencipta tetapi tidak dicantumkan di sini.", "small"))
    story.append(P("<b>Catatan kerahasiaan:</b> berkas bobot model (.tflite) dan dataset pelatihan "
                   "sengaja tidak dilampirkan. Kode sumber tidak memuat kunci API atau kredensial.",
                   "small"))

    # ===== 6. CUPLIKAN KODE =====
    story.append(PageBreak())
    story.append(P("6. Cuplikan Kode Sumber", "h1"))
    story.append(P("Bagian ini memuat kode sumber dari modul-modul inti, dengan nomor baris sesuai "
                   "berkas aslinya. Simbol <font face='Mono'>↪</font> menandai baris panjang yang dilanjutkan ke baris "
                   "cetak berikutnya."))

    story.append(P("6.1 Titik masuk dan navigasi", "h2"))
    story += code_section("MainActivity.kt")
    story += code_section("page/buttombar/MainScreen.kt")

    story.append(P("6.2 Halaman pemindai (Aksa Lens)", "h2"))
    hp = read_src("page/HomePage.kt")
    a1 = find_line(hp, "fun HomePage(navController")
    b1 = find_line(hp, "// Load model sekali di IO", a1)
    b1 = find_line(hp, "    }", b1 + 1)  # end of LaunchedEffect block
    while hp[b1] != "    }":
        b1 += 1
    a2 = find_line(hp, "// Bind/unbind kamera mengikuti lifecycle")
    b2 = find_line(hp, "cameraControl = camera.cameraControl", a2) + 1
    story += code_section("page/HomePage.kt", [(a1 - 1, b1), (a2, b2)],
                          desc="Cuplikan: pengelolaan izin kamera, alur foto → potong → "
                               "inferensi → halaman hasil, pemuatan model, dan analisis "
                               "bingkai kamera secara real-time.")

    story.append(P("6.3 Prapemrosesan, inferensi, dan pasca-pemrosesan", "h2"))
    story += code_section("utils/ImageUtils.kt")
    story += code_section("utils/Utils.kt")
    story += code_section("utils/YoloPostProcessor.kt")

    story.append(P("6.4 Mesin transliterasi aksara Bali", "h2"))
    story += code_section("translit/AksaraRules.kt")
    story += code_section("translit/Spatial.kt")
    story += code_section("translit/PyPipeline.kt")

    story.append(P("6.5 Tampilan hasil", "h2"))
    story += code_section("components/DetectionBoxUI.kt")

    story.append(P("6.6 Kamus dan pengaturan bahasa", "h2"))
    story += code_section("page/dictionary/DictionaryViewModel.kt")
    sp = read_src("page/setting/SettingPage.kt")
    a3 = find_line(sp, "// ===== Dialog bahasa =====")
    b3 = find_line(sp, "containerColor = Color.White", a3) + 2
    story += code_section("page/setting/SettingPage.kt", [(a3, b3)],
                          desc="Cuplikan: dialog pemilihan bahasa aplikasi.")
    story += code_section("LocaleHelper.kt")

    # ===== 7. PANDUAN PENGGUNAAN =====
    story.append(PageBreak())
    story.append(P("7. Panduan Penggunaan (Manual Pengguna)", "h1"))

    manual_start = len(story)
    story.append(P("7.1 Persyaratan dan pemasangan", "h2"))
    story += bullets([
        "Ponsel Android 7.0 atau lebih baru dengan kamera belakang.",
        "Pasang berkas APK AKSA, lalu buka aplikasi dari layar utama ponsel.",
        "Koneksi internet tidak diperlukan. Semua pemrosesan dilakukan di perangkat.",
    ])

    story.append(P("7.2 Membuka aplikasi", "h2"))
    story.append(P("Saat dibuka, aplikasi menampilkan layar pembuka berlogo AKSA selama sekitar "
                   "3 detik, lalu masuk ke halaman Beranda (Aksa Lens). Pada pemakaian pertama, "
                   "aplikasi meminta izin kamera. Ketuk <b>Allow</b> agar pemindai dapat digunakan."))
    story.append(shot_row(("S01", "Ikon AKSA di layar utama ponsel", 24 * mm),
                          ("S02", "Layar pembuka (splash screen)"),
                          ("S03", "Permintaan izin kamera")))

    story.append(P("7.3 Panduan interaktif", "h2"))
    story.append(P("Pada pemakaian pertama, panduan interaktif menyorot tombol-tombol penting "
                   "satu per satu di halaman Beranda, Kamus, dan Pengaturan. Ketuk "
                   "<b>Berikutnya</b> untuk lanjut, <b>Sebelumnya</b> untuk kembali, atau "
                   "<b>Lewati</b> untuk menutup panduan. Panduan dapat dibuka lagi kapan saja dari "
                   "menu <b>Pengaturan → Panduan</b>."))
    story.append(shot_row(("S04", "Panduan interaktif di halaman Beranda"),
                          ("S05", "Panduan interaktif di halaman Kamus"),
                          ("S05b", "Panduan interaktif di halaman Pengaturan")))

    story.append(P("7.4 Memindai aksara Bali secara langsung", "h2"))
    story += numbered([
        "Buka tab <b>Beranda</b> di bilah navigasi bawah.",
        "Arahkan kamera ke tulisan aksara Bali dan tahan ponsel tetap stabil.",
        "Aplikasi menandai setiap aksara yang dikenali dengan kotak. Hasil bacaan Latin muncul "
        "pada panel gelap di atas setiap baris tulisan.",
        "Gunakan tombol lampu kilat (kiri atas) di tempat gelap, dan tombol ganti kamera "
        "(kanan bawah) untuk beralih antara kamera depan dan belakang.",
    ])
    story.append(shot_row(("S06", "Halaman Aksa Lens sebelum memindai"),
                          ("S07", "Deteksi real-time: teks Latin di atas tulisan aksara"),
                          ("S08", "Deteksi real-time pada tulisan beberapa baris")))

    story.append(P("7.5 Memindai dari foto atau galeri", "h2"))
    story += numbered([
        "Ketuk tombol <b>kamera</b> besar di tengah bawah untuk mengambil foto, atau tombol "
        "<b>galeri</b> di kiri bawah untuk memilih gambar yang sudah ada.",
        "Editor potong gambar akan terbuka. Potong area yang berisi aksara, putar bila perlu, "
        "lalu ketuk tanda centang.",
        "Halaman hasil menampilkan gambar dengan kotak deteksi dan teks Latin per baris. Ketuk "
        "panah kembali untuk memindai lagi.",
    ])
    story.append(shot_row(("S09", "Memilih gambar dari galeri"),
                          ("S10", "Memotong area tulisan"),
                          ("S10b", "Memutar gambar"),
                          ("S11", "Halaman hasil deteksi dari foto")))

    story.append(P("7.6 Kamus aksara Bali", "h2"))
    story += numbered([
        "Buka tab <b>Kamus</b> di bilah navigasi bawah.",
        "Gulir daftar untuk melihat gambar aksara, padanan Latin, dan deskripsinya.",
        "Ketik di kolom <b>Cari Aksara Bali</b> untuk menyaring berdasarkan huruf Latin atau "
        "kata dalam deskripsi.",
        "Ketuk gambar aksara untuk melihatnya dalam ukuran besar.",
    ])
    story.append(shot_row(("S12", "Daftar kamus aksara Bali"),
                          ("S13", "Hasil pencarian \u201cwa\u201d di kamus"),
                          ("S14", "Pratinjau gambar aksara (Wa)")))

    story.append(P("7.7 Pengaturan", "h2"))
    story += bullets([
        "Buka Pengaturan melalui ikon roda gigi di kanan atas halaman Beranda atau Kamus.",
        "<b>Bahasa Aplikasi:</b> pilih Indonesia atau Inggris. Tampilan langsung berganti bahasa.",
        "<b>Tentang Aplikasi:</b> menampilkan versi dan keterangan aplikasi.",
        "<b>Panduan:</b> menjalankan kembali panduan interaktif.",
    ])
    story.append(shot_row(("S15", "Halaman Pengaturan"),
                          ("S16", "Dialog pilihan bahasa"),
                          ("S17", "Halaman Tentang Aplikasi")))

    story.append(P("7.8 Tips agar hasil pemindaian akurat", "h2"))
    story += bullets([
        "Pastikan pencahayaan cukup dan tulisan tidak terkena bayangan atau pantulan.",
        "Posisikan kamera sejajar dengan bidang tulisan, tidak miring.",
        "Saat memakai foto, potong gambar sehingga hanya bagian tulisan yang tersisa.",
        "Tulisan aksara yang jelas dan tidak terlalu kecil memberikan hasil terbaik.",
    ])

    # keep each manual subsection (heading + steps + screenshots) on one page
    head, manual = story[:manual_start], story[manual_start:]
    groups = []
    for f in manual:
        if getattr(f, "_is_h2", False) or not groups:
            groups.append([])
        if getattr(f, "_is_h2", False):
            f = f._content[-1]  # bare heading; the group itself keeps it with its content
        groups[-1].append(f)
    return head + [KeepTogether(g) for g in groups]


def main():
    doc = BaseDocTemplate(str(OUT), pagesize=A4, leftMargin=MARGIN_X, rightMargin=MARGIN_X,
                          topMargin=20 * mm, bottomMargin=17 * mm,
                          title=f"Lampiran Hak Cipta – {CONFIG['judul']}",
                          author=", ".join(CONFIG["pencipta"]),
                          subject="Permohonan pencatatan ciptaan: Program Komputer")
    frame = Frame(MARGIN_X, 17 * mm, CONTENT_W, PAGE_H - 37 * mm, id="f", leftPadding=0,
                  rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate("cover", [frame], onPage=on_cover),
                          PageTemplate("main", [frame], onPage=on_page)])
    doc.build(build())
    print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
