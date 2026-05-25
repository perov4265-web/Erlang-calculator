"""Тесты ядра расчётов Эрланга (pytest)."""

import math
import pytest

from erlang_calc.core import (
    erlang_b,
    erlang_c,
    erlang_a,
    service_level,
    lines_for_gos,
    agents_for_sla,
    offered_load,
)


# ---------------------- Erlang B ----------------------

def test_erlang_b_zero_lines():
    # Без линий любой вызов блокируется.
    assert erlang_b(0, 5) == pytest.approx(1.0)


def test_erlang_b_known_value():
    # A=10 Эрл, N=14 линий -> ~5.68% (проверено по таблицам).
    assert erlang_b(14, 10) == pytest.approx(0.05682, abs=1e-4)


def test_erlang_b_monotonic_in_n():
    # С ростом числа линий блокировка падает.
    vals = [erlang_b(n, 10) for n in range(5, 30)]
    assert all(a >= b for a, b in zip(vals, vals[1:]))


def test_erlang_b_large_n_stable():
    # Большое N не должно вызывать переполнение факториала.
    v = erlang_b(520, 500)
    assert math.isfinite(v) and 0 < v < 0.1


def test_lines_for_gos_classic():
    # Классическое табличное значение: A=10, GoS=1% -> 18 линий.
    assert lines_for_gos(10, 0.01) == 18


# ---------------------- Erlang C ----------------------

def test_erlang_c_unstable():
    # При N <= A система нестабильна -> вероятность ожидания = 1.
    assert erlang_c(10, 10) == pytest.approx(1.0)
    assert erlang_c(9, 10) == pytest.approx(1.0)


def test_erlang_c_greater_than_b():
    # Вероятность ожидания (C) всегда >= вероятности блокировки (B).
    n, a = 14, 10
    assert erlang_c(n, a) >= erlang_b(n, a)


def test_service_level_bounds():
    sl = service_level(14, 10, 180, 20)
    assert 0.0 <= sl <= 1.0


def test_service_level_grows_with_agents():
    # Больше агентов -> выше уровень сервиса.
    a, aht, t = 13.33, 240, 20
    assert service_level(18, a, aht, t) > service_level(15, a, aht, t)


def test_agents_for_sla():
    # 200 вызовов/час, AHT=240с, цель 80/20.
    a = 200 * 240 / 3600
    n = agents_for_sla(a, 240, 0.80, 20)
    assert service_level(n, a, 240, 20) >= 0.80
    # На один агент меньше — цель не достигается.
    assert service_level(n - 1, a, 240, 20) < 0.80


# ---------------------- Erlang A ----------------------

def test_erlang_a_converges_to_c():
    # При бесконечном терпении Erlang A -> Erlang C.
    a, n, aht = 10, 14, 180
    r = erlang_a(n, a, aht, patience=10**9)
    assert r["p_wait"] == pytest.approx(erlang_c(n, a), abs=1e-3)
    assert r["p_abandon"] == pytest.approx(0.0, abs=1e-3)


def test_erlang_a_has_abandonment():
    # При конечном терпении появляются отказы.
    r = erlang_a(11, 10, 180, 60)
    assert r["p_abandon"] > 0
    assert r["answered"] == pytest.approx(1 - r["p_abandon"])


def test_erlang_a_stable_when_overloaded():
    # Модель A корректна даже при N < A (где C неприменима).
    r = erlang_a(9, 10, 180, 60)
    assert 0 < r["p_abandon"] < 1
    assert math.isfinite(r["asa_sec"])


def test_erlang_a_less_wait_than_c():
    # Уходы сокращают ожидание: время по A не больше, чем по C.
    a, n, aht, pat = 10, 11, 180, 60
    r = erlang_a(n, a, aht, pat)
    c = erlang_c(n, a)
    wq_c = c * aht / (n - a)
    assert r["asa_sec"] <= wq_c + 1e-6


# ---------------------- offered_load ----------------------

def test_offered_load_basic():
    # 200 вызовов по 240 сек за 3600 сек -> 13.33 Эрл.
    assert offered_load(200, 240, 3600) == pytest.approx(13.3333, abs=1e-3)


def test_offered_load_simple():
    # 100 вызовов по 180 сек за час -> 5 Эрл.
    assert offered_load(100, 180, 3600) == pytest.approx(5.0)


def test_offered_load_zero_period():
    # Защита от деления на нуль.
    assert offered_load(100, 180, 0) == 0.0


def test_offered_load_feeds_erlang_b():
    # Нагрузка из исходных данных корректно идёт в Erlang B.
    a = offered_load(120, 180, 3600)   # 6 Эрл
    assert a == pytest.approx(6.0)
    assert 0 < erlang_b(10, a) < 1
