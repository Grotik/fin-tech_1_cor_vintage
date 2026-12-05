"""Примеры использования пакета cor_simulator для других групп.

Запуск из корня проекта:
    python examples/quickstart.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

# Позволяем запускать скрипт напрямую командой `python examples/quickstart.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from cor_simulator import (
    SeriesConfig,
    load_experiment_matrix,
    plot_series_vintages,
    save_simulation_results,
    simulate_experiments,
)


def example_from_dataframe() -> pd.DataFrame:
    """Способ 1 (рекомендуемый): передача матрицы параметров через pandas.DataFrame."""
    experiment_matrix = pd.DataFrame(
        [
            {
                "series": 1,
                "n_gen": 5,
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
                "n_gen": 4,
                "generation_date": "31.03.2024",
                "rep_date": "31.03.2025",
                "func_type": "log",
                "a0": 0.005,
                "a1": 0.025,
                "a2": None,
                "b": None,
                "c": 0.10,
            },
        ]
    )

    df = simulate_experiments(experiment_matrix, seed=42)
    return df


def example_from_configs() -> pd.DataFrame:
    """Способ 2: передача списка объектов SeriesConfig (удобно для автодополнения в IDE)."""
    configs = [
        SeriesConfig(
            series=1,
            n_gen=3,
            generation_date="31.01.2021",
            rep_date="31.03.2025",
            func_type="power",
            a0=0.005,
            a1=0.0005,
            a2=0.02,
            b=0.45,
            c=0.05,
        ),
        SeriesConfig(
            series=2,
            n_gen=3,
            generation_date="31.03.2024",
            rep_date="31.03.2025",
            func_type="log",
            a0=0.005,
            a1=0.025,
            c=0.10,
        ),
    ]
    return simulate_experiments(configs, seed=42)


def example_from_csv() -> pd.DataFrame:
    """Способ 3: загрузка матрицы параметров из CSV-файла."""
    csv_path = PROJECT_ROOT / "examples" / "experiment_matrix.csv"
    configs = load_experiment_matrix(csv_path)
    return simulate_experiments(configs, seed=42)


if __name__ == "__main__":
    df_from_matrix = example_from_dataframe()
    print("=== Пример 1: симуляция из DataFrame-матрицы ===")
    preview = df_from_matrix.head(8).copy()
    preview["generation_date"] = preview["generation_date"].dt.strftime("%d.%m.%Y")
    print(preview.to_string(index=False))
    print(f"Всего строк: {len(df_from_matrix)}\n")

    df_from_csv = example_from_csv()
    out_csv = PROJECT_ROOT / "output" / "quickstart_result.csv"
    save_simulation_results(df_from_csv, out_csv)
    print(f"=== Пример 3: результат из CSV сохранён в {out_csv} ===")

    plot_path = PROJECT_ROOT / "output" / "plots" / "quickstart_series_1.png"
    plot_series_vintages(df_from_csv, series_id=1, save_path=plot_path)
    print(f"График для серии 1 сохранён в {plot_path}")
