"""
Генерация Word-отчёта (.docx) по расчётам Эрланга.
Титульный лист, ход расчётов с подстановкой чисел, формулы,
сноски и библиография.

Зависимость: python-docx  (pip install python-docx)
"""

from datetime import datetime
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


# ---------- сведения о разработчике ----------
DEVELOPER = "Трусов И.П."
DEVELOPER_EMAIL = "i@sb-p.ru"


# ---------- библиография (общая для всех отчётов) ----------
BIBLIOGRAPHY = [
    "Erlang A. K. Solution of some Problems in the Theory of Probabilities of "
    "Significance in Automatic Telephone Exchanges // Elektroteknikeren. — 1917. — Vol. 13.",
    "Palm C. Methods of Judging the Annoyance Caused by Congestion // "
    "Tele. — 1953. — № 2. — P. 1–20.",
    "Garnett O., Mandelbaum A., Reiman M. Designing a Call Center with Impatient "
    "Customers // Manufacturing & Service Operations Management. — 2002. — Vol. 4, № 3. — P. 208–227.",
    "Kleinrock L. Queueing Systems. Vol. 1: Theory. — New York: Wiley, 1975.",
    "ITU-T Recommendation E.520. Dimensioning of telephone networks. — Geneva: ITU, 1992.",
]


