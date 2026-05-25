# Калькулятор Эрланга

<img src="assets/icon_256.png" alt="Иконка приложения" width="120" align="right">

Desktop-приложение для расчётов по теории массового обслуживания: модели
**Erlang B**, **Erlang C** и **Erlang A** с экспортом результатов в Word
(ход расчёта, формулы, сноски и библиография).

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Platform](https://img.shields.io/badge/platform-Windows%2011-lightgrey)

## Возможности

- **Erlang B** — система с потерями (телефонные линии, транки): расчёт вероятности
  блокировки или подбор минимального числа линий по целевому GoS.
- На каждой вкладке нагрузку **A** можно ввести напрямую или **рассчитать
  из исходных данных**: числа вызовов, средней длительности вызова и периода
  (`A = вызовов × длительность ÷ период`). Этот шаг попадает и в Word-отчёт.
- **Таблица B** — несколько потоков нагрузки построчно (направления, филиалы, услуги)
  с расчётом по каждой строке и суммированием итогов.
- **Erlang C** — система с ожиданием (очереди): вероятность ожидания, среднее время
  ожидания, загрузка операторов.
- **Erlang A** — модель с отказами от ожидания (нетерпеливые абоненты, abandonment).
- **Call-центр (SLA)** — подбор числа агентов под целевой уровень сервиса вида
  «80% вызовов отвечены за 20 секунд».
- Понятные пояснения к каждому параметру: видимый текст под полем и всплывающая
  подсказка по значку ⓘ.
- **Экспорт в Word** на каждой вкладке: титульный лист, исходные данные, формулы,
  пошаговый ход расчёта с подстановкой чисел, сноски и библиография.
  Примеры: [`docs/sample-report-erlang-b.docx`](docs/sample-report-erlang-b.docx)
  (с расчётом нагрузки A из вызовов) и
  [`docs/sample-report-erlang-a.docx`](docs/sample-report-erlang-a.docx).

## Установка и запуск

Требуется Python 3.10+ ([python.org](https://www.python.org/); при установке
на Windows отметьте галочку **«Add Python to PATH»**). Модуль `tkinter` входит
в стандартную поставку Python.

```bash
git clone https://github.com/your-username/erlang-calculator.git
cd erlang-calculator
pip install -r requirements.txt
python run.py
```

Либо как устанавливаемый пакет:

```bash
pip install .
erlang-calculator
```

## Сборка .exe для Windows

### Вариант A — локально

```bash
pip install -r requirements-dev.txt
pyinstaller --onefile --windowed --name ErlangCalculator ^
  --icon assets/icon.ico --add-data "assets;assets" --collect-all docx run.py
```

Готовый файл появится в `dist/ErlangCalculator.exe` — он самодостаточный
и запускается на любом Windows 11 без установленного Python. Иконка приложения
уже встроена.

### Вариант B — через GitHub Actions (без своего Windows)

В репозитории есть workflow [`build-windows-exe`](.github/workflows/build-windows-exe.yml).
Откройте вкладку **Actions → build-windows-exe → Run workflow** — GitHub соберёт
`.exe` на своём Windows-раннере и приложит его к артефактам сборки. При создании
релиза `.exe` автоматически прикрепляется к нему.

## Формула нагрузки

Нагрузка измеряется в эрлангах (Эрл):

```
A = (число вызовов за период × средняя длительность вызова в секундах) ÷ период в секундах
```

Например, 200 вызовов в час по 240 секунд:  `A = 200 × 240 / 3600 = 13,33 Эрл`.

## Структура проекта

```
erlang-calculator/
├── erlang_calc/            # пакет приложения
│   ├── __init__.py         # публичный API расчётов
│   ├── __main__.py         # запуск: python -m erlang_calc
│   ├── core.py             # математика Erlang B / C / A
│   ├── report.py           # генерация Word-отчёта
│   ├── gui.py              # графический интерфейс (Tkinter)
│   └── app.py              # точка входа
├── assets/                 # иконки приложения (.ico, .png)
├── tests/                  # тесты (pytest)
├── docs/                   # образцы отчётов
├── .github/workflows/      # CI: тесты и сборка .exe
├── run.py                  # запуск и точка сборки PyInstaller
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
├── LICENSE
└── README.md
```

## Тесты

```bash
pip install -r requirements-dev.txt
pytest
```

## Использование как библиотеки

Расчётное ядро не зависит от интерфейса и может использоваться отдельно:

```python
from erlang_calc import erlang_b, erlang_c, erlang_a, lines_for_gos

erlang_b(14, 10)          # вероятность блокировки: ~0.0568
lines_for_gos(10, 0.01)   # линий для GoS 1%: 18
erlang_c(14, 10)          # вероятность ожидания
erlang_a(11, 10, 180, 60) # метрики с учётом отказов (dict)
```

## Теоретическая основа

Расчёты опираются на классические работы по теории массового обслуживания:
A. K. Erlang (1917), C. Palm (1953), O. Garnett, A. Mandelbaum, M. Reiman (2002),
L. Kleinrock (1975), а также рекомендацию ITU-T E.520. Полный список —
в библиографии генерируемых отчётов.

## Автор

Программа разработана **Трусовым И.П.**
E-mail: [i@sb-p.ru](mailto:i@sb-p.ru)

Контакты и сведения о программе также доступны в приложении: меню
**Справка → О программе**, и на титульном листе каждого Word-отчёта.

## Лицензия

[MIT](LICENSE)
