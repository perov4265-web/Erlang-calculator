"""GUI калькулятора Эрланга (Tkinter)."""

import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from . import __version__, __author__, __email__
from .core import (
    erlang_b, erlang_c, erlang_a, service_level,
    lines_for_gos, agents_for_sla, offered_load, fmt_pct, fmt_time,
)
from . import report as _report

# ======================================================================
#  ЦВЕТА
# ======================================================================
BG, PANEL, PANEL2, LINE = "#0a0e14", "#121821", "#1a222e", "#243040"
TEXT, MUTED, ACCENT, ACCENT2 = "#e3e9f0", "#7c8a9e", "#ff6b35", "#2dd4bf"
GREEN, AMBER, RED = "#4ade80", "#fbbf24", "#f87171"


# ======================================================================
#  ВСПЛЫВАЮЩАЯ ПОДСКАЗКА
# ======================================================================
class ToolTip:
    def __init__(self, widget, text):
        self.widget, self.text, self.tip = widget, text, None
        widget.bind("<Enter>", self.show)
        widget.bind("<Leave>", self.hide)

    def show(self, _=None):
        if self.tip or not self.text:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        tk.Label(self.tip, text=self.text, bg="#2a3645", fg=TEXT,
                 relief="solid", borderwidth=1, justify="left",
                 font=("Segoe UI", 9), padx=8, pady=6, wraplength=320).pack()

    def hide(self, _=None):
        if self.tip:
            self.tip.destroy()
            self.tip = None


