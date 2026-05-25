"""Ядро расчётов Эрланга — без GUI-зависимостей. Erlang B, C, A."""
import math

def erlang_b(n, a):
    n = int(n)
    if n < 0 or a < 0:
        return float("nan")
    b = 1.0
    for i in range(1, n + 1):
        b = (a * b) / (i + a * b)
    return b

def erlang_c(n, a):
    n = int(n)
    if n <= a:
        return 1.0
    b = erlang_b(n, a)
    return b / (1.0 - (a / n) * (1.0 - b))

def service_level(n, a, aht, t):
    if n <= a:
        return 0.0
    c = erlang_c(n, a)
    return 1.0 - c * math.exp(-(n - a) * t / aht)

def lines_for_gos(a, gos):
    n = 1
    while erlang_b(n, a) > gos and n < 100000:
        n += 1
    return n

def agents_for_sla(a, aht, sla_target, t):
    n = max(1, math.ceil(a) + 1)
    while service_level(n, a, aht, t) < sla_target and n < 100000:
        n += 1
    return n

# ---------- Erlang A (Palm / Garnett) ----------
# Модель M/M/N+M: с учётом нетерпеливости абонентов (abandonment).
# theta = 1 / средн.время терпения; используем интеграл функции A(x,y).
def _erlang_a_components(n, a, theta_ratio):
    """
    n      - число агентов
    a      - предлагаемая нагрузка A = lambda / mu (Эрланги)
    theta_ratio - отношение интенсивности ухода к интенсивности обслуживания: theta/mu
                  (= avg_service_time / avg_patience_time)
    Возвращает (P_wait, P_abandon, ASA_ratio) где времена даны в долях AHT.
    Реализация по аппроксимации Garnett et al. через функцию J.
    """
    n = int(n)
    if theta_ratio <= 0:
        # вырождается в Erlang C
        c = erlang_c(n, a)
        if n <= a:
            return 1.0, 1.0, float("inf")
        asa = c / (n - a)
        return c, 0.0, asa

    # Вычисляем по рекуррентной схеме (метод Mandelbaum-Zeltyn / Garnett)
    # rho = a/n
    rho = a / n
    # E = erlang B
    E = erlang_b(n, a)
    # x = n*theta_ratio ... используем ряд для функции ожидания
    # A_func(n, x): интеграл, аппроксимируем рядом
    # P(W>0) для Erlang A:
    #   Используем формулу через "функцию J":
    #   J = sum_{k>=0} (a^k) / prod_{i=1..k}(n + i*theta_ratio) ... начиная с k=1
    # Вероятность ожидания:
    #   Pw = 1 / (1 + (1 - rho)/E_term ... ) — применим устойчивый ряд.
    # Реализуем напрямую стационарное распределение M/M/n+M.
    # Состояния 0..n: как M/M/n. Состояния n+j (j>=1): очередь с уходами.
    # p_k для k<=n пропорциональны a^k/k!
    # p_{n+j} пропорц. p_n * prod_{i=1..j} a/(n + i*theta_ratio)
    # Нормируем.
    # Логарифмически устойчиво:
    log_terms = []
    # k = 0..n
    lt = 0.0  # log(a^0/0!) = 0
    log_terms.append(0.0)
    for k in range(1, n + 1):
        lt += math.log(a) - math.log(k)
        log_terms.append(lt)
    log_pn = log_terms[n]
    # очередь
    queue_logs = []
    cur = log_pn
    j = 0
    # суммируем пока вклад значим
    while True:
        j += 1
        cur += math.log(a) - math.log(n + j * theta_ratio)
        queue_logs.append(cur)
        if cur < log_pn - 60 and j > 5:  # вклад ничтожен
            break
        if j > 100000:
            break
    all_logs = log_terms + queue_logs
    mx = max(all_logs)
    Z = sum(math.exp(l - mx) for l in all_logs)  # нормировочная (масштаб. на exp(mx))
    # P_wait = сумма по очереди (состояния >= n, т.е. p_n и далее? ожидание при k>=n)
    # Абонент ждёт, если все агенты заняты: состояния k>=n.
    wait_logs = [log_terms[n]] + queue_logs
    Pwait = sum(math.exp(l - mx) for l in wait_logs) / Z
    # Вероятность ухода (abandonment): P_ab = (theta/lambda)*E[Q]
    #   E[Q] = sum_{j>=1} j * p_{n+j}
    #   lambda = a*mu, theta = theta_ratio*mu -> theta/lambda = theta_ratio/a
    EQ = 0.0
    for j, l in enumerate(queue_logs, start=1):
        EQ += j * math.exp(l - mx)
    EQ /= Z
    P_ab = (theta_ratio / a) * EQ if a > 0 else 0.0
    # ASA (среднее время ожидания в долях AHT) = E[Q]/lambda * mu = E[Q]/a
    ASA_ratio = EQ / a if a > 0 else 0.0
    return Pwait, P_ab, ASA_ratio

def erlang_a(n, a, aht, patience):
    """
    Возвращает dict с метриками Erlang A.
    n - агенты, a - нагрузка (Эрл), aht - ср.время обслуж.(сек),
    patience - ср.время терпения абонента до ухода (сек).
    """
    theta_ratio = aht / patience if patience > 0 else 0.0
    Pwait, P_ab, ASA_ratio = _erlang_a_components(n, a, theta_ratio)
    asa_sec = ASA_ratio * aht
    return {
        "p_wait": Pwait,
        "p_abandon": P_ab,
        "asa_sec": asa_sec,
        "occupancy": a / n if n else 0.0,
        "answered": 1.0 - P_ab,
    }


# ---------- расчёт нагрузки A ----------
def offered_load(calls, call_seconds, period_seconds):
    """Предлагаемая нагрузка A в эрлангах из исходных данных.

    calls          - число вызовов за период
    call_seconds   - средняя длительность одного вызова, сек
    period_seconds - длительность периода наблюдения, сек

    A = (число вызовов × средняя длительность) / период.
    """
    if period_seconds <= 0:
        return 0.0
    return (calls * call_seconds) / period_seconds


# ---------- форматирование ----------
def fmt_pct(x):
    """Форматирует долю как процент с разумной точностью."""
    if not math.isfinite(x):
        return "—"
    if x != 0 and abs(x) < 1e-4:
        return f"{x * 100:.2e}%"
    return f"{x * 100:.3f}%"


def fmt_time(seconds):
    """Форматирует время в секундах либо минутах."""
    if not math.isfinite(seconds):
        return "—"
    return f"{seconds:.1f} сек" if seconds < 60 else f"{seconds / 60:.2f} мин"