def _set_cell_bg(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def _add_footnote_ref(paragraph, doc_state, text):
    """Простая реализация сносок: верхний индекс в тексте + накопление
    списка сносок, которые печатаются в конце документа."""
    doc_state["fn_counter"] += 1
    num = doc_state["fn_counter"]
    run = paragraph.add_run(str(num))
    run.font.superscript = True
    run.font.size = Pt(9)
    doc_state["footnotes"].append((num, text))
    return num


def _heading(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = RGBColor(0x1A, 0x2B, 0x4A)
    return h


def _formula(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.font.name = "Cambria Math"
    run.font.size = Pt(12)
    run.italic = True
    return p


def _kv_table(doc, rows, headers=("Параметр", "Значение")):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Light Grid Accent 1"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        r = hdr[i].paragraphs[0].add_run(h)
        r.bold = True
        _set_cell_bg(hdr[i], "1A2B4A")
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
    return t


# ======================================================================
#  ГЛАВНАЯ ФУНКЦИЯ
# ======================================================================

def build_report(path, model, inputs, results, steps, title=None, author=None):
    """
    path    - куда сохранить .docx
    model   - 'B' | 'C' | 'A' | 'B_TABLE' | 'CC'
    inputs  - список кортежей (название, значение) — исходные данные
    results - список кортежей (название, значение) — итоги
    steps   - список словарей {'desc':..., 'formula':..., 'subst':..., 'result':...}
    title   - заголовок отчёта (по умолчанию по модели)
    """
    doc = Document()
    doc_state = {"footnotes": [], "fn_counter": 0}

    # поля страницы
    sec = doc.sections[0]
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(1.5)

    model_names = {
        "B": "Модель Эрланга B (система с потерями)",
        "C": "Модель Эрланга C (система с ожиданием)",
        "A": "Модель Эрланга A (с учётом отказов от ожидания)",
        "B_TABLE": "Модель Эрланга B — расчёт по нескольким потокам нагрузки",
        "CC": "Модель Эрланга C — расчёт параметров call-центра (SLA)",
    }
    report_title = title or "Расчёт по теории массового обслуживания"
    subtitle = model_names.get(model, "")

    # ---------- ТИТУЛЬНЫЙ ЛИСТ ----------
    for _ in range(6):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(report_title.upper())
    r.bold = True
    r.font.size = Pt(24)
    r.font.color.rgb = RGBColor(0x1A, 0x2B, 0x4A)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(subtitle)
    r.font.size = Pt(15)
    r.font.color.rgb = RGBColor(0xC0, 0x4A, 0x1A)

    for _ in range(10):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Подготовлено калькулятором Эрланга")
    r.font.size = Pt(12)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Дата: " + datetime.now().strftime("%d.%m.%Y %H:%M"))
    r.font.size = Pt(12)

    if author:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run("Исполнитель: " + author).font.size = Pt(12)

    # информация о программе и разработчике
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Программа разработана: " + DEVELOPER)
    r.font.size = Pt(11)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("E-mail: " + DEVELOPER_EMAIL)
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(0x1A, 0x2B, 0x4A)

    doc.add_page_break()

    # ---------- 1. ИСХОДНЫЕ ДАННЫЕ ----------
    _heading(doc, "1. Исходные данные", 1)
    intro = doc.add_paragraph()
    intro.add_run(
        "Расчёт выполнен в рамках теории массового обслуживания, основы которой "
        "заложены А. К. Эрлангом"
    )
    _add_footnote_ref(intro, doc_state,
                      "Erlang A. K. Solution of some Problems in the Theory of Probabilities "
                      "of Significance in Automatic Telephone Exchanges, 1917.")
    intro.add_run(
        ". Нагрузка измеряется в эрлангах (Эрл) — безразмерной величине, равной "
        "среднему числу одновременно занятых каналов."
    )
    _kv_table(doc, inputs)

    # ---------- 2. ИСПОЛЬЗУЕМЫЕ ФОРМУЛЫ ----------
    _heading(doc, "2. Используемые формулы", 1)

    if model in ("B", "B_TABLE"):
        doc.add_paragraph("Вероятность блокировки по первой формуле Эрланга (Erlang B):")
        _formula(doc, "B(N, A) = (Aᴺ / N!) / Σ (Aⁱ / i!),  i = 0…N")
        pp = doc.add_paragraph()
        pp.add_run(
            "Формула описывает систему с отказами: вызов, заставший все N каналов "
            "занятыми, теряется без ожидания"
        )
        _add_footnote_ref(pp, doc_state,
                          "ITU-T Recommendation E.520. Dimensioning of telephone networks, 1992.")
        pp.add_run(". Расчёт ведётся итеративно во избежание переполнения факториалов:")
        _formula(doc, "B₀ = 1;  Bᵢ = (A · Bᵢ₋₁) / (i + A · Bᵢ₋₁)")

    if model in ("C", "CC"):
        doc.add_paragraph("Вероятность ожидания по второй формуле Эрланга (Erlang C):")
        _formula(doc, "C(N, A) = B(N,A) / [1 − (A/N)·(1 − B(N,A))]")
        doc.add_paragraph("Среднее время ожидания вызова в очереди:")
        _formula(doc, "Wq = C(N, A) · t / (N − A),   где t — среднее время обслуживания")
        if model == "CC":
            doc.add_paragraph("Доля вызовов, обслуженных за время T (Service Level):")
            _formula(doc, "SL(T) = 1 − C(N, A) · e^[ −(N − A)·T / t ]")

    if model == "A":
        pp = doc.add_paragraph()
        pp.add_run(
            "Модель Эрланга A (M/M/N+M) учитывает нетерпеливость абонентов: "
            "часть вызовов покидает очередь, не дождавшись ответа"
        )
        _add_footnote_ref(pp, doc_state,
                          "Palm C. Methods of Judging the Annoyance Caused by Congestion, 1953; "
                          "Garnett O. et al. Designing a Call Center with Impatient Customers, 2002.")
        pp.add_run(". Стационарное распределение состояний системы:")
        _formula(doc, "pₖ ∝ Aᵏ / k!   (k ≤ N);   p_{N+j} = p_N · Π A/(N + i·θ),  i = 1…j")
        doc.add_paragraph("где θ = t / τ — отношение времени обслуживания t к среднему "
                          "времени терпения τ. Вероятность ухода (abandonment):")
        _formula(doc, "P_ab = (θ / A) · E[Q],   E[Q] — среднее число вызовов в очереди")

    # ---------- 3. ХОД РАСЧЁТА ----------
    _heading(doc, "3. Ход расчёта", 1)
    for i, st in enumerate(steps, 1):
        p = doc.add_paragraph()
        p.add_run(f"Шаг {i}. ").bold = True
        p.add_run(st.get("desc", ""))
        if st.get("formula"):
            _formula(doc, st["formula"])
        if st.get("subst"):
            ps = doc.add_paragraph()
            ps.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = ps.add_run(st["subst"])
            r.font.name = "Consolas"
            r.font.size = Pt(11)
        if st.get("result"):
            pr = doc.add_paragraph()
            pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = pr.add_run("⟹  " + st["result"])
            r.bold = True
            r.font.color.rgb = RGBColor(0xC0, 0x4A, 0x1A)

    # ---------- 4. РЕЗУЛЬТАТЫ ----------
    _heading(doc, "4. Результаты", 1)
    _kv_table(doc, results, headers=("Показатель", "Значение"))

    # ---------- СНОСКИ ----------
    if doc_state["footnotes"]:
        doc.add_paragraph()
        p = doc.add_paragraph()
        p.add_run("─" * 30).font.color.rgb = RGBColor(0x99, 0x99, 0x99)
        _heading(doc, "Сноски", 2)
        for num, text in doc_state["footnotes"]:
            fp = doc.add_paragraph()
            r = fp.add_run(f"{num} ")
            r.font.superscript = True
            r.bold = True
            fr = fp.add_run(text)
            fr.font.size = Pt(9)

    # ---------- БИБЛИОГРАФИЯ ----------
    doc.add_page_break()
    _heading(doc, "Библиография", 1)
    for i, ref in enumerate(BIBLIOGRAPHY, 1):
        bp = doc.add_paragraph()
        bp.paragraph_format.left_indent = Cm(0.8)
        bp.paragraph_format.first_line_indent = Cm(-0.8)
        bp.add_run(f"{i}. ").bold = True
        bp.add_run(ref).font.size = Pt(10)

    doc.save(path)
    _fix_settings_zoom(path)
    return path


def _fix_settings_zoom(path):
    """python-docx иногда пишет <w:zoom> без обязательного атрибута percent,
    что нарушает схему OOXML. Чиним точечно через zip."""
    import zipfile, shutil, os, re, tempfile
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".docx")
    os.close(tmp_fd)
    try:
        with zipfile.ZipFile(path, "r") as zin, \
             zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.namelist():
                data = zin.read(item)
                if item == "word/settings.xml":
                    txt = data.decode("utf-8")
                    # добавляем percent="100", если его нет
                    txt = re.sub(r'<w:zoom(?![^>]*w:percent)([^>/]*)/>',
                                 r'<w:zoom\1 w:percent="100"/>', txt)
                    txt = re.sub(r'<w:zoom(?![^>]*w:percent)([^>]*)>',
                                 r'<w:zoom\1 w:percent="100">', txt)
                    data = txt.encode("utf-8")
                zout.writestr(item, data)
        shutil.move(tmp_path, path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