# ======================================================================
#  ВИДЖЕТ ВВОДА НАГРУЗКИ A
#  Переключатель: ввести A напрямую ИЛИ рассчитать из вызовов,
#  длительности и периода. Показывает рассчитанное A и формулу.
# ======================================================================
class LoadInput:
    def __init__(self, parent, on_change=None,
                 default_a="10", default_calls="200",
                 default_dur="180", default_period="60"):
        self.on_change = on_change
        self.frame = tk.Frame(parent, bg=PANEL)
        self.frame.pack(fill="x", pady=(0, 12))

        # заголовок + ⓘ
        top = tk.Frame(self.frame, bg=PANEL)
        top.pack(fill="x")
        tk.Label(top, text="Нагрузка A, Эрланги", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        q = tk.Label(top, text=" ⓘ", bg=PANEL, fg=ACCENT2,
                     font=("Segoe UI", 9, "bold"), cursor="question_arrow")
        q.pack(side="left")
        ToolTip(q, "A — средняя нагрузка в эрлангах. Можно ввести напрямую "
                   "или рассчитать из числа вызовов, их длительности и периода:\n"
                   "A = (вызовов × длительность, сек) ÷ период, сек.")

        # переключатель режима
        self.mode = tk.StringVar(value="direct")
        seg = tk.Frame(self.frame, bg=PANEL)
        seg.pack(fill="x", pady=(4, 6))
        tk.Radiobutton(seg, text="Ввести A напрямую", variable=self.mode,
                       value="direct", command=self._toggle, bg=PANEL, fg=TEXT,
                       selectcolor=PANEL2, activebackground=PANEL,
                       font=("Segoe UI", 8)).pack(side="left")
        tk.Radiobutton(seg, text="Рассчитать из вызовов", variable=self.mode,
                       value="calc", command=self._toggle, bg=PANEL, fg=TEXT,
                       selectcolor=PANEL2, activebackground=PANEL,
                       font=("Segoe UI", 8)).pack(side="left", padx=(10, 0))

        # поле прямого ввода A
        self.direct_wrap = tk.Frame(self.frame, bg=PANEL)
        self.a_var = tk.StringVar(value=default_a)
        e = tk.Entry(self.direct_wrap, textvariable=self.a_var, bg=BG, fg=TEXT,
                     insertbackground=ACCENT, relief="flat", font=("Consolas", 12),
                     highlightthickness=1, highlightbackground=LINE,
                     highlightcolor=ACCENT)
        e.pack(fill="x", ipady=5)
        e.bind("<KeyRelease>", lambda _=None: self._fire())

        # блок расчёта из исходных данных
        self.calc_wrap = tk.Frame(self.frame, bg=PANEL)
        self.calls_var = tk.StringVar(value=default_calls)
        self.dur_var = tk.StringVar(value=default_dur)
        self.period_var = tk.StringVar(value=default_period)
        self._mini(self.calc_wrap, "Число вызовов за период", self.calls_var)
        self._mini(self.calc_wrap, "Средняя длительность вызова, сек", self.dur_var)
        self._mini(self.calc_wrap, "Длительность периода, мин", self.period_var)
        self.calc_lbl = tk.Label(self.calc_wrap, text="", bg=PANEL, fg=ACCENT2,
                                 font=("Consolas", 10, "bold"), anchor="w",
                                 justify="left", wraplength=380)
        self.calc_lbl.pack(anchor="w", pady=(4, 0))

        self._toggle()

    def _mini(self, parent, label, var):
        tk.Label(parent, text=label, bg=PANEL, fg=MUTED,
                 font=("Consolas", 8)).pack(anchor="w", pady=(4, 1))
        e = tk.Entry(parent, textvariable=var, bg=BG, fg=TEXT,
                     insertbackground=ACCENT, relief="flat", font=("Consolas", 11),
                     highlightthickness=1, highlightbackground=LINE,
                     highlightcolor=ACCENT)
        e.pack(fill="x", ipady=3)
        e.bind("<KeyRelease>", lambda _=None: self._fire())

    def _toggle(self):
        if self.mode.get() == "direct":
            self.calc_wrap.pack_forget()
            self.direct_wrap.pack(fill="x")
        else:
            self.direct_wrap.pack_forget()
            self.calc_wrap.pack(fill="x")
            self._refresh_calc()
        self._fire()

    def _refresh_calc(self):
        try:
            calls = float(self.calls_var.get())
            dur = float(self.dur_var.get())
            period = float(self.period_var.get()) * 60
            a = offered_load(calls, dur, period)
            self.calc_lbl.config(
                text=f"A = ({calls:g} × {dur:g}) ÷ {period:g} = {a:.3f} Эрл")
        except (ValueError, ZeroDivisionError):
            self.calc_lbl.config(text="A = —")

    def _fire(self):
        if self.mode.get() == "calc":
            self._refresh_calc()
        if self.on_change:
            self.on_change()

    # ---- публичный интерфейс ----
    def get_load(self):
        """Возвращает текущее значение нагрузки A (Эрланги)."""
        if self.mode.get() == "direct":
            return float(self.a_var.get())
        calls = float(self.calls_var.get())
        dur = float(self.dur_var.get())
        period = float(self.period_var.get()) * 60
        return offered_load(calls, dur, period)

    def inputs(self):
        """Список (название, значение) исходных данных для отчёта."""
        if self.mode.get() == "direct":
            return [("Предлагаемая нагрузка A", f"{self.get_load():g} Эрл")]
        calls = float(self.calls_var.get())
        dur = float(self.dur_var.get())
        period_min = float(self.period_var.get())
        return [("Число вызовов за период", f"{calls:g}"),
                ("Средняя длительность вызова", f"{dur:g} сек"),
                ("Длительность периода", f"{period_min:g} мин")]

    def load_steps(self):
        """Шаги расчёта нагрузки A для Word (пусто, если A введена напрямую)."""
        if self.mode.get() == "direct":
            return []
        calls = float(self.calls_var.get())
        dur = float(self.dur_var.get())
        period = float(self.period_var.get()) * 60
        a = offered_load(calls, dur, period)
        return [{
            "desc": "Вычисляем предлагаемую нагрузку A в эрлангах из исходных "
                    "данных: числа вызовов, их средней длительности и периода.",
            "formula": "A = (число вызовов × длительность, сек) ÷ период, сек",
            "subst": f"({calls:g} × {dur:g}) ÷ {period:g}",
            "result": f"A = {a:.3f} Эрл"}]


# ======================================================================
#  ВИДЖЕТ ВВОДА GoS
#  Показывает фактический GoS из расчёта и подбор линий под целевой GoS.
# ======================================================================
class GosInput:
    def __init__(self, parent, default_target="1"):
        self.frame = tk.Frame(parent, bg=PANEL)
        self.frame.pack(fill="x", pady=(0, 12))
        top = tk.Frame(self.frame, bg=PANEL)
        top.pack(fill="x")
        tk.Label(top, text="Целевой GoS (блокировка), %", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        q = tk.Label(top, text=" ⓘ", bg=PANEL, fg=ACCENT2,
                     font=("Segoe UI", 9, "bold"), cursor="question_arrow")
        q.pack(side="left")
        ToolTip(q, "Grade of Service — допустимая доля потерянных вызовов. "
                   "По цели подбирается минимальное число линий. Стандарт "
                   "телефонии — 1%.")
        self.target = tk.StringVar(value=default_target)
        tk.Entry(self.frame, textvariable=self.target, bg=BG, fg=TEXT,
                 insertbackground=ACCENT, relief="flat", font=("Consolas", 12),
                 highlightthickness=1, highlightbackground=LINE,
                 highlightcolor=ACCENT).pack(fill="x", ipady=5, pady=(4, 0))
        tk.Label(self.frame, text="Например, 1% — стандарт для телефонных сетей.",
                 bg=PANEL, fg=MUTED, font=("Consolas", 8)).pack(anchor="w",
                                                                 pady=(3, 0))

    def get_target(self):
        return float(self.target.get()) / 100.0


# ======================================================================
#  ПРИЛОЖЕНИЕ
# ======================================================================
class ErlangApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Калькулятор Эрланга")
        self.geometry("960x780")
        self.minsize(860, 680)
        self.configure(bg=BG)
        self.last_report = None

        self._style()
        self._set_icon()
        self._menu()
        self._header()
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=18, pady=(0, 12))
        self._tab_b()
        self._tab_table()
        self._tab_c()
        self._tab_a()
        self._tab_cc()
        self._footer()

    def _style(self):
        s = ttk.Style(self)
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        s.configure(".", background=PANEL, foreground=TEXT,
                    fieldbackground=BG, font=("Segoe UI", 10))
        s.configure("TNotebook", background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", background=PANEL, foreground=MUTED,
                    padding=(14, 9), font=("Segoe UI", 10, "bold"))
        s.map("TNotebook.Tab", background=[("selected", PANEL2)],
              foreground=[("selected", TEXT)])
        s.configure("TFrame", background=PANEL)
        s.configure("Accent.TButton", background=ACCENT, foreground="#0a0e14",
                    font=("Segoe UI", 10, "bold"), borderwidth=0, padding=10)
        s.map("Accent.TButton", background=[("active", "#ff8255")])
        s.configure("Word.TButton", background=ACCENT2, foreground="#06231f",
                    font=("Segoe UI", 10, "bold"), borderwidth=0, padding=9)
        s.map("Word.TButton", background=[("active", "#46e6d3")])

    def _asset_path(self, name):
        """Путь к ресурсу, работает и при запуске из исходников, и в .exe."""
        base = getattr(sys, "_MEIPASS", None)  # PyInstaller распаковывает сюда
        if base:
            candidate = os.path.join(base, "assets", name)
            if os.path.exists(candidate):
                return candidate
        here = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(here, "..", "assets", name)

    def _set_icon(self):
        """Устанавливает иконку окна (.ico на Windows, PNG как запасной вариант)."""
        try:
            ico = self._asset_path("icon.ico")
            if os.path.exists(ico):
                self.iconbitmap(ico)
                return
        except Exception:
            pass
        try:
            png = self._asset_path("icon_256.png")
            if os.path.exists(png):
                self._icon_img = tk.PhotoImage(file=png)
                self.iconphoto(True, self._icon_img)
        except Exception:
            pass

    def _menu(self):
        bar = tk.Menu(self)
        helpm = tk.Menu(bar, tearoff=0)
        helpm.add_command(label="О программе", command=self._about)
        bar.add_cascade(label="Справка", menu=helpm)
        self.config(menu=bar)

    def _about(self):
        win = tk.Toplevel(self)
        win.title("О программе")
        win.configure(bg=PANEL)
        win.resizable(False, False)
        win.transient(self)
        try:
            png = self._asset_path("icon_128.png")
            if os.path.exists(png):
                win._img = tk.PhotoImage(file=png)
                tk.Label(win, image=win._img, bg=PANEL).pack(pady=(18, 8))
        except Exception:
            pass
        tk.Label(win, text="Калькулятор Эрланга", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 15, "bold")).pack()
        tk.Label(win, text=f"Версия {__version__}", bg=PANEL, fg=MUTED,
                 font=("Consolas", 10)).pack(pady=(2, 12))
        tk.Label(win, text="Расчёты по теории массового обслуживания:\n"
                           "модели Erlang B, Erlang C и Erlang A.",
                 bg=PANEL, fg=TEXT, font=("Segoe UI", 10),
                 justify="center").pack(padx=24)
        sep = tk.Frame(win, bg=LINE, height=1)
        sep.pack(fill="x", padx=24, pady=14)
        tk.Label(win, text=f"Разработчик: {__author__}", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack()

        mail = tk.Label(win, text=__email__, bg=PANEL, fg=ACCENT2,
                        font=("Consolas", 11, "underline"), cursor="hand2")
        mail.pack(pady=(2, 4))
        mail.bind("<Button-1>",
                  lambda _=None: self._open_url(f"mailto:{__email__}"))

        tk.Label(win, text="© 2026 · лицензия MIT", bg=PANEL, fg=MUTED,
                 font=("Consolas", 8)).pack(pady=(8, 0))
        ttk.Button(win, text="Закрыть", style="Accent.TButton",
                   command=win.destroy).pack(pady=16, padx=24, fill="x")
        win.update_idletasks()
        # центрируем относительно главного окна
        x = self.winfo_rootx() + (self.winfo_width() - win.winfo_width()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - win.winfo_height()) // 2
        win.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        win.grab_set()

    def _open_url(self, url):
        try:
            import webbrowser
            webbrowser.open(url)
        except Exception:
            pass

    def _header(self):
        h = tk.Frame(self, bg=BG)
        h.pack(fill="x", padx=18, pady=(14, 10))
        tk.Label(h, text="Калькулятор ", bg=BG, fg=TEXT,
                 font=("Segoe UI", 18, "bold")).pack(side="left")
        tk.Label(h, text="Эрланга", bg=BG, fg=ACCENT,
                 font=("Segoe UI", 18, "bold")).pack(side="left")
        tk.Label(h, text="   Erlang B · C · A · теория массового обслуживания",
                 bg=BG, fg=MUTED, font=("Consolas", 9)).pack(side="left", padx=(8, 0))

    def _footer(self):
        tk.Label(self, text=f"Работает офлайн · Windows 11 · экспорт в Word    "
                            f"|    {__author__} · {__email__}",
                 bg=BG, fg=MUTED, font=("Consolas", 8)).pack(pady=(0, 8))

    def _field(self, parent, label, default, hint, tip):
        wrap = tk.Frame(parent, bg=PANEL)
        wrap.pack(fill="x", pady=(0, 14))
        top = tk.Frame(wrap, bg=PANEL)
        top.pack(fill="x")
        tk.Label(top, text=label, bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        q = tk.Label(top, text=" ⓘ", bg=PANEL, fg=ACCENT2,
                     font=("Segoe UI", 9, "bold"), cursor="question_arrow")
        q.pack(side="left")
        ToolTip(q, tip)
        var = tk.StringVar(value=str(default))
        tk.Entry(wrap, textvariable=var, bg=BG, fg=TEXT, insertbackground=ACCENT,
                 relief="flat", font=("Consolas", 12), highlightthickness=1,
                 highlightbackground=LINE, highlightcolor=ACCENT
                 ).pack(fill="x", ipady=5, pady=(4, 0))
        tk.Label(wrap, text=hint, bg=PANEL, fg=MUTED, font=("Consolas", 8),
                 wraplength=380, justify="left").pack(anchor="w", pady=(3, 0))
        return var

    def _result_box(self, parent, height=16):
        box = tk.Text(parent, bg=BG, fg=TEXT, relief="flat", height=height,
                      font=("Consolas", 11), highlightthickness=1,
                      highlightbackground=LINE, padx=14, pady=12, wrap="word")
        box.pack(fill="both", expand=True)
        box.tag_configure("big", foreground=ACCENT2, font=("Consolas", 16, "bold"))
        box.tag_configure("key", foreground=MUTED)
        box.tag_configure("val", foreground=TEXT, font=("Consolas", 12, "bold"))
        box.tag_configure("good", foreground=GREEN, font=("Consolas", 12, "bold"))
        box.tag_configure("warn", foreground=AMBER, font=("Consolas", 12, "bold"))
        box.tag_configure("bad", foreground=RED, font=("Consolas", 12, "bold"))
        box.configure(state="disabled")
        return box

    def _write(self, box, rows):
        box.configure(state="normal")
        box.delete("1.0", "end")
        for item in rows:
            key, val, tag = (item if len(item) == 3 else (*item, "val"))
            box.insert("end", f"{key}\n", "key")
            box.insert("end", f"   {val}\n\n", tag)
        box.configure(state="disabled")

    def _cols(self, tab):
        left = tk.Frame(tab, bg=PANEL)
        left.pack(side="left", fill="both", expand=True, padx=(16, 8), pady=14)
        right = tk.Frame(tab, bg=PANEL)
        right.pack(side="left", fill="both", expand=True, padx=(8, 16), pady=14)
        return left, right

    def _section(self, parent, text):
        tk.Label(parent, text=text, bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 10))

    def _word_button(self, parent, callback):
        ttk.Button(parent, text="📄  Экспорт в Word", style="Word.TButton",
                   command=callback).pack(fill="x", pady=(8, 0))

    # ========================= Erlang B =========================
    def _tab_b(self):
        tab = tk.Frame(self.nb, bg=PANEL)
        self.nb.add(tab, text="Erlang B")
        left, right = self._cols(tab)
        self._section(left, "СИСТЕМА С ПОТЕРЯМИ  (телефонные линии, транки)")

        self.b_mode = tk.StringVar(value="block")
        mode = tk.Frame(left, bg=PANEL)
        mode.pack(fill="x", pady=(0, 10))
        tk.Radiobutton(mode, text="Найти блокировку", variable=self.b_mode,
                       value="block", command=self._toggle_b, bg=PANEL, fg=TEXT,
                       selectcolor=PANEL2, activebackground=PANEL,
                       font=("Segoe UI", 9)).pack(side="left")
        tk.Radiobutton(mode, text="Найти число линий (по GoS)", variable=self.b_mode,
                       value="lines", command=self._toggle_b, bg=PANEL, fg=TEXT,
                       selectcolor=PANEL2, activebackground=PANEL,
                       font=("Segoe UI", 9)).pack(side="left", padx=(12, 0))

        self.b_load = LoadInput(left, on_change=None)

        self.b_n_wrap = tk.Frame(left, bg=PANEL)
        self.b_n_wrap.pack(fill="x")
        self.b_n = self._field(
            self.b_n_wrap, "Число линий / каналов N", "14",
            "Сколько физических каналов доступно.",
            "Количество одновременных соединений. Если все N заняты — "
            "новый вызов получает отказ.")

        self.b_gos_wrap = tk.Frame(left, bg=PANEL)
        self.b_gos = GosInput(self.b_gos_wrap)

        ttk.Button(left, text="Рассчитать", style="Accent.TButton",
                   command=self.calc_b).pack(fill="x", pady=(6, 0))
        self._word_button(left, self.export_b)

        self._section(right, "РЕЗУЛЬТАТ")
        self.b_out = self._result_box(right)
        self._toggle_b()
        self.calc_b()

    def _toggle_b(self):
        if self.b_mode.get() == "block":
            self.b_gos_wrap.pack_forget()
            self.b_n_wrap.pack(fill="x")
        else:
            self.b_n_wrap.pack_forget()
            self.b_gos_wrap.pack(fill="x")

    def calc_b(self):
        try:
            a = self.b_load.get_load()
            if self.b_mode.get() == "block":
                n = int(float(self.b_n.get()))
                p = erlang_b(n, a)
                carried = a * (1 - p)
                tag = "good" if p <= 0.01 else ("warn" if p <= 0.03 else "bad")
                status = ("в норме (≤1%)" if p <= 0.01 else
                          "повышенная" if p <= 0.03 else "высокая")
                self._write(self.b_out, [
                    ("Нагрузка A", f"{a:.3f} Эрл"),
                    ("Вероятность блокировки (GoS)", fmt_pct(p), "big"),
                    ("Статус GoS", status, tag),
                    ("Обслуженная нагрузка", f"{carried:.2f} Эрл"),
                    ("Потерянная нагрузка", f"{a*p:.2f} Эрл"),
                    ("Использование линии", fmt_pct(carried/n if n else 0))])
                self.last_report = ("B", a, n, p)
            else:
                gos = self.b_gos.get_target()
                n = lines_for_gos(a, gos)
                p = erlang_b(n, a)
                carried = a * (1 - p)
                self._write(self.b_out, [
                    ("Нагрузка A", f"{a:.3f} Эрл"),
                    ("Целевой GoS", fmt_pct(gos)),
                    ("Требуется линий N", str(n), "big"),
                    ("Фактическая блокировка", fmt_pct(p), "good"),
                    ("Обслуженная нагрузка", f"{carried:.2f} Эрл"),
                    ("Использование линии", fmt_pct(carried/n))])
                self.last_report = ("B_GOS", a, n, p, gos)
        except (ValueError, ZeroDivisionError):
            messagebox.showerror("Ошибка", "Проверьте правильность введённых чисел.")

    # ===================== Таблица Erlang B =====================
    def _tab_table(self):
        tab = tk.Frame(self.nb, bg=PANEL)
        self.nb.add(tab, text="Таблица B")
        wrap = tk.Frame(tab, bg=PANEL)
        wrap.pack(fill="both", expand=True, padx=16, pady=14)

        head = tk.Frame(wrap, bg=PANEL)
        head.pack(fill="x")
        tk.Label(head, text="РАСЧЁТ ПО НЕСКОЛЬКИМ ПОТОКАМ НАГРУЗКИ",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(side="left")
        q = tk.Label(head, text=" ⓘ", bg=PANEL, fg=ACCENT2,
                     font=("Segoe UI", 9, "bold"), cursor="question_arrow")
        q.pack(side="left")
        ToolTip(q, "Каждая строка — отдельный поток. Нагрузка A считается из "
                   "числа вызовов и длительности: A = (вызовов × длит.) ÷ период. "
                   "Для строки считается блокировка по N линиям и требуемое число "
                   "линий по целевому GoS. Итоги суммируются внизу.")

        tk.Label(wrap, text="Столбцы: поток · вызовов за период · длит. вызова (сек) · "
                            "период (мин) · линий N · GoS %. Затем «Рассчитать всё».",
                 bg=PANEL, fg=MUTED, font=("Consolas", 8), justify="left"
                 ).pack(anchor="w", pady=(2, 8))

        cols = ["Поток", "Выз.", "Длит.с", "Пер.мин", "N", "GoS%",
                "A (Эрл)", "Блок.", "Обсл.", "Потери", "Нужно N"]
        self.tw = [16, 7, 8, 8, 5, 6, 9, 10, 9, 9, 8]
        grid = tk.Frame(wrap, bg=LINE)
        grid.pack(fill="x")
        hr = tk.Frame(grid, bg=PANEL2)
        hr.pack(fill="x")
        for c, w in zip(cols, self.tw):
            tk.Label(hr, text=c, width=w, bg=PANEL2, fg=TEXT, anchor="w",
                     font=("Segoe UI", 8, "bold"), padx=3, pady=5).pack(side="left")
        self.tbl_body = tk.Frame(grid, bg=LINE)
        self.tbl_body.pack(fill="x")
        self.tbl_rows = []
        for s in [("Город A", "120", "180", "60", "18", "1"),
                  ("Город B", "70", "200", "60", "12", "1"),
                  ("Межгород", "200", "240", "60", "28", "0.5")]:
            self._add_table_row(*s)

        btns = tk.Frame(wrap, bg=PANEL)
        btns.pack(fill="x", pady=(10, 6))
        ttk.Button(btns, text="+ Добавить строку",
                   command=lambda: self._add_table_row()).pack(side="left")
        ttk.Button(btns, text="Рассчитать всё", style="Accent.TButton",
                   command=self.calc_table).pack(side="left", padx=8)
        ttk.Button(btns, text="📄  Экспорт в Word", style="Word.TButton",
                   command=self.export_table).pack(side="left")

        self.tbl_total = tk.Label(wrap, text="", bg=PANEL, fg=ACCENT2,
                                   font=("Consolas", 11, "bold"), justify="left",
                                   wraplength=900)
        self.tbl_total.pack(anchor="w", pady=(8, 0))

    def _add_table_row(self, name="", calls="", dur="", period="60", n="", gos="1"):
        rf = tk.Frame(self.tbl_body, bg=PANEL)
        rf.pack(fill="x", pady=1)
        vname = tk.StringVar(value=name)
        vcalls = tk.StringVar(value=calls)
        vdur = tk.StringVar(value=dur)
        vper = tk.StringVar(value=period)
        vn = tk.StringVar(value=n)
        vg = tk.StringVar(value=gos)
        for var, w in [(vname, self.tw[0]), (vcalls, self.tw[1]),
                       (vdur, self.tw[2]), (vper, self.tw[3]),
                       (vn, self.tw[4]), (vg, self.tw[5])]:
            tk.Entry(rf, textvariable=var, width=w, bg=BG, fg=TEXT, relief="flat",
                     font=("Consolas", 9), insertbackground=ACCENT,
                     highlightthickness=1, highlightbackground=LINE
                     ).pack(side="left", padx=1, ipady=3)
        outs = []
        for w in self.tw[6:]:
            lbl = tk.Label(rf, text="—", width=w, bg=PANEL, fg=MUTED, anchor="w",
                           font=("Consolas", 9), padx=3)
            lbl.pack(side="left")
            outs.append(lbl)
        self.tbl_rows.append({"name": vname, "calls": vcalls, "dur": vdur,
                              "period": vper, "n": vn, "gos": vg, "out": outs})

    def calc_table(self):
        tA = tC = tL = tN = 0.0
        self.table_results = []
        for row in self.tbl_rows:
            try:
                calls = float(row["calls"].get() or 0)
                dur = float(row["dur"].get() or 0)
                period = float(row["period"].get() or 60) * 60
                n = int(float(row["n"].get() or 0))
                gos = float(row["gos"].get() or 1) / 100
            except ValueError:
                continue
            a = offered_load(calls, dur, period)
            if a <= 0:
                continue
            p = erlang_b(n, a) if n > 0 else 1.0
            carried, lost = a * (1 - p), a * p
            needed = lines_for_gos(a, gos)
            row["out"][0].config(text=f"{a:.2f}", fg=TEXT)
            row["out"][1].config(text=fmt_pct(p), fg=GREEN if p <= gos else AMBER)
            row["out"][2].config(text=f"{carried:.2f}", fg=TEXT)
            row["out"][3].config(text=f"{lost:.2f}", fg=TEXT)
            row["out"][4].config(text=str(needed), fg=GREEN if needed <= n else RED)
            tA += a; tC += carried; tL += lost; tN += needed
            self.table_results.append({
                "name": row["name"].get() or "—", "calls": calls, "dur": dur,
                "period": period, "a": a, "n": n, "gos": gos, "block": p,
                "carried": carried, "lost": lost, "needed": needed})
        self.tbl_total.config(
            text=(f"ИТОГО:   нагрузка {tA:.2f} Эрл    обслужено {tC:.2f} Эрл    "
                  f"потеряно {tL:.2f} Эрл    всего требуется линий {int(tN)}"))
        self.table_totals = {"a": tA, "carried": tC, "lost": tL, "needed": int(tN)}

    # ========================= Erlang C =========================
    def _tab_c(self):
        tab = tk.Frame(self.nb, bg=PANEL)
        self.nb.add(tab, text="Erlang C")
        left, right = self._cols(tab)
        self._section(left, "СИСТЕМА С ОЖИДАНИЕМ  (очереди, call-центр)")
        self.c_load = LoadInput(left, default_calls="200", default_dur="180")
        self.c_n = self._field(
            left, "Число агентов / каналов N", "14",
            "Сколько операторов обслуживают очередь.",
            "Должно быть строго больше A, иначе очередь растёт бесконечно.")
        self.c_aht = self._field(
            left, "Среднее время обслуживания, сек", "180",
            "Сколько в среднем длится один вызов.",
            "AHT (Average Handling Time). Нужен для расчёта времени ожидания.")
        ttk.Button(left, text="Рассчитать", style="Accent.TButton",
                   command=self.calc_c).pack(fill="x", pady=(6, 0))
        self._word_button(left, self.export_c)
        self._section(right, "РЕЗУЛЬТАТ")
        self.c_out = self._result_box(right)
        self.calc_c()

    def calc_c(self):
        try:
            a = self.c_load.get_load()
            n = int(float(self.c_n.get()))
            aht = float(self.c_aht.get())
            if n <= a:
                self._write(self.c_out, [("Нагрузка A", f"{a:.3f} Эрл"),
                                         ("Система", "НЕСТАБИЛЬНА", "bad"),
                                         ("Необходимо", f"N > {a:.1f}", "warn")])
                self.last_report = None
                return
            c = erlang_c(n, a)
            wq, wq_q, occ = c * aht / (n - a), aht / (n - a), a / n
            self._write(self.c_out, [
                ("Нагрузка A", f"{a:.3f} Эрл"),
                ("Вероятность ожидания", fmt_pct(c), "big"),
                ("Ср. время ожидания (все вызовы)", fmt_time(wq)),
                ("Ожидание попавших в очередь", fmt_time(wq_q)),
                ("Загрузка агентов", fmt_pct(occ), "warn" if occ > 0.9 else "val")])
            self.last_report = ("C", a, n, aht, c, wq, occ)
        except (ValueError, ZeroDivisionError):
            messagebox.showerror("Ошибка", "Проверьте правильность введённых чисел.")

    # ========================= Erlang A =========================
    def _tab_a(self):
        tab = tk.Frame(self.nb, bg=PANEL)
        self.nb.add(tab, text="Erlang A")
        left, right = self._cols(tab)
        self._section(left, "С УЧЁТОМ ОТКАЗОВ ОТ ОЖИДАНИЯ  (нетерпеливые абоненты)")
        self.a_load = LoadInput(left, default_calls="200", default_dur="180")
        self.a_n = self._field(
            left, "Число агентов N", "11", "Сколько операторов в линии.",
            "Модель A реалистичнее для call-центров: учитывает, что абоненты "
            "бросают трубку, не дождавшись ответа.")
        self.a_aht = self._field(
            left, "Среднее время обслуживания, сек", "180",
            "Длительность одного вызова (AHT).",
            "Среднее время разговора оператора с абонентом.")
        self.a_patience = self._field(
            left, "Среднее время терпения, сек", "60",
            "Сколько абонент готов ждать до отказа.",
            "Среднее время, через которое абонент кладёт трубку, не дождавшись "
            "ответа. Меньше терпение — больше отказов (abandonment).")
        ttk.Button(left, text="Рассчитать", style="Accent.TButton",
                   command=self.calc_a).pack(fill="x", pady=(6, 0))
        self._word_button(left, self.export_a)
        self._section(right, "РЕЗУЛЬТАТ")
        self.a_out = self._result_box(right)
        self.calc_a()

    def calc_a(self):
        try:
            a = self.a_load.get_load()
            n = int(float(self.a_n.get()))
            aht = float(self.a_aht.get())
            patience = float(self.a_patience.get())
            r = erlang_a(n, a, aht, patience)
            ab_tag = ("good" if r["p_abandon"] <= 0.05 else
                      "warn" if r["p_abandon"] <= 0.15 else "bad")
            self._write(self.a_out, [
                ("Нагрузка A", f"{a:.3f} Эрл"),
                ("Доля отказов (abandonment)", fmt_pct(r["p_abandon"]), ab_tag),
                ("Вероятность ожидания", fmt_pct(r["p_wait"]), "big"),
                ("Доля обслуженных вызовов", fmt_pct(r["answered"])),
                ("Среднее время ожидания (ASA)", fmt_time(r["asa_sec"])),
                ("Загрузка агентов", fmt_pct(r["occupancy"]),
                 "warn" if r["occupancy"] > 0.9 else "val")])
            self.last_report = ("A", a, n, aht, patience, r)
        except (ValueError, ZeroDivisionError):
            messagebox.showerror("Ошибка", "Проверьте правильность введённых чисел.")

    # ====================== Call-центр (SLA) ======================
    def _tab_cc(self):
        tab = tk.Frame(self.nb, bg=PANEL)
        self.nb.add(tab, text="Call-центр (SLA)")
        left, right = self._cols(tab)
        self._section(left, "ПОДБОР ЧИСЛА АГЕНТОВ ПОД ЦЕЛЕВОЙ SLA")
        self.cc_calls = self._field(
            left, "Число вызовов за период", "200",
            "Сколько вызовов поступает за интервал.",
            "Например, звонков за час пик. С длительностью периода задаёт поток.")
        self.cc_period = self._field(
            left, "Длительность периода, мин", "60",
            "За какой интервал считаются вызовы.",
            "Обычно 60 минут. Должен совпадать с периодом подсчёта вызовов.")
        self.cc_aht = self._field(
            left, "Среднее время обработки (AHT), сек", "240",
            "Длительность вызова с поствызовной работой.",
            "AHT: разговор + оформление. Ключевой параметр нагрузки.")
        self.cc_sla = self._field(
            left, "Цель SLA, %", "80", "Какую долю вызовов отвечать вовремя.",
            "Стандарт «80/20»: 80% вызовов отвечены за 20 секунд. Здесь — 80.")
        self.cc_t = self._field(
            left, "Порог ответа T, сек", "20", "За сколько секунд нужно ответить.",
            "Второе число норматива «80/20» — целевое время ответа.")
        ttk.Button(left, text="Рассчитать", style="Accent.TButton",
                   command=self.calc_cc).pack(fill="x", pady=(6, 0))
        self._word_button(left, self.export_cc)
        self._section(right, "РЕЗУЛЬТАТ")
        self.cc_out = self._result_box(right)
        self.calc_cc()

    def calc_cc(self):
        try:
            calls = float(self.cc_calls.get())
            period = float(self.cc_period.get()) * 60
            aht = float(self.cc_aht.get())
            sla = float(self.cc_sla.get()) / 100
            t = float(self.cc_t.get())
            a = offered_load(calls, aht, period)
            n = agents_for_sla(a, aht, sla, t)
            sl = service_level(n, a, aht, t)
            c = erlang_c(n, a)
            wq, occ = c * aht / (n - a), a / n
            self._write(self.cc_out, [
                ("Нагрузка A", f"{a:.3f} Эрл"),
                ("Нужно агентов", str(n), "big"),
                ("Достигнутый SLA", f"{sl*100:.1f}% за {t:.0f}с",
                 "good" if sl >= sla else "warn"),
                ("Среднее время ожидания", fmt_time(wq)),
                ("Загрузка агентов", fmt_pct(occ), "warn" if occ > 0.85 else "good")])
            self.last_report = ("CC", calls, period, aht, sla, t, a, n, sl, wq, occ)
        except (ValueError, ZeroDivisionError):
            messagebox.showerror("Ошибка", "Проверьте правильность введённых чисел.")

    # ========================= ЭКСПОРТ =========================
    def _save_dialog(self):
        return filedialog.asksaveasfilename(
            defaultextension=".docx", filetypes=[("Word документ", "*.docx")],
            initialfile="Расчёт_Эрланга.docx", title="Сохранить отчёт")

    def _need_docx(self):
        try:
            import docx  # noqa
            return True
        except ImportError:
            messagebox.showwarning(
                "Нужен модуль",
                "Для экспорта в Word нужен пакет python-docx.\n\n"
                "Установка:  pip install python-docx")
            return False

    def export_b(self):
        if not self._need_docx() or not self.last_report:
            return
        rep = self.last_report
        if rep[0] not in ("B", "B_GOS"):
            messagebox.showinfo("Сначала рассчитайте", "Выполните расчёт на вкладке Erlang B.")
            return
        path = self._save_dialog()
        if not path:
            return
        load_inputs = self.b_load.inputs()
        load_steps = self.b_load.load_steps()
        if rep[0] == "B":
            _, a, n, p = rep
            carried = a * (1 - p)
            inputs = load_inputs + [("Число каналов N", n)]
            results = [("Нагрузка A", f"{a:.3f} Эрл"),
                       ("Вероятность блокировки (GoS)", fmt_pct(p)),
                       ("Обслуженная нагрузка", f"{carried:.2f} Эрл"),
                       ("Потерянная нагрузка", f"{a*p:.2f} Эрл"),
                       ("Использование линии", fmt_pct(carried/n))]
            steps = load_steps + [
                {"desc": "Задаём начальное значение итеративной схемы (нуль каналов).",
                 "formula": "B₀ = 1", "result": "B₀ = 1"},
                {"desc": f"Последовательно пересчитываем вероятность блокировки для "
                         f"каждого канала от 1 до {n}.",
                 "formula": "Bᵢ = (A·Bᵢ₋₁) / (i + A·Bᵢ₋₁)",
                 "subst": f"A = {a:.3f},  i = 1…{n}", "result": f"B({n}, {a:.3f}) = {fmt_pct(p)}"},
                {"desc": "Вычисляем обслуженную нагрузку.",
                 "formula": "A_обсл = A · (1 − B)",
                 "subst": f"{a:.3f} · (1 − {p:.4f})", "result": f"{carried:.2f} Эрл"}]
            _report.build_report(path, "B", inputs, results, steps,
                                 title="Расчёт по модели Эрланга B")
        else:
            _, a, n, p, gos = rep
            carried = a * (1 - p)
            inputs = load_inputs + [("Целевая блокировка GoS", fmt_pct(gos))]
            results = [("Нагрузка A", f"{a:.3f} Эрл"), ("Требуется линий N", n),
                       ("Фактическая блокировка", fmt_pct(p)),
                       ("Обслуженная нагрузка", f"{carried:.2f} Эрл")]
            steps = load_steps + [
                {"desc": "Перебираем число линий N от 1 и для каждого считаем "
                         "блокировку по формуле Эрланга B.",
                 "formula": "B(N, A) ≤ GoS",
                 "subst": f"A = {a:.3f}, GoS = {gos*100:.3f}%"},
                {"desc": "Находим минимальное N, при котором блокировка не превышает целевую.",
                 "result": f"N = {n}  ⟹  B = {fmt_pct(p)}"}]
            _report.build_report(path, "B", inputs, results, steps,
                                 title="Расчёт числа линий по модели Эрланга B")
        self._done(path)

    def export_table(self):
        if not self._need_docx():
            return
        if not getattr(self, "table_results", None):
            messagebox.showinfo("Сначала рассчитайте", "Нажмите «Рассчитать всё».")
            return
        path = self._save_dialog()
        if not path:
            return
        inputs = [("Число потоков нагрузки", len(self.table_results))]
        t = self.table_totals
        results = [("Суммарная нагрузка", f'{t["a"]:.2f} Эрл'),
                   ("Суммарно обслужено", f'{t["carried"]:.2f} Эрл'),
                   ("Суммарные потери", f'{t["lost"]:.2f} Эрл'),
                   ("Всего требуется линий", t["needed"])]
        steps = []
        for r in self.table_results:
            steps.append({
                "desc": f'Поток «{r["name"]}»: {r["calls"]:g} вызовов по '
                        f'{r["dur"]:g} с за период {r["period"]:.0f} с, '
                        f'{r["n"]} линий, цель GoS {r["gos"]*100:.2f}%.',
                "formula": "A = (вызовов × длит.) ÷ период;  B(N, A);  N_min: B ≤ GoS",
                "subst": f'A = ({r["calls"]:g}×{r["dur"]:g})/{r["period"]:.0f} '
                         f'= {r["a"]:.3f} Эрл',
                "result": f'блокировка {fmt_pct(r["block"])}, обслужено '
                          f'{r["carried"]:.2f} Эрл, потери {r["lost"]:.2f} Эрл, '
                          f'нужно линий {r["needed"]}'})
        _report.build_report(path, "B_TABLE", inputs, results, steps,
                             title="Расчёт по нескольким потокам нагрузки (Эрланг B)")
        self._done(path)

    def export_c(self):
        if not self._need_docx() or not self.last_report or self.last_report[0] != "C":
            messagebox.showinfo("Сначала рассчитайте", "Выполните расчёт на вкладке Erlang C.")
            return
        _, a, n, aht, c, wq, occ = self.last_report
        path = self._save_dialog()
        if not path:
            return
        inputs = self.c_load.inputs() + [("Число агентов N", n),
                                         ("Среднее время обслуживания", f"{aht} сек")]
        results = [("Нагрузка A", f"{a:.3f} Эрл"),
                   ("Вероятность ожидания", fmt_pct(c)),
                   ("Среднее время ожидания", fmt_time(wq)),
                   ("Загрузка агентов", fmt_pct(occ))]
        steps = self.c_load.load_steps() + [
            {"desc": "Сначала вычисляем B(N,A) по формуле Эрланга B (промежуточная величина).",
             "formula": "B(N, A) — итеративно",
             "result": f"B({n},{a:.3f}) = {fmt_pct(erlang_b(n,a))}"},
            {"desc": "Переходим к вероятности ожидания по формуле Эрланга C.",
             "formula": "C(N,A) = B / [1 − (A/N)(1 − B)]",
             "subst": f"A = {a:.3f}, N = {n}", "result": f"C = {fmt_pct(c)}"},
            {"desc": "Вычисляем среднее время ожидания в очереди.",
             "formula": "Wq = C · t / (N − A)",
             "subst": f"{c:.4f} · {aht} / ({n} − {a:.3f})", "result": fmt_time(wq)}]
        _report.build_report(path, "C", inputs, results, steps,
                             title="Расчёт по модели Эрланга C")
        self._done(path)

    def export_a(self):
        if not self._need_docx() or not self.last_report or self.last_report[0] != "A":
            messagebox.showinfo("Сначала рассчитайте", "Выполните расчёт на вкладке Erlang A.")
            return
        _, a, n, aht, patience, r = self.last_report
        path = self._save_dialog()
        if not path:
            return
        theta = aht / patience
        inputs = self.a_load.inputs() + [
            ("Число агентов N", n), ("Среднее время обслуживания", f"{aht} сек"),
            ("Среднее время терпения", f"{patience} сек")]
        results = [("Нагрузка A", f"{a:.3f} Эрл"),
                   ("Доля отказов (abandonment)", fmt_pct(r["p_abandon"])),
                   ("Вероятность ожидания", fmt_pct(r["p_wait"])),
                   ("Доля обслуженных вызовов", fmt_pct(r["answered"])),
                   ("Среднее время ожидания (ASA)", fmt_time(r["asa_sec"])),
                   ("Загрузка агентов", fmt_pct(r["occupancy"]))]
        steps = self.a_load.load_steps() + [
            {"desc": "Вычисляем коэффициент нетерпеливости θ — отношение времени "
                     "обслуживания к времени терпения абонента.",
             "formula": "θ = t / τ", "subst": f"{aht} / {patience}",
             "result": f"θ = {theta:.3f}"},
            {"desc": "Строим стационарное распределение состояний M/M/N+M и находим "
                     "вероятность ожидания.",
             "formula": "p_{N+j} = p_N · Π A/(N + i·θ), i = 1…j",
             "result": f"P(ожидания) = {fmt_pct(r['p_wait'])}"},
            {"desc": "Через среднюю длину очереди E[Q] находим долю отказов.",
             "formula": "P_ab = (θ / A) · E[Q]",
             "result": f"P_ab = {fmt_pct(r['p_abandon'])}"}]
        _report.build_report(path, "A", inputs, results, steps,
                             title="Расчёт по модели Эрланга A")
        self._done(path)

    def export_cc(self):
        if not self._need_docx() or not self.last_report or self.last_report[0] != "CC":
            messagebox.showinfo("Сначала рассчитайте", "Выполните расчёт на вкладке Call-центр.")
            return
        _, calls, period, aht, sla, t, a, n, sl, wq, occ = self.last_report
        path = self._save_dialog()
        if not path:
            return
        inputs = [("Число вызовов за период", int(calls)),
                  ("Длительность периода", f"{period/60:.0f} мин"),
                  ("Среднее время обработки (AHT)", f"{aht} сек"),
                  ("Цель SLA", f"{sla*100:.0f}% за {t:.0f} сек")]
        results = [("Расчётная нагрузка A", f"{a:.3f} Эрл"),
                   ("Требуется агентов N", n), ("Достигнутый SLA", f"{sl*100:.1f}%"),
                   ("Среднее время ожидания", fmt_time(wq)),
                   ("Загрузка агентов", fmt_pct(occ))]
        steps = [
            {"desc": "Переводим поток вызовов в нагрузку в эрлангах.",
             "formula": "A = (вызовов × AHT, сек) ÷ период, сек",
             "subst": f"({int(calls)} × {aht}) ÷ {period:.0f}", "result": f"A = {a:.3f} Эрл"},
            {"desc": "Перебираем число агентов N и считаем долю вызовов, отвеченных за T секунд.",
             "formula": "SL(T) = 1 − C(N,A)·e^[−(N−A)·T/t]",
             "subst": f"цель SL ≥ {sla*100:.0f}%, T = {t:.0f} сек"},
            {"desc": "Находим минимальное N, обеспечивающее целевой SLA.",
             "result": f"N = {n}  ⟹  SL = {sl*100:.1f}%"}]
        _report.build_report(path, "CC", inputs, results, steps,
                             title="Расчёт параметров call-центра (Эрланг C)")
        self._done(path)

    def _done(self, path):
        if messagebox.askyesno("Готово", f"Отчёт сохранён:\n{path}\n\nОткрыть файл?"):
            import os, sys, subprocess
            try:
                if sys.platform == "win32":
                    os.startfile(path)
                elif sys.platform == "darwin":
                    subprocess.run(["open", path])
                else:
                    subprocess.run(["xdg-open", path])
            except Exception:
                pass
