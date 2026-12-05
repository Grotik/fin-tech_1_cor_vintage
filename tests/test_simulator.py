"""Автоматические тесты для пакета cor_simulator.

Запуск из корня проекта:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import tempfile
import unittest
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from cor_simulator import (
    OUTPUT_COLUMNS,
    SeriesConfig,
    compute_base_cor,
    generate_vintage_dates,
    load_experiment_matrix,
    months_between,
    plot_series_vintages,
    save_simulation_results,
    simulate_experiments,
    simulate_series,
)


class TestModels(unittest.TestCase):
    def test_power_function_formula(self) -> None:
        t = np.array([4, 9, 16], dtype=np.float64)
        h = compute_base_cor(t, func_type="power", a0=0.01, a1=0.002, a2=0.03, b=0.5)
        expected = 0.03 * np.sqrt(t) + 0.002 * t + 0.01
        np.testing.assert_allclose(h, expected)

    def test_log_function_formula(self) -> None:
        t = np.array([4, 10, 50], dtype=np.float64)
        h = compute_base_cor(t, func_type="log", a0=0.005, a1=0.025)
        expected = 0.025 * np.log(t) + 0.005
        np.testing.assert_allclose(h, expected)

    def test_zero_error_parameter(self) -> None:
        cfg = SeriesConfig(
            series=1,
            n_gen=2,
            generation_date="31.01.2021",
            rep_date="31.03.2025",
            func_type="log",
            a0=0.005,
            a1=0.025,
            c=0.0,
        )
        df = simulate_series(cfg, rng=np.random.default_rng(1), include_base_h=True)
        np.testing.assert_allclose(df["r"].to_numpy(), 0.0)
        np.testing.assert_allclose(df["CoR"].to_numpy(), df["h"].to_numpy())

    def test_error_bounds_and_distribution(self) -> None:
        # Проверяем распределение r(t) ~ U[-c*h, c*h] на большой выборке
        cfg = SeriesConfig(
            series=1,
            n_gen=115,
            generation_date="31.01.2015",
            rep_date="31.03.2025",
            func_type="power",
            a0=0.01,
            a1=0.0005,
            a2=0.02,
            b=0.5,
            c=0.10,
        )
        df = simulate_series(cfg, rng=np.random.default_rng(123), include_base_h=True)
        rel_error = df["r"] / df["h"]

        # Все значения строго в [-c, c]
        self.assertTrue((rel_error >= -0.10).all())
        self.assertTrue((rel_error <= 0.10).all())

        # Для U[-c, c]: E = 0, std = c / sqrt(3)
        self.assertAlmostEqual(float(rel_error.mean()), 0.0, delta=0.003)
        self.assertAlmostEqual(float(rel_error.std()), 0.10 / np.sqrt(3), delta=0.003)

    def test_negative_base_h_does_not_crash(self) -> None:
        cfg = SeriesConfig(
            series=1,
            n_gen=1,
            generation_date="31.01.2024",
            rep_date="31.12.2024",
            func_type="log",
            a0=-1.0,
            a1=0.01,
            c=0.1,
        )
        df = simulate_series(cfg, rng=np.random.default_rng(7), include_base_h=True)
        np.testing.assert_allclose(df["CoR"], df["h"] + df["r"])
        self.assertTrue((df["r"].abs() <= 0.1 * df["h"].abs() + 1e-12).all())


class TestDatesAndRanges(unittest.TestCase):
    def test_month_end_progression_from_january(self) -> None:
        dates = generate_vintage_dates(pd.Timestamp("2021-01-31"), 4)
        expected = [
            pd.Timestamp("2021-01-31"),
            pd.Timestamp("2021-02-28"),
            pd.Timestamp("2021-03-31"),
            pd.Timestamp("2021-04-30"),
        ]
        self.assertEqual(dates, expected)

    def test_month_end_progression_from_february_and_leap_year(self) -> None:
        dates = generate_vintage_dates(pd.Timestamp("2024-02-29"), 3)
        expected = [
            pd.Timestamp("2024-02-29"),
            pd.Timestamp("2024-03-31"),
            pd.Timestamp("2024-04-30"),
        ]
        self.assertEqual(dates, expected)

    def test_mid_month_progression(self) -> None:
        dates = generate_vintage_dates(pd.Timestamp("2021-01-15"), 3)
        expected = [
            pd.Timestamp("2021-01-15"),
            pd.Timestamp("2021-02-15"),
            pd.Timestamp("2021-03-15"),
        ]
        self.assertEqual(dates, expected)

    def test_months_between_matches_assignment_example(self) -> None:
        self.assertEqual(
            months_between(pd.Timestamp("2021-01-31"), pd.Timestamp("2025-03-31")), 50
        )
        self.assertEqual(
            months_between(pd.Timestamp("2021-02-28"), pd.Timestamp("2025-03-31")), 49
        )
        self.assertEqual(
            months_between(pd.Timestamp("2024-03-31"), pd.Timestamp("2025-03-31")), 12
        )

    def test_t_range_per_vintage(self) -> None:
        cfg = SeriesConfig(
            series=1,
            n_gen=2,
            generation_date="31.01.2021",
            rep_date="31.03.2025",
            func_type="power",
            a0=0.005,
            a1=0.0005,
            a2=0.02,
            b=0.45,
            c=0.05,
        )
        df = simulate_series(cfg, rng=np.random.default_rng(42))

        gen1 = df[df["generation_date"] == pd.Timestamp("2021-01-31")]["t"].tolist()
        gen2 = df[df["generation_date"] == pd.Timestamp("2021-02-28")]["t"].tolist()

        self.assertEqual(gen1, list(range(4, 51)))
        self.assertEqual(gen2, list(range(4, 50)))

    def test_young_vintages_are_skipped_with_warning(self) -> None:
        # 31.10.2024 -> 31.03.2025: 5 мес. (есть t=4,5)
        # 30.11.2024 -> 31.03.2025: 4 мес. (есть t=4)
        # 31.12.2024 -> 31.03.2025: 3 мес. (< 4, пропускается)
        cfg = SeriesConfig(
            series=1,
            n_gen=3,
            generation_date="31.10.2024",
            rep_date="31.03.2025",
            func_type="log",
            a0=0.01,
            a1=0.02,
            c=0.05,
        )
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            df = simulate_series(cfg, rng=np.random.default_rng(0))

        self.assertEqual(len(caught), 1)
        self.assertEqual(df["generation_date"].nunique(), 2)
        self.assertEqual(len(df), 3)  # t=4,5 для окт. + t=4 для нояб.


class TestExperimentMatrixAndIO(unittest.TestCase):
    def setUp(self) -> None:
        self.matrix_df = pd.DataFrame(
            [
                {
                    "n_gen": 3,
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
                    "n_gen": 2,
                    "generation_date": "31.03.2024",
                    "rep_date": "31.03.2025",
                    "func_type": "log",
                    "a0": 0.005,
                    "a1": 0.025,
                    "a2": np.nan,
                    "b": np.nan,
                    "c": 0.10,
                },
            ]
        )

    def test_exact_output_columns_and_log_nans(self) -> None:
        df = simulate_experiments(self.matrix_df, seed=42)
        self.assertEqual(list(df.columns), OUTPUT_COLUMNS)
        self.assertEqual(sorted(df["series"].unique().tolist()), [1, 2])

        # В серии 1 (power) a2 и b заполнены
        s1 = df[df["series"] == 1]
        self.assertTrue(s1["a2"].notna().all())
        self.assertTrue(s1["b"].notna().all())

        # В серии 2 (log) a2 и b — NaN
        s2 = df[df["series"] == 2]
        self.assertTrue(s2["a2"].isna().all())
        self.assertTrue(s2["b"].isna().all())

    def test_reproducibility_with_seed(self) -> None:
        df1 = simulate_experiments(self.matrix_df, seed=2025)
        df2 = simulate_experiments(self.matrix_df, seed=2025)
        df3 = simulate_experiments(self.matrix_df, seed=2026)

        pd.testing.assert_frame_equal(df1, df2)
        self.assertFalse(np.allclose(df1["CoR"].to_numpy(), df3["CoR"].to_numpy()))

    def test_csv_roundtrip_and_date_format(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            matrix_csv = tmp / "matrix.csv"
            self.matrix_df.to_csv(matrix_csv, index=False)

            configs = load_experiment_matrix(matrix_csv)
            df = simulate_experiments(configs, seed=42)

            out_csv = tmp / "result.csv"
            save_simulation_results(df, out_csv)

            loaded = pd.read_csv(out_csv)
            self.assertEqual(list(loaded.columns), OUTPUT_COLUMNS)
            self.assertEqual(loaded.loc[0, "generation_date"], "31.01.2021")
            self.assertEqual(len(loaded), len(df))

            # Проверяем генерацию графика без ошибок
            plot_path = tmp / "series_1.png"
            plot_series_vintages(df, series_id=1, save_path=plot_path)
            self.assertTrue(plot_path.exists())


class TestValidation(unittest.TestCase):
    def test_power_missing_a2_or_b_raises(self) -> None:
        with self.assertRaises(ValueError):
            SeriesConfig(
                n_gen=2,
                generation_date="31.01.2021",
                rep_date="31.03.2025",
                func_type="power",
                a0=0.01,
                a1=0.001,
                c=0.05,
            )

    def test_invalid_dates_order_raises(self) -> None:
        with self.assertRaises(ValueError):
            SeriesConfig(
                n_gen=2,
                generation_date="31.05.2025",
                rep_date="31.03.2025",
                func_type="log",
                a0=0.01,
                a1=0.02,
                c=0.05,
            )

    def test_negative_c_raises(self) -> None:
        with self.assertRaises(ValueError):
            SeriesConfig(
                n_gen=2,
                generation_date="31.01.2021",
                rep_date="31.03.2025",
                func_type="log",
                a0=0.01,
                a1=0.02,
                c=-0.01,
            )

    def test_duplicate_series_ids_raises(self) -> None:
        configs = [
            SeriesConfig(
                series=1,
                n_gen=1,
                generation_date="31.01.2021",
                rep_date="31.03.2025",
                func_type="log",
                a0=0.01,
                a1=0.02,
                c=0.05,
            ),
            SeriesConfig(
                series=1,
                n_gen=1,
                generation_date="31.03.2024",
                rep_date="31.03.2025",
                func_type="log",
                a0=0.01,
                a1=0.02,
                c=0.05,
            ),
        ]
        with self.assertRaises(ValueError):
            simulate_experiments(configs)

    def test_unknown_func_type_raises(self) -> None:
        with self.assertRaises(ValueError):
            SeriesConfig(
                n_gen=1,
                generation_date="31.01.2021",
                rep_date="31.03.2025",
                func_type="exponential",  # type: ignore[arg-type]
                a0=0.01,
                a1=0.02,
                c=0.05,
            )


if __name__ == "__main__":
    unittest.main()
