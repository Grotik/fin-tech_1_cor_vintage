# Моделирование винтажей просрочки (Cost of Risk Simulator)

Учебный Python-пакет для симуляции синтетических данных о динамике **Cost of Risk (CoR)** по поколениям (винтажам) кредитного портфеля. Код спроектирован так, чтобы другие группы могли легко импортировать его в свои скрипты и ноутбуки или запускать из командной строки.

---

## Математическая модель

Для каждого поколения кредитов и каждого месяца $t$ моделируется фактическое значение Cost of Risk:

$$\mathrm{CoR}(t) = h(a, b, t) + r(t)$$

Поддерживаются два вида базовой функции $h(a, b, t)$:

| `func_type` | Формула | Обязательные параметры |
|---|---|---|
| `"power"` (или `1`) | $h(a, b, t) = a_2 t^b + a_1 t + a_0$ | `a0`, `a1`, `a2`, `b` |
| `"log"` (или `2`) | $h(a, t) = a_1 \ln(t) + a_0$ | `a0`, `a1` (`a2` и `b` не задаются) |

- **Погрешность** $r(t)$ распределена равномерно на отрезке $[-c \cdot h(a, b, t), c \cdot h(a, b, t)]$ (в общем виде $[-c|h|, c|h|]$).
- **Диапазон месяцев** $t$: все целые числа из $[4, T_{\max}]$, где $T_{\max}$ — разность в полных месяцах `rep_date - generation_date`. Если возраст поколения на отчётную дату меньше 4 месяцев, оно пропускается с предупреждением `UserWarning`.
- **Поколения кредитов**: формируются ежемесячно начиная с `generation_date` в количестве `n_gen` штук. Если первая дата — конец месяца (например, `31.01.2021`), все последующие поколения также берутся на конец месяца (`28.02.2021`, `31.03.2021`, `30.04.2021`, ...).

---

## Структура проекта

```text
.
├── cor_simulator/           # Основной пакет для импорта другими группами
│   ├── __init__.py          # Публичный API пакета
│   ├── models.py            # Функции h(a, b, t) и генерация погрешности r(t)
│   ├── config.py            # SeriesConfig, валидация параметров и чтение CSV-матрицы
│   ├── simulator.py         # Расчёт дат, симуляция серий и сохранение результатов
│   └── visualization.py     # Построение графиков винтажных кривых CoR(t)
├── examples/
│   ├── experiment_matrix.csv # Готовый пример матрицы параметров экспериментов
│   └── quickstart.py         # Примеры запуска из Python (DataFrame, SeriesConfig, CSV)
├── tests/
│   └── test_simulator.py     # Автоматические unit-тесты
├── cor_simulation.ipynb            # Ноутбук поверх пакета cor_simulator (Run All -> CSV, графики и записка)
├── cor_simulation_standalone.ipynb # Полностью автономный ноутбук (работает одним файлом в Colab/Jupyter без cor_simulator/)
├── main.py                   # Запуск из командной строки (CLI)
├── requirements.txt          # Зависимости (numpy, pandas, matplotlib)
└── README.md
```

---

## Установка зависимостей

Требуется Python 3.10+.

```bash
pip install -r requirements.txt
```

> Примечание: `matplotlib` нужен только при вызове `plot_series_vintages` (или флага `--plot-dir`). Для самой симуляции достаточно `numpy` и `pandas`.

---

## Быстрый старт для других групп

### Вариант 1: Использование из Python через матрицу `pandas.DataFrame`

```python
import pandas as pd
from cor_simulator import simulate_experiments, save_simulation_results

experiment_matrix = pd.DataFrame([
    {
        "series": 1,
        "n_gen": 12,
        "generation_date": "31.01.2021",
        "rep_date": "31.03.2025",
        "func_type": "power",
        "a0": 0.005,
        "a1": 0.0005,
        "a2": 0.02,
        "b": 0.45,
        "c": 0.05,
    },
    {
        "series": 2,
        "n_gen": 6,
        "generation_date": "31.03.2024",
        "rep_date": "31.03.2025",
        "func_type": "log",
        "a0": 0.005,
        "a1": 0.025,
        "a2": None,
        "b": None,
        "c": 0.10,
    },
])

# Параметр seed фиксирует генератор случайных чисел для воспроизводимости
df = simulate_experiments(experiment_matrix, seed=42)
print(df.head())

# При необходимости можно сохранить в CSV (даты в формате DD.MM.YYYY)
save_simulation_results(df, "output/cor_simulated.csv")
```

