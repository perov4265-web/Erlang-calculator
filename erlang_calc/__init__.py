"""
Калькулятор Эрланга — расчёты по теории массового обслуживания.

Модели Erlang B, Erlang C и Erlang A с экспортом результатов в Word.
"""

from .core import (
    erlang_b,
    erlang_c,
    erlang_a,
    service_level,
    lines_for_gos,
    agents_for_sla,
)

__version__ = "1.2.0"
__author__ = "Трусов И.П."
__email__ = "i@sb-p.ru"
__all__ = [
    "erlang_b",
    "erlang_c",
    "erlang_a",
    "service_level",
    "lines_for_gos",
    "agents_for_sla",
]
