"""
01_generate_dataset.py
----------------------
Deterministically builds dataset/processed/dataset_jemaat_final.csv directly from
raw standardized Gerejasoft Excel exports (no dependency on old_csv).
Filters footer rows (No. == 'Total') and computes the GKB verified target label.
"""

from datetime import date
import os
import sys

sys.path.append(os.path.dirname(__file__))
from feature_engineering import build_base_dataset_from_raw_files  # noqa: E402


def main():
    final_csv = "dataset/processed/dataset_jemaat_final.csv"
    os.makedirs(os.path.dirname(final_csv), exist_ok=True)

    print("Reconstructing base adult congregation dataset purely from raw Gerejasoft exports...")
    df_new = build_base_dataset_from_raw_files(
        file_prev="dataset/standardized/umum_2024.xlsx",
        file_base="dataset/standardized/umum_2025.xlsx",
        file_target="dataset/standardized/umum_2026.xlsx",
        file_pw="dataset/standardized/pw_2025_2026.xlsx",
        file_usindah="dataset/standardized/usindah_2024_2026.xlsx",
        year_prev=2024,
        year_base=2025,
        year_target=2026,
        start_prev=date(2024, 11, 10),
        cutoff_target=date(2026, 7, 19),
        weeks_base=52,
        weeks_target=29,
        drop_ratio=0.5,
    )

    df_new.to_csv(final_csv, index=False)
    print(f"Saved {len(df_new)} unique adult members to {final_csv}")
    print("Class Distribution:")
    print(df_new["Risiko_Turun"].value_counts())


if __name__ == "__main__":
    main()
