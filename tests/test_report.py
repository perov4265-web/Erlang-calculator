"""Тесты генерации Word-отчёта. Пропускаются, если нет python-docx."""

import os
import zipfile

import pytest

docx = pytest.importorskip("docx")  # пропуск, если python-docx не установлен

from erlang_calc import report
from erlang_calc.core import erlang_b


def _sample_args():
    a, n = 10.0, 14
    p = erlang_b(n, a)
    carried = a * (1 - p)
    inputs = [("Нагрузка A", f"{a} Эрл"), ("Каналов N", n)]
    results = [("Блокировка", f"{p*100:.3f}%"),
               ("Обслужено", f"{carried:.2f} Эрл")]
    steps = [{"desc": "Шаг", "formula": "B(N,A)", "result": f"{p*100:.3f}%"}]
    return inputs, results, steps


def test_build_report_creates_valid_docx(tmp_path):
    inputs, results, steps = _sample_args()
    out = tmp_path / "report.docx"
    report.build_report(str(out), "B", inputs, results, steps,
                        title="Тест", author="pytest")
    assert out.exists() and out.stat().st_size > 1000
    # .docx — это валидный zip-архив
    assert zipfile.is_zipfile(str(out))
    with zipfile.ZipFile(str(out)) as z:
        names = z.namelist()
        assert "word/document.xml" in names


@pytest.mark.parametrize("model", ["B", "C", "A", "B_TABLE", "CC"])
def test_all_models_export(tmp_path, model):
    inputs, results, steps = _sample_args()
    out = tmp_path / f"{model}.docx"
    report.build_report(str(out), model, inputs, results, steps, title=model)
    assert out.exists() and zipfile.is_zipfile(str(out))


def test_bibliography_present():
    assert len(report.BIBLIOGRAPHY) >= 3
    assert any("Erlang" in ref for ref in report.BIBLIOGRAPHY)
