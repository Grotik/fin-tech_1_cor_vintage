"""Точка входа командной строки (CLI) для симуляции винтажей Cost of Risk.

Пример запуска:
    python main.py --input examples/experiment_matrix.csv --output output/cor_simulated.csv --seed 42
    python main.py --input examples/experiment_matrix.csv --output output/cor_simulated.csv --seed 42 --plot-dir output/plots
"""

from __future__ import annotations

import argparse
from pathlib import Path

from cor_simulator import (
    load_experiment_matrix,
    plot_series_vintages,
    save_simulation_results,
    simulate_experiments,
)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Симуляция данных о Cost of Risk (CoR) по поколениям кредитного портфеля."
    )
    parser.add_argument(
        "-i",
        "--input",
        type=Path,
        default=Path("examples/experiment_matrix.csv"),
        help="Путь к CSV-файлу с матрицей параметров экспериментов "
        "(по умолчанию: examples/experiment_matrix.csv).",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("output/cor_simulated.csv"),
        help="Путь для сохранения итоговой таблицы CSV "
        "(по умолчанию: output/cor_simulated.csv).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Зерно генератора случайных чисел для воспроизводимости (необязательно).",
    )
    parser.add_argument(
        "--sep",
        type=str,
        default=",",
        help="Разделитель столбцов в CSV (по умолчанию: ',').",
    )
    parser.add_argument(
        "--include-func-type",
        action="store_true",
        help="Добавить в выходную таблицу дополнительный столбец 'func_type'.",
    )
    parser.add_argument(
        "--include-base-h",
        action="store_true",
        help="Добавить в выходную таблицу столбец 'h' (базовое значение без шума).",
    )
    parser.add_argument(
        "--plot-dir",
        type=Path,
        default=None,
        help="Папка для сохранения PNG-графиков по каждой серии (если не указана, графики не строятся).",
    )
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()

    configs = load_experiment_matrix(args.input, sep=args.sep)
    result_df = simulate_experiments(
        configs,
        seed=args.seed,
        include_func_type=args.include_func_type,
        include_base_h=args.include_base_h,
    )

    saved_path = save_simulation_results(result_df, args.output, sep=args.sep)

    print(f"Обработано серий: {len(configs)}")
    print(f"Сгенерировано строк: {len(result_df)}")
    print(f"Результат сохранён в: {saved_path}")

    if not result_df.empty:
        preview = result_df.head(10).copy()
        preview["generation_date"] = preview["generation_date"].dt.strftime("%d.%m.%Y")
        print("\nПервые 10 строк результата:")
        print(preview.to_string(index=False))

    if args.plot_dir is not None and not result_df.empty:
        for cfg in configs:
            if (result_df["series"] == cfg.series).any():
                plot_file = args.plot_dir / f"series_{cfg.series}.png"
                plot_series_vintages(result_df, series_id=cfg.series, save_path=plot_file)
        print(f"Графики сохранены в папку: {args.plot_dir}")


if __name__ == "__main__":
    main()