### Вариант 2: Использование из Python через `SeriesConfig` или CSV

```python
from cor_simulator import SeriesConfig, load_experiment_matrix, simulate_experiments

# Из списка SeriesConfig
configs = [
    SeriesConfig(
        series=1,
        n_gen=12,
        generation_date="31.01.2021",
        rep_date="31.03.2025",
        func_type="power",
        a0=0.005,
        a1=0.0005,
        a2=0.02,
        b=0.45,
        c=0.05,
    ),
]
df = simulate_experiments(configs, seed=42)

# Или напрямую из CSV-матрицы
configs_csv = load_experiment_matrix("examples/experiment_matrix.csv")
df_csv = simulate_experiments(configs_csv, seed=42)
```

### Вариант 3: Запуск из командной строки (CLI)

```bash
python main.py \
    --input examples/experiment_matrix.csv \
    --output output/cor_simulated.csv \
    --seed 42 \
    --plot-dir output/plots
```

### Вариант 4: Запуск через Jupyter-ноутбук

- Если скачан весь репозиторий — откройте [cor_simulation.ipynb](cor_simulation.ipynb), при необходимости измените матрицу `experiment_matrix` и нажмите **Run All**.
- Если нужен **один автономный файл** (например, для Google Colab или сдачи в LMS без папки `cor_simulator/`) — используйте [cor_simulation_standalone.ipynb](cor_simulation_standalone.ipynb).

Оба ноутбука выводят таблицу, строят графики, содержат аналитическую записку и сохраняют итоговый файл `output/cor_simulated.csv`.

---

## Формат входной матрицы и выходной таблицы

### Входная матрица параметров (строка = 1 серия эксперимента)

| Столбец | Обязательный | Описание | Пример |
|---|---|---|---|
| `series` | Нет | Номер серии (если не указан — нумеруется `1, 2, ...`) | `1` |
| `n_gen` | Да | Количество поколений кредитов ($N_{gen} \ge 1$) | `12` |
| `generation_date` | Да | Дата первого поколения (`DD.MM.YYYY` или `YYYY-MM-DD`) | `31.01.2021` |
| `rep_date` | Да | Отчётная дата (`DD.MM.YYYY` или `YYYY-MM-DD`) | `31.03.2025` |
| `func_type` | Да | Тип функции: `"power"` (или `1`) / `"log"` (или `2`) | `power` |
| `a0`, `a1` | Да | Коэффициенты $a_0, a_1$ | `0.005`, `0.0005` |
| `a2`, `b` | Только для `"power"` | Коэффициент $a_2$ и степень $b$ (для `"log"` — пусто / `None`) | `0.02`, `0.45` |
| `c` | Да | Предельная относительная погрешность ($c \ge 0$) | `0.05` |

### Выходная таблица

По умолчанию возвращаются ровно 10 столбцов в порядке из постановки задачи:

| `series` | `generation_date` | `t` | `a0` | `a1` | `a2` | `b` | `c` | `r` | `CoR` |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 31.01.2021 | 4 | 0.005 | 0.0005 | 0.02 | 0.45 | 0.05 | 0.001214 | 0.045536 |

- Для серий с функцией `"log"` в столбцах `a2` и `b` стоит `NaN`.
- Внутри `DataFrame` столбец `generation_date` имеет тип `datetime64[ns]` (удобно для фильтрации и графиков), а при сохранении через `save_simulation_results` форматируется как `DD.MM.YYYY`.
- При необходимости можно передать флаги `include_func_type=True` и/или `include_base_h=True` в `simulate_experiments`, чтобы добавить столбцы `func_type` и `h` (значение без шума).

---

## Проверка и тесты

```bash
python -m unittest discover -s tests -v
```
