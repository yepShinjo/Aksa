#!/usr/bin/env python3
"""Builds an editable .docx of the hak cipta attachment (same content as build_pdf.py).

Run:  python3 hki/build_docx.py
Upload the result to Google Drive (it converts to a Google Doc), fill in the
yellow [placeholders], then File > Download > PDF.
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_pdf as B  # reuse config, source readers and screenshot helpers

OUT = Path(__file__).resolve().parent / "Lampiran_HakCipta_Program_Komputer_AKSA.docx"
CFG = B.CONFIG
BODY_FONT = "Arial"
CODE_FONT = "Courier New"
DARK = RGBColor(0x22, 0x22, 0x22)
GREY = RGBColor(0x66, 0x66, 0x66)
LIGHT_HEX = "FFF4E3"
CODE_HEX = "F3F3F3"
ORANGE_HEX = "FFA41A"

doc = Document()
CONTENT_W = Mm(210 - 2 * 20)


# ------------------------------------------------------------------ helpers --
def shade(el, hex_color):
    """Shade a paragraph (w:pPr) or table cell (w:tcPr)."""
    pr = el.get_or_add_pPr() if hasattr(el, "get_or_add_pPr") else el.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    pr.append(shd)


def add_runs(p, text, size=None, color=None, font=None, bold=None):
    """Add text; **x** = bold, *x* = italic, [x] = yellow placeholder to fill in."""
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|\[[A-Za-z][^\]]*\])", text):
        if not part:
            continue
        r = p.add_run()
        if part.startswith("**"):
            r.text, r.bold = part[2:-2], True
        elif part.startswith("*"):
            r.text, r.italic = part[1:-1], True
        else:
            r.text = part
            if re.fullmatch(r"\[[A-Za-z][^\]]*\]", part):
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        if bold is not None:
            r.bold = bold if not part.startswith("**") else True
        if size:
            r.font.size = Pt(size)
        if color is not None:
            r.font.color.rgb = color
        if font:
            r.font.name = font
            r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), font)
    return p


def para(text="", size=None, color=None, align=None, after=6, before=0, bold=None):
    p = doc.add_paragraph()
    add_runs(p, text, size=size, color=color, bold=bold)
    pf = p.paragraph_format
    pf.space_after, pf.space_before = Pt(after), Pt(before)
    if align:
        p.alignment = align
    return p


def heading(text, level):
    h = doc.add_heading(level=level)
    add_runs(h, text, color=DARK)
    h.paragraph_format.keep_with_next = True
    return h


def _new_num_id(style_name):
    """A fresh numbering instance so each numbered list starts again at 1."""
    style = doc.styles[style_name]
    num_id = style.element.pPr.numPr.numId.val
    numbering = doc.part.numbering_part.element
    abstract = numbering.num_having_numId(num_id).abstractNumId.val
    num = numbering.add_num(abstract)
    ov = OxmlElement("w:lvlOverride")
    ov.set(qn("w:ilvl"), "0")
    so = OxmlElement("w:startOverride")
    so.set(qn("w:val"), "1")
    ov.append(so)
    num.append(ov)
    return num.numId


def bullets(items, numbered=False):
    style = "List Number" if numbered else "List Bullet"
    num_id = _new_num_id(style) if numbered else None
    for t in items:
        p = doc.add_paragraph(style=style)
        if num_id is not None:
            numPr = p._p.get_or_add_pPr().get_or_add_numPr()
            numPr.get_or_add_ilvl().val = 0
            numPr.get_or_add_numId().val = num_id
        add_runs(p, t)
        p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.space_after = Pt(8)


def set_cell(cell, text, bold=False, mono=False, size=8.5, fill=None, color=None):
    cell.text = ""
    p = cell.paragraphs[0]
    add_runs(p, text, size=size, font=CODE_FONT if mono else None, bold=bold or None,
             color=color)
    p.paragraph_format.space_after = Pt(0)
    if fill:
        shade(cell._tc, fill)


def col_widths(table, widths):
    for row in table.rows:
        for c, w in zip(row.cells, widths):
            c.width = w


def kv_table(rows, w1=Mm(48)):
    t = doc.add_table(rows=0, cols=2)
    t.style = "Table Grid"
    for k, v in rows:
        cells = t.add_row().cells
        set_cell(cells[0], k, bold=True, fill=LIGHT_HEX)
        set_cell(cells[1], v)
    col_widths(t, [w1, CONTENT_W - w1])
    para("", after=4)
    return t


def grid_table(rows, widths, mono_col=None):
    t = doc.add_table(rows=0, cols=len(widths))
    t.style = "Table Grid"
    for r, row in enumerate(rows):
        cells = t.add_row().cells
        for c, v in enumerate(row):
            set_cell(cells[c], v, bold=(r == 0), mono=(c == mono_col and r > 0),
                     size=8 if (c == mono_col and r > 0) else 8.5,
                     fill=LIGHT_HEX if r == 0 else None)
    # repeat header row on each page
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)
    col_widths(t, widths)
    para("", after=4)
    return t


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ------------------------------------------------------------------- code ---
def code_lines(lines, start_no):
    width = len(str(start_no + len(lines)))
    for i, raw in enumerate(lines):
        p = doc.add_paragraph()
        r = p.add_run(f"{start_no + i:>{width}} | " + raw.replace("\t", "    ").rstrip())
        r.font.name = CODE_FONT
        r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), CODE_FONT)
        r.font.size = Pt(7)
        pf = p.paragraph_format
        pf.space_after = pf.space_before = Pt(0)
        pf.line_spacing = 1.0
        shade(p._p, CODE_HEX)


def code_section(rel, ranges=None, desc=None):
    lines = B.read_src(rel)
    total = len(lines)
    if ranges is None:
        ranges = [(0, total - 1)]
        note = f"berkas lengkap · {total} baris"
    else:
        note = f"cuplikan {sum(b - a + 1 for a, b in ranges)} dari {total} baris"
    p = doc.add_paragraph()
    add_runs(p, f"com/mari/aksa/{rel}", size=8.5, font=CODE_FONT, bold=True,
             color=RGBColor(0xFF, 0xFF, 0xFF))
    add_runs(p, f"   ({note})", size=8, color=RGBColor(0xDD, 0xDD, 0xDD))
    shade(p._p, "222222")
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    if desc:
        d = para(desc, size=8, color=GREY, after=2, before=2)
        d.paragraph_format.keep_with_next = True
    for n, (a, b) in enumerate(ranges):
        if n > 0:
            para(f"*… baris {ranges[n - 1][1] + 2}–{a} tidak ditampilkan …*", size=8,
                 color=GREY, after=2, before=2)
        code_lines(lines[a:b + 1], a + 1)


# ------------------------------------------------------------ screenshots ---
FIG = [0]


def shot_row(*specs):
    specs = [sp for sp in specs if B.find_shot(sp[0])]
    if not specs:
        return
    n = len(specs)
    cols = max(n, 3)
    colw = CONTENT_W / cols
    t = doc.add_table(rows=2, cols=n)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, sp in enumerate(specs):
        code, label = sp[0], sp[1]
        w = sp[2] if len(sp) > 2 else min(Mm(48), colw - Mm(6))
        src, (iw, ih) = B.prepared(B.find_shot(code))
        h = w * ih / iw
        max_h = Mm(100)
        if h > max_h:
            w = int(max_h * iw / ih)
        img_cell, cap_cell = t.rows[0].cells[i], t.rows[1].cells[i]
        ip = img_cell.paragraphs[0]
        ip.alignment = WD_ALIGN_PARAGRAPH.CENTER
        ip.add_run().add_picture(str(src), width=int(w))
        FIG[0] += 1
        cp = cap_cell.paragraphs[0]
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_runs(cp, f"**Gambar {FIG[0]}.** {label}", size=8, color=GREY)
        # bottom-align images so short ones sit on the caption line
        tcPr = img_cell._tc.get_or_add_tcPr()
        va = OxmlElement("w:vAlign")
        va.set(qn("w:val"), "bottom")
        tcPr.append(va)
    col_widths(t, [colw] * n)
    para("", after=6)


# ------------------------------------------------------------- page setup ---
def setup():
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin = sec.right_margin = Mm(20)
    sec.top_margin, sec.bottom_margin = Mm(20), Mm(18)
    st = doc.styles["Normal"]
    st.font.name = BODY_FONT
    st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    st.font.size = Pt(10)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.line_spacing = 1.15
    for name, size in (("Heading 1", 15), ("Heading 2", 12), ("Heading 3", 10.5)):
        hs = doc.styles[name]
        hs.font.name = BODY_FONT
        hs.element.rPr.rFonts.set(qn("w:asciiTheme"), "")  # don't let the theme override
        hs.element.rPr.rFonts.set(qn("w:ascii"), BODY_FONT)
        hs.element.rPr.rFonts.set(qn("w:hAnsi"), BODY_FONT)
        hs.font.size = Pt(size)
        hs.font.bold = True
        hs.font.color.rgb = DARK
        hs.paragraph_format.keep_with_next = True
        hs.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
        hs.paragraph_format.space_after = Pt(6)
    # first page (cover) has no header/footer
    sec.different_first_page_header_footer = True
    hp = sec.header.paragraphs[0]
    add_runs(hp, "AKSA – Lampiran Permohonan Pencatatan Hak Cipta (Program Komputer)",
             size=7.5, color=GREY)
    pPr = hp._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "8"), ("w:space", "4"), ("w:color", ORANGE_HEX)):
        bottom.set(qn(k), v)
    bdr.append(bottom)
    pPr.append(bdr)
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    add_runs(fp, "Halaman ", size=7.5, color=GREY)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "1"
    r.append(t)
    fld.append(r)
    fp._p.append(fld)


# ---------------------------------------------------------------- content ---
def build():
    setup()

    # ===== COVER =====
    para("", after=30)
    para("**LAMPIRAN PERMOHONAN PENCATATAN CIPTAAN**", size=10, color=GREY,
         align=WD_ALIGN_PARAGRAPH.CENTER, after=0)
    para("Jenis Ciptaan: Program Komputer", size=10, color=GREY,
         align=WD_ALIGN_PARAGRAPH.CENTER, after=24)
    lp = doc.add_paragraph()
    lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    lp.add_run().add_picture(str(B.RES / "res/drawable/splashscreen_2.png"), width=Mm(60))
    para("", after=12)
    para(f"**{CFG['judul']}**", size=18, color=DARK, align=WD_ALIGN_PARAGRAPH.CENTER, after=8)
    para("Versi 1.0 · Platform Android", size=10.5, color=GREY,
         align=WD_ALIGN_PARAGRAPH.CENTER, after=24)
    para("Isi dokumen: Uraian Ciptaan · Cuplikan Kode Sumber · Panduan Penggunaan", size=9,
         color=GREY, align=WD_ALIGN_PARAGRAPH.CENTER, after=24)
    t = kv_table([
        ["Pencipta", "1. [Nama Lengkap Pencipta 1]\n2. [Nama Lengkap Pencipta 2]"],
        ["Pemegang Hak Cipta", "[Nama Pemegang Hak Cipta]"],
        ["Institusi", "[Program Studi, Fakultas, Universitas]"],
        ["Pertama kali diumumkan", "[Tanggal], [Kota]"],
    ])
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    page_break()

    # ===== 1. INFORMASI CIPTAAN =====
    heading("1. Informasi Ciptaan", 1)
    kv_table([
        ["Judul ciptaan", CFG["judul"]],
        ["Jenis ciptaan", "Program Komputer"],
        ["Nama aplikasi", "AKSA (fitur pemindai: *Aksa Lens*)"],
        ["Versi", "1.0 (versionCode 1)"],
        ["Pencipta", "[Nama Lengkap Pencipta 1], [Nama Lengkap Pencipta 2]"],
        ["Pemegang hak cipta", "[Nama Pemegang Hak Cipta]"],
        ["Tanggal dan tempat pertama kali diumumkan", "[Tanggal], [Kota]"],
        ["Bahasa pemrograman", "Kotlin (aplikasi Android); Python (pelatihan dan konversi model)"],
        ["Bahasa antarmuka", "Bahasa Indonesia (bawaan) dan Bahasa Inggris"],
    ])

    heading("2. Uraian Singkat Ciptaan", 1)
    para("AKSA adalah aplikasi Android untuk mengenali dan mentransliterasikan **aksara Bali** "
         "ke huruf Latin. Pengguna cukup mengarahkan kamera ponsel ke tulisan aksara Bali (atau "
         "memilih foto dari galeri). Aplikasi kemudian menandai setiap aksara yang terdeteksi "
         "dengan kotak pembatas dan menampilkan hasil bacaannya dalam huruf Latin di atas setiap "
         "baris tulisan. Seluruh proses berjalan langsung di perangkat (*on-device*), tanpa "
         "koneksi internet.")
    para("Aplikasi ini dibuat untuk mendukung pembelajaran dan pelestarian aksara Bali. Selain "
         "pemindai, AKSA menyediakan kamus aksara Bali bergambar beserta keterangan dwibahasa, "
         "dan panduan interaktif bagi pengguna baru.")
    heading("Fitur utama", 3)
    bullets([
        "**Pemindaian langsung (real-time):** deteksi aksara dari pratinjau kamera dengan kotak "
        "pembatas dan teks transliterasi Latin per baris.",
        "**Pemindaian dari foto:** ambil foto atau pilih gambar dari galeri, potong/putar gambar, "
        "lalu tampilkan hasil deteksi pada halaman hasil.",
        "**Mesin transliterasi berbasis aturan:** menyusun hasil deteksi menjadi suku kata dengan "
        "memperhitungkan posisi *gantungan*, *pangangge* suara (ulu, suku, pepet, taleng, "
        "tedong), *pangangge* tengenan (surang, cecek, bisah, adeg-adeg), aksara suara, dan "
        "angka Bali.",
        "**Kamus aksara Bali:** 58 entri bergambar dengan padanan Latin, deskripsi dalam Bahasa "
        "Indonesia dan Inggris, pencarian, serta pratinjau gambar.",
        "**Pengaturan:** pilihan bahasa aplikasi, halaman Tentang Aplikasi, dan menu untuk "
        "membuka kembali panduan.",
        "**Panduan interaktif:** tur sorotan (*spotlight*) pada halaman Beranda, Kamus, dan "
        "Pengaturan saat aplikasi pertama kali dibuka.",
        "**Kontrol kamera:** lampu kilat (flash) dan pergantian kamera depan/belakang.",
    ])

    heading("3. Spesifikasi Teknis", 1)
    kv_table([
        ["Platform", "Android 7.0 (API 24) atau lebih baru; target API 35"],
        ["Antarmuka pengguna", "Jetpack Compose (Material 3), Navigation Compose"],
        ["Kamera", "CameraX (Preview, ImageCapture, ImageAnalysis)"],
        ["Inferensi", "TensorFlow Lite 2.13 – model deteksi objek YOLO11s hasil pelatihan "
                      "sendiri, masukan 640 × 640 piksel, 72 kelas aksara"],
        ["Pengolahan gambar", "Letterbox persegi 640 × 640, koreksi orientasi EXIF, editor "
                              "potong uCrop"],
        ["Pasca-pemrosesan", "Filter confidence dan Non-Maximum Suppression (NMS) yang "
                             "diimplementasikan sendiri"],
        ["Data kamus", "Berkas JSON lokal (aksara_bali_data.json) dibaca dengan Gson"],
        ["Penyimpanan preferensi", "SharedPreferences (bahasa dan status panduan)"],
        ["Izin aplikasi", "CAMERA, READ_MEDIA_IMAGES. Tidak ada izin internet."],
    ])

    heading("4. Arsitektur dan Alur Kerja Program", 1)
    para("Alur pemrosesan dari gambar masukan sampai teks Latin:")
    flow = [["Tahap", "Proses", "Berkas"],
            ["1", "Ambil bingkai dari kamera (real-time setiap ±350 ms) atau foto/galeri yang "
                  "sudah dipotong pengguna", "HomePage.kt"],
            ["2", "Koreksi orientasi, ubah ukuran dan letterbox ke 640 × 640, normalisasi piksel "
                  "ke 0–1", "ImageUtils.kt"],
            ["3", "Inferensi model YOLO TFLite → tensor [1, 76, 8400]", "Utils.kt"],
            ["4", "Transpos tensor, pilih kelas terbaik, filter confidence, NMS, skala ke "
                  "koordinat gambar", "YoloPostProcessor.kt"],
            ["5", "Normalisasi label dan penetapan peran simbol (aksara dasar, gantungan, vokal, "
                  "tanda atas, tanda akhir, angka)", "AksaraRules.kt"],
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
    grid_table(flow, [Mm(14), CONTENT_W - Mm(14) - Mm(44), Mm(44)], mono_col=2)

    # ===== 5. STRUKTUR =====
    page_break()
    heading("5. Struktur Kode Sumber", 1)
    para("Kode sumber aplikasi berada di paket com.mari.aksa. Tabel berikut menunjukkan "
         "seluruh berkas Kotlin beserta fungsinya.")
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
        ("tutorial/GuideOverlay.kt, tutorial/GuideOverlayRect.kt",
         "Overlay panduan interaktif (lingkaran/kotak)"),
        ("tutorial/TutorialRouter.kt", "Status dan urutan panduan antarhalaman"),
        ("ui/theme/*.kt", "Tema, warna, dan tipografi"),
    ]
    rows = [["Berkas", "Fungsi", "Baris"]]
    total = 0
    for f, d in files:
        n = 0
        for part in f.split(", "):
            if part.endswith("*.kt"):
                n += sum(len(p.read_text().splitlines()) for p in (B.SRC / "ui/theme").glob("*.kt"))
            else:
                n += len(B.read_src(part))
        total += n
        rows.append([f, d, str(n)])
    rows.append(["**Total**", "", f"**{total}**"])
    grid_table(rows, [Mm(70), CONTENT_W - Mm(70) - Mm(14), Mm(14)], mono_col=0)
    para("Sumber daya pendukung: AndroidManifest.xml, berkas string dwibahasa "
         "(values/strings.xml, values-in/strings.xml), 58 gambar aksara untuk kamus, dan data "
         "kamus aksara_bali_data.json. Skrip Python pendukung pelatihan model (augmentasi data, "
         "pembagian dataset terstratifikasi, penyematan metadata TFLite) juga dibuat oleh "
         "pencipta tetapi tidak dicantumkan di sini.", size=8.5, color=GREY)
    para("**Catatan kerahasiaan:** berkas bobot model (.tflite) dan dataset pelatihan sengaja "
         "tidak dilampirkan. Kode sumber tidak memuat kunci API atau kredensial.", size=8.5,
         color=GREY)

    # ===== 6. KODE =====
    page_break()
    heading("6. Cuplikan Kode Sumber", 1)
    para("Bagian ini memuat kode sumber dari modul-modul inti, dengan nomor baris sesuai berkas "
         "aslinya.")
    heading("6.1 Titik masuk dan navigasi", 2)
    code_section("MainActivity.kt")
    code_section("page/buttombar/MainScreen.kt")

    heading("6.2 Halaman pemindai (Aksa Lens)", 2)
    hp = B.read_src("page/HomePage.kt")
    a1 = B.find_line(hp, "fun HomePage(navController")
    b1 = B.find_line(hp, "// Load model sekali di IO", a1)
    while hp[b1] != "    }":
        b1 += 1
    a2 = B.find_line(hp, "// Bind/unbind kamera mengikuti lifecycle")
    b2 = B.find_line(hp, "cameraControl = camera.cameraControl", a2) + 1
    code_section("page/HomePage.kt", [(a1 - 1, b1), (a2, b2)],
                 desc="Cuplikan: pengelolaan izin kamera, alur foto → potong → inferensi → "
                      "halaman hasil, pemuatan model, dan analisis bingkai kamera secara real-time.")

    heading("6.3 Prapemrosesan, inferensi, dan pasca-pemrosesan", 2)
    code_section("utils/ImageUtils.kt")
    code_section("utils/Utils.kt")
    code_section("utils/YoloPostProcessor.kt")

    heading("6.4 Mesin transliterasi aksara Bali", 2)
    code_section("translit/AksaraRules.kt")
    code_section("translit/Spatial.kt")
    code_section("translit/PyPipeline.kt")

    heading("6.5 Tampilan hasil", 2)
    code_section("components/DetectionBoxUI.kt")

    heading("6.6 Kamus dan pengaturan bahasa", 2)
    code_section("page/dictionary/DictionaryViewModel.kt")
    sp = B.read_src("page/setting/SettingPage.kt")
    a3 = B.find_line(sp, "// ===== Dialog bahasa =====")
    b3 = B.find_line(sp, "containerColor = Color.White", a3) + 2
    code_section("page/setting/SettingPage.kt", [(a3, b3)],
                 desc="Cuplikan: dialog pemilihan bahasa aplikasi.")
    code_section("LocaleHelper.kt")

    # ===== 7. MANUAL =====
    page_break()
    heading("7. Panduan Penggunaan (Manual Pengguna)", 1)
    heading("7.1 Persyaratan dan pemasangan", 2)
    bullets(["Ponsel Android 7.0 atau lebih baru dengan kamera belakang.",
             "Pasang berkas APK AKSA, lalu buka aplikasi dari layar utama ponsel.",
             "Koneksi internet tidak diperlukan. Semua pemrosesan dilakukan di perangkat."])

    heading("7.2 Membuka aplikasi", 2)
    para("Saat dibuka, aplikasi menampilkan layar pembuka berlogo AKSA selama sekitar 3 detik, "
         "lalu masuk ke halaman Beranda (Aksa Lens). Pada pemakaian pertama, aplikasi meminta "
         "izin kamera. Ketuk **Allow** agar pemindai dapat digunakan.")
    shot_row(("S01", "Ikon AKSA di layar utama ponsel", Mm(24)),
             ("S02", "Layar pembuka (splash screen)"))

    heading("7.3 Panduan interaktif", 2).paragraph_format.page_break_before = True  # keep text with its screenshots
    para("Pada pemakaian pertama, panduan interaktif menyorot tombol-tombol penting satu per satu "
         "di halaman Beranda, Kamus, dan Pengaturan. Ketuk **Berikutnya** untuk lanjut, "
         "**Sebelumnya** untuk kembali, atau **Lewati** untuk menutup panduan. Panduan dapat "
         "dibuka lagi kapan saja dari menu **Pengaturan → Panduan**.")
    shot_row(("S04", "Panduan interaktif di halaman Beranda"),
             ("S05", "Panduan interaktif di halaman Kamus"),
             ("S05b", "Panduan interaktif di halaman Pengaturan"))

    heading("7.4 Memindai aksara Bali secara langsung", 2).paragraph_format.page_break_before = True  # keep text with its screenshots
    bullets(["Buka tab **Beranda** di bilah navigasi bawah.",
             "Arahkan kamera ke tulisan aksara Bali dan tahan ponsel tetap stabil.",
             "Aplikasi menandai setiap aksara yang dikenali dengan kotak. Hasil bacaan Latin muncul "
             "pada panel gelap di atas setiap baris tulisan.",
             "Gunakan tombol lampu kilat (kiri atas) di tempat gelap, dan tombol ganti kamera "
             "(kanan bawah) untuk beralih antara kamera depan dan belakang."], numbered=True)
    shot_row(("S06", "Halaman Aksa Lens sebelum memindai"),
             ("S07", "Deteksi real-time: teks Latin di atas tulisan aksara"),
             ("S08", "Deteksi real-time pada tulisan beberapa baris"))

    heading("7.5 Memindai dari foto atau galeri", 2).paragraph_format.page_break_before = True  # keep text with its screenshots
    bullets(["Ketuk tombol **kamera** besar di tengah bawah untuk mengambil foto, atau tombol "
             "**galeri** di kiri bawah untuk memilih gambar yang sudah ada.",
             "Editor potong gambar akan terbuka. Potong area yang berisi aksara, putar bila perlu, "
             "lalu ketuk tanda centang.",
             "Halaman hasil menampilkan gambar dengan kotak deteksi dan teks Latin per baris. "
             "Ketuk panah kembali untuk memindai lagi."], numbered=True)
    shot_row(("S09", "Memilih gambar dari galeri"),
             ("S10", "Memotong area tulisan"),
             ("S10b", "Memutar gambar"),
             ("S11", "Halaman hasil deteksi dari foto"))

    heading("7.6 Kamus aksara Bali", 2).paragraph_format.page_break_before = True  # keep text with its screenshots
    bullets(["Buka tab **Kamus** di bilah navigasi bawah.",
             "Gulir daftar untuk melihat gambar aksara, padanan Latin, dan deskripsinya.",
             "Ketik di kolom **Cari Aksara Bali** untuk menyaring berdasarkan huruf Latin atau "
             "kata dalam deskripsi.",
             "Ketuk gambar aksara untuk melihatnya dalam ukuran besar."], numbered=True)
    shot_row(("S12", "Daftar kamus aksara Bali"),
             ("S13", "Hasil pencarian “wa” di kamus"),
             ("S14", "Pratinjau gambar aksara (Wa)"))

    heading("7.7 Pengaturan", 2).paragraph_format.page_break_before = True  # keep text with its screenshots
    bullets(["Buka Pengaturan melalui ikon roda gigi di kanan atas halaman Beranda atau Kamus.",
             "**Bahasa Aplikasi:** pilih Indonesia atau Inggris. Tampilan langsung berganti bahasa.",
             "**Tentang Aplikasi:** menampilkan versi dan keterangan aplikasi.",
             "**Panduan:** menjalankan kembali panduan interaktif."])
    shot_row(("S15", "Halaman Pengaturan"),
             ("S16", "Dialog pilihan bahasa"),
             ("S17", "Halaman Tentang Aplikasi"))

    heading("7.8 Tips agar hasil pemindaian akurat", 2)
    bullets(["Pastikan pencahayaan cukup dan tulisan tidak terkena bayangan atau pantulan.",
             "Posisikan kamera sejajar dengan bidang tulisan, tidak miring.",
             "Saat memakai foto, potong gambar sehingga hanya bagian tulisan yang tersisa.",
             "Tulisan aksara yang jelas dan tidak terlalu kecil memberikan hasil terbaik."])

    doc.core_properties.title = CFG["judul"]
    doc.save(OUT)
    print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    build()
