"""
Feature Engineering & Schema Centralization Module for Jemaat Church Attendance.
Single Source of Truth for the 11 locked model features, raw Gerejasoft ingestion,
year-agnostic rolling-window validation, and categorical normalization.
"""

from __future__ import annotations

import glob
import json
import os
import re
from datetime import date, datetime
from typing import Any

import numpy as np
import pandas as pd
from thefuzz import fuzz


# -------------------------------------------------------------
# STANDARDIZED PIPELINE CONSTANTS (Single Source of Truth - DRY)
# -------------------------------------------------------------
FEATURES = [
    "Gender",
    "Wilayah",
    "Total_Hadir_2024",
    "Total_Hadir_2025",
    "Active_Months_2025",
    "Variability_2025",
    "Trend_H2_H1_2025",
    "Rasio_Hari_Raya",
    "Total_Hadir_Komisi_2025",
    "Jumlah_Anak_Aktif_2025",
    "Anak_Berhenti",
]
CATEGORICAL_FEATURES = ["Gender", "Wilayah"]
NUMERICAL_FEATURES = [
    "Total_Hadir_2024",
    "Total_Hadir_2025",
    "Active_Months_2025",
    "Variability_2025",
    "Trend_H2_H1_2025",
    "Rasio_Hari_Raya",
    "Total_Hadir_Komisi_2025",
    "Jumlah_Anak_Aktif_2025",
    "Anak_Berhenti",
]
TARGET = "Risiko_Turun"
ID_COL = "Nomor"
EXCLUDED = ["Total_Hadir_2026"]

# Forbidden features per thesis modeling rules (must never enter model input matrix)
FORBIDDEN_FEATURE_KEYWORDS = ("sesi", "jam_check", "jam check", "checkin", "check_in", "waktu_hadir")

# Formal 11-Feature Input Schema (used by validation, /api/metadata, Simulator, and ModelInfo)
FEATURE_SCHEMA: list[dict[str, Any]] = [
    {
        "key": "Gender",
        "label_id": "Jenis Kelamin",
        "group": "Demografi",
        "dtype": "categorical",
        "valid_range": "Pria / Wanita / Unknown",
        "allowed_values": ["Pria", "Wanita", "Unknown"],
        "source": "Master Data Jemaat (Gerejasoft)",
        "description": "Jenis kelamin jemaat dewasa; nilai kosong diimputasi menjadi Unknown.",
        "example": "Wanita",
        "aliases": ["jenis_kelamin", "jk", "sex"],
    },
    {
        "key": "Wilayah",
        "label_id": "Wilayah Pelayanan",
        "group": "Demografi",
        "dtype": "categorical",
        "valid_range": "Wilayah 1–12, LK (Luar Kota), Unknown (dinamis)",
        "allowed_values": None,
        "source": "Master Data Jemaat (Gerejasoft)",
        "description": "Kode wilayah pelayanan domisili jemaat (di-encode secara dinamis dengan OneHotEncoder).",
        "example": "6",
        "aliases": ["wilayah_pelayanan", "kode_wilayah"],
    },
    {
        "key": "Total_Hadir_2024",
        "label_id": "Total Hadir Periode Awal (2024)",
        "group": "Kehadiran Ibadah Umum",
        "dtype": "integer",
        "min_val": 0,
        "max_val": 53,
        "valid_range": "0 – 8 (efektif 10 Nov–31 Des 2024)",
        "source": "Presensi Ibadah Umum Periode Awal",
        "description": "Jumlah kehadiran hari Minggu unik pada jendela efektif periode awal (10 Nov–31 Des 2024).",
        "example": 4,
        "aliases": ["total_hadir_periode_awal", "hadir_periode_awal", "total_hadir_prev"],
    },
    {
        "key": "Total_Hadir_2025",
        "label_id": "Total Hadir Periode Dasar (2025)",
        "group": "Kehadiran Ibadah Umum",
        "dtype": "integer",
        "min_val": 0,
        "max_val": 53,
        "valid_range": "0 – 52 minggu",
        "source": "Presensi Ibadah Umum Periode Dasar",
        "description": "Total kehadiran hari Minggu unik sepanjang tahun dasar (52 minggu). Nilai 0 memicu status arsip Tidak Aktif di dasbor.",
        "example": 24,
        "aliases": ["total_hadir_periode_dasar", "hadir_periode_dasar", "total_hadir_base"],
    },
    {
        "key": "Active_Months_2025",
        "label_id": "Jumlah Bulan Aktif",
        "group": "Kehadiran Ibadah Umum",
        "dtype": "integer",
        "min_val": 0,
        "max_val": 12,
        "valid_range": "0 – 12 bulan",
        "source": "Ekstraksi Bulanan Ibadah Umum",
        "description": "Banyaknya bulan kalender dengan minimal 1 kali kehadiran ibadah Minggu pada periode dasar.",
        "example": 10,
        "aliases": ["active_months", "bulan_aktif", "active_months_base"],
    },
    {
        "key": "Variability_2025",
        "label_id": "Variabilitas Kehadiran Bulanan",
        "group": "Kehadiran Ibadah Umum",
        "dtype": "float",
        "min_val": 0.0,
        "max_val": 10.0,
        "valid_range": "≥ 0.0 (standar deviasi bulanan)",
        "source": "Ekstraksi Statistik Bulanan",
        "description": "Standar deviasi populasi (ddof=0) jumlah kehadiran per bulan sepanjang 12 bulan periode dasar.",
        "example": 1.15,
        "aliases": ["variability", "variabilitas", "variability_base"],
    },
    {
        "key": "Trend_H2_H1_2025",
        "label_id": "Tren Kehadiran Semester 2 vs 1",
        "group": "Kehadiran Ibadah Umum",
        "dtype": "integer",
        "min_val": -30,
        "max_val": 30,
        "valid_range": "-26 s.d. +26",
        "source": "Ekstraksi Momentum Semester",
        "description": "Selisih total kehadiran Semester 2 (Jul–Des) dikurangi Semester 1 (Jan–Jun). Nilai negatif menandakan tren menurun.",
        "example": -4,
        "aliases": ["trend_h2_h1", "tren_h2_h1", "trend_h2_h1_base"],
    },
    {
        "key": "Rasio_Hari_Raya",
        "label_id": "Rasio Kehadiran Hari Raya",
        "group": "Kehadiran Ibadah Umum",
        "dtype": "float",
        "min_val": 0.0,
        "max_val": 1.0,
        "valid_range": "0.00 – 1.00 (proporsi 9 Hari Raya)",
        "source": "Presensi 9 Hari Raya Gerejawi",
        "description": "Proporsi kehadiran pada 9 momen Hari Raya gerejawi (Rabu Abu s.d. Malam Tahun Baru).",
        "example": 0.44,
        "aliases": ["rasio_hari_raya_base", "holiday_ratio"],
    },
    {
        "key": "Total_Hadir_Komisi_2025",
        "label_id": "Kehadiran Komisi (PW / Usindah)",
        "group": "Keterlibatan Komisi & Keluarga",
        "dtype": "integer",
        "min_val": 0,
        "max_val": 100,
        "valid_range": "≥ 0 kehadiran",
        "source": "Presensi Komisi PW & Usindah",
        "description": "Total frekuensi kehadiran pada kegiatan Komisi Persekutuan Wanita (PW) dan Usia Indah (Usindah) pada periode dasar.",
        "example": 3,
        "aliases": ["total_hadir_komisi", "hadir_komisi", "aktif_komisi_2025"],
    },
    {
        "key": "Jumlah_Anak_Aktif_2025",
        "label_id": "Jumlah Anak/Remaja Aktif",
        "group": "Keterlibatan Komisi & Keluarga",
        "dtype": "integer",
        "min_val": 0,
        "max_val": 20,
        "valid_range": "≥ 0 anak",
        "source": "Sekolah Minggu (Fuzzy Matching Alamat >90%)",
        "description": "Jumlah anak/remaja serumah yang tercatat aktif di Sekolah Minggu/Remaja melalui tautan alamat tingkat rumah tangga.",
        "example": 1,
        "aliases": ["jumlah_anak_aktif", "anak_aktif", "jumlah_anak_aktif_base"],
    },
    {
        "key": "Anak_Berhenti",
        "label_id": "Indikator Anak Berhenti Hadir",
        "group": "Keterlibatan Komisi & Keluarga",
        "dtype": "binary",
        "min_val": 0,
        "max_val": 1,
        "allowed_values": [0, 1],
        "valid_range": "0 (Tidak) / 1 (Ya)",
        "source": "Perbandingan Sekolah Minggu Periode Awal vs Dasar",
        "description": "Indikator biner bernilai 1 jika rumah tangga memiliki anak aktif pada periode awal namun turun menjadi 0 pada periode dasar.",
        "example": 0,
        "aliases": ["anak_berhenti_hadir", "indikator_anak_berhenti"],
    },
]

NON_INPUT_SCHEMA: list[dict[str, Any]] = [
    {
        "key": "Nomor",
        "label_id": "ID Anonim Jemaat",
        "role": "Identifier / Primary Key",
        "model_input": False,
        "reason": "Identitas anonim unik jemaat, dikecualikan dari fitur model untuk mencegah identifier leakage.",
    },
    {
        "key": "Alamat",
        "label_id": "Alamat Rumah Tangga",
        "role": "Kunci Tautan Rumah Tangga & Info TPW",
        "model_input": False,
        "reason": "Hanya digunakan untuk fuzzy string matching (>90%) data anak dan informasi kunjungan TPW; tidak dimasukkan ke model.",
    },
    {
        "key": "Total_Hadir_2026",
        "label_id": "Total Hadir Periode Target (2026)",
        "role": "Outcome Masa Depan (Locked Out)",
        "model_input": False,
        "reason": "Periode observasi target; dilarang keras masuk ke matriks fitur (zero temporal data leakage).",
    },
    {
        "key": "Risiko_Turun",
        "label_id": "Label Target (Aman / Berisiko)",
        "role": "Target Klasifikasi Biner (Y)",
        "model_input": False,
        "reason": "Variabel target supervisi (0 = Aman, 1 = Berisiko) yang dipelajari dan diprediksi oleh model.",
    },
]

# Year-agnostic & lowercase alias lookup for rolling-window retraining
COLUMN_ALIASES: dict[str, str] = {
    "nomor": "Nomor",
    "id": "Nomor",
    "id_jemaat": "Nomor",
    "nomor_jemaat": "Nomor",
    "alamat": "Alamat",
    "risiko_turun": "Risiko_Turun",
    "target": "Risiko_Turun",
    "target_risiko": "Risiko_Turun",
    "label_risiko": "Risiko_Turun",
    "total_hadir_2026": "Total_Hadir_2026",
    "total_hadir_periode_target": "Total_Hadir_2026",
    "hadir_periode_target": "Total_Hadir_2026",
    "hadir_komisi_2026": "Hadir_Komisi_2026",
    "hadir_komisi_periode_target": "Hadir_Komisi_2026",
    "total_hadir_komisi_target": "Hadir_Komisi_2026",
    "detail_hari_raya": "Detail_Hari_Raya",
}
for _spec in FEATURE_SCHEMA:
    COLUMN_ALIASES[_spec["key"].lower()] = _spec["key"]
    for _alias in _spec.get("aliases", []):
        COLUMN_ALIASES[_alias.lower()] = _spec["key"]


def normalize_wilayah_value(val: Any, keep_na: bool = False) -> Any:
    """Normalize single Wilayah value to canonical code ('1'..'12', 'LK', 'Unknown')."""
    if pd.isna(val):
        return np.nan if keep_na else "Unknown"
    if isinstance(val, (int, np.integer)):
        return str(int(val))
    if isinstance(val, (float, np.floating)):
        if np.isnan(val):
            return np.nan if keep_na else "Unknown"
        return str(int(val)) if float(val).is_integer() else str(val).strip()
    text = str(val).strip()
    if not text or text.lower() in ("nan", "none", "null"):
        return np.nan if keep_na else "Unknown"
    if text in ("Luar Kota (Jakarta)", "Luar Kota", "luar kota", "LUAR KOTA"):
        return "LK"
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text


def normalize_gender_value(val: Any, keep_na: bool = False) -> Any:
    """Normalize single Gender value ('Pria', 'Wanita', 'Unknown')."""
    if pd.isna(val):
        return np.nan if keep_na else "Unknown"
    text = str(val).strip()
    if not text or text.lower() in ("nan", "none", "null"):
        return np.nan if keep_na else "Unknown"
    lower = text.lower()
    if lower in ("pria", "laki-laki", "laki", "l", "m", "male"):
        return "Pria"
    if lower in ("wanita", "perempuan", "p", "f", "female"):
        return "Wanita"
    return text


def normalize_categorical_columns(
    df: pd.DataFrame,
    keep_na_for_imputer: bool = False,
) -> pd.DataFrame:
    """
    Standardize categorical model columns ('Gender' and 'Wilayah') consistently
    across training, evaluation, SHAP, and inference pipelines (DRY).
    """
    out = df.copy()
    if "Wilayah" in out.columns:
        out["Wilayah"] = out["Wilayah"].apply(
            lambda x: normalize_wilayah_value(x, keep_na=keep_na_for_imputer)
        )
        out["Wilayah"] = out["Wilayah"].astype(object)
    if "Gender" in out.columns:
        out["Gender"] = out["Gender"].apply(
            lambda x: normalize_gender_value(x, keep_na=keep_na_for_imputer)
        )
        out["Gender"] = out["Gender"].astype(object)
    return out


def clean_feature_label_id(raw_feature_name: str) -> str:
    """Convert ColumnTransformer encoded feature name into consistent Indonesian label."""
    clean = str(raw_feature_name)
    if clean.startswith("numerical__"):
        clean = clean[len("numerical__") :]
    elif clean.startswith("categorical__"):
        clean = clean[len("categorical__") :]

    mapping = {
        "Total_Hadir_2024": "Total Hadir Periode Awal (2024)",
        "Total_Hadir_2025": "Total Hadir Periode Dasar (2025)",
        "Active_Months_2025": "Jumlah Bulan Aktif",
        "Variability_2025": "Variabilitas Kehadiran Bulanan",
        "Trend_H2_H1_2025": "Tren Hadir Semester 2 vs 1",
        "Rasio_Hari_Raya": "Rasio Hadir Hari Raya",
        "Total_Hadir_Komisi_2025": "Kehadiran Komisi (PW/Usindah)",
        "Jumlah_Anak_Aktif_2025": "Jumlah Anak Aktif (Sekolah Minggu)",
        "Anak_Berhenti": "Indikator Anak Berhenti Hadir",
    }
    if clean in mapping:
        return mapping[clean]
    if clean.startswith("Gender_"):
        return f"Jenis Kelamin: {clean.split('Gender_', 1)[1]}"
    if clean.startswith("Wilayah_"):
        w = clean.split("Wilayah_", 1)[1]
        if w == "LK":
            w_label = "Luar Kota"
        elif w == "Unknown":
            w_label = "Tidak Diketahui"
        else:
            w_label = f"Wilayah {w}"
        return f"Domisili: {w_label}"
    return clean.replace("_", " ")


def parse_date(c: Any) -> date | None:
    """Parse date column header from Gerejasoft Excel exports."""
    date_str = str(c).split(".")[0].strip()
    if isinstance(c, datetime):
        try:
            return date(c.year, c.day, c.month)
        except ValueError:
            return c.date()
    try:
        if len(date_str) == 8:
            return datetime.strptime(date_str, "%d-%m-%y").date()
        return datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S").date()
    except Exception:
        return None


def get_sunday_columns(
    df: pd.DataFrame,
    year: int | None = None,
    start_date: date | None = None,
    cutoff_date: date | None = None,
) -> tuple[list[Any], list[date]]:
    """Return list of Sunday attendance columns and sorted unique Sunday dates."""
    skip_cols = {"No.", "Gender", "Alamat", "Wilayah", "Nomor", "Hadir/Total", "Persentase(%)"}
    sundays = []
    unique_dates: set[date] = set()
    for c in df.columns:
        if c in skip_cols:
            continue
        dt = parse_date(c)
        if not dt or dt.weekday() != 6:
            continue
        if year is not None and dt.year != year:
            continue
        if start_date and dt < start_date:
            continue
        if cutoff_date and dt > cutoff_date:
            continue
        sundays.append(c)
        unique_dates.add(dt)
    return sundays, sorted(unique_dates)


def get_holiday_columns(df: pd.DataFrame, year: int) -> tuple[list[Any], list[date]]:
    """Return church holiday columns and unique holiday dates for a given year."""
    holiday_dates = {
        2024: [
            date(2024, 2, 14),
            date(2024, 3, 24),
            date(2024, 3, 28),
            date(2024, 3, 29),
            date(2024, 3, 31),
            date(2024, 5, 9),
            date(2024, 5, 19),
            date(2024, 12, 25),
            date(2024, 12, 31),
        ],
        2025: [
            date(2025, 3, 5),
            date(2025, 4, 13),
            date(2025, 4, 17),
            date(2025, 4, 18),
            date(2025, 4, 20),
            date(2025, 5, 29),
            date(2025, 6, 8),
            date(2025, 12, 25),
            date(2025, 12, 31),
        ],
        2026: [
            date(2026, 2, 18),
            date(2026, 3, 29),
            date(2026, 4, 2),
            date(2026, 4, 3),
            date(2026, 4, 5),
            date(2026, 5, 14),
            date(2026, 5, 24),
            date(2026, 12, 25),
            date(2026, 12, 31),
        ],
    }
    skip_cols = {"No.", "Gender", "Alamat", "Wilayah", "Nomor", "Hadir/Total", "Persentase(%)"}
    holidays = []
    unique_dates: set[date] = set()
    for c in df.columns:
        if c in skip_cols:
            continue
        dt = parse_date(c)
        if dt and dt.year == year and dt in holiday_dates.get(year, []):
            holidays.append(c)
            unique_dates.add(dt)
    return holidays, sorted(unique_dates)


def filter_valid_member_rows(df: pd.DataFrame) -> pd.DataFrame:
    """
    Remove Gerejasoft summary footer rows (e.g. No. == 'Total') and rows without
    a valid numeric Nomor, returning a clean DataFrame with integer Nomor.
    """
    out = df.copy()
    if "No." in out.columns:
        no_str = out["No."].astype(str).str.strip().str.lower()
        out = out[no_str != "total"]
    if "Nomor" not in out.columns:
        return out.iloc[0:0].copy()
    num_nomor = pd.to_numeric(out["Nomor"], errors="coerce")
    out = out[num_nomor.notna()].copy()
    out["Nomor"] = pd.to_numeric(out["Nomor"]).astype(int)
    return out


def calc_sunday_attendance(df: pd.DataFrame, sun_cols: list[Any]) -> pd.Series:
    """
    Calculate unique Sunday attendance count per Nomor (collapsing multiple
    sessions on the same Sunday so session count / check-in time is never used).
    """
    clean_df = filter_valid_member_rows(df)
    if clean_df.empty or not sun_cols:
        return pd.Series(dtype=float)

    df_temp = pd.DataFrame({"Nomor": clean_df["Nomor"]})
    date_to_cols: dict[date, list[Any]] = {}
    for c in sun_cols:
        dt = parse_date(c)
        if dt is not None:
            date_to_cols.setdefault(dt, []).append(c)

    for dt, cols in date_to_cols.items():
        df_temp[str(dt)] = (clean_df[cols].notna().sum(axis=1) > 0).astype(int)

    date_cols = [c for c in df_temp.columns if c != "Nomor"]
    if not date_cols:
        return pd.Series(dtype=float)
    grouped = df_temp.groupby("Nomor")[date_cols].max()
    return grouped.sum(axis=1)


def get_komisi_attendance(
    df: pd.DataFrame,
    year: int | None = None,
    cutoff_date: date | None = None,
) -> pd.Series:
    """Calculate Komisi (PW / Usindah) attendance counts per Nomor."""
    if df is None or df.empty or "Nomor" not in df.columns:
        return pd.Series(dtype=float)
    clean_df = filter_valid_member_rows(df)
    if clean_df.empty:
        return pd.Series(dtype=float)

    cols = []
    for c in clean_df.columns:
        dt = parse_date(c)
        if dt is None:
            continue
        if year is not None and dt.year != year:
            continue
        if cutoff_date and dt > cutoff_date:
            continue
        cols.append(c)
    if not cols:
        return pd.Series(dtype=float)
    return clean_df.groupby("Nomor")[cols].apply(lambda x: (x.notna().sum(axis=1) > 0).sum())


def build_attendance_matrix(
    df_raw: pd.DataFrame,
    sun_cols: list[Any],
    nomor_list: list[Any],
) -> pd.DataFrame:
    """Build member-by-Sunday binary attendance matrix indexed by Nomor."""
    clean_df = filter_valid_member_rows(df_raw)
    df_temp = pd.DataFrame({"Nomor": clean_df["Nomor"]})
    date_to_cols: dict[date, list[Any]] = {}
    for c in sun_cols:
        dt = parse_date(c)
        if dt is not None:
            date_to_cols.setdefault(dt, []).append(c)
    for dt, c_list in date_to_cols.items():
        attended = clean_df[c_list].notna().sum(axis=1) > 0
        df_temp[str(dt)] = attended.astype(int)

    target_set = set(int(n) for n in nomor_list)
    filtered = df_temp[df_temp["Nomor"].isin(target_set)]
    if filtered.empty:
        return pd.DataFrame(index=nomor_list)
    date_cols = [c for c in filtered.columns if c != "Nomor"]
    return filtered.groupby("Nomor")[date_cols].max()


def clean_address(text: Any) -> str:
    """Normalize Indonesian residential addresses for household fuzzy matching."""
    if pd.isna(text):
        return ""
    text = str(text).lower()
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\b(jl|jln|jalan)\b", "jalan", text)
    text = re.sub(r"\b(gg|gang)\b", "gang", text)
    text = re.sub(r"\b(blk|blok)\b", "blok", text)
    text = re.sub(r"\b(no|nomor)\b", "no", text)
    text = re.sub(r"\bbnr\b", "bogor nirwana residence", text)
    text = re.sub(r"\bbsi\b", "baranangsiang indah", text)
    text = re.sub(r"\bbtn\b", "perumahan btn", text)
    text = re.sub(r"\bkp\b", "kampung", text)
    text = re.sub(r"\bperum\b", "perumahan", text)
    text = re.sub(r"\bkomp\b", "komplek", text)
    return text


def load_anak(
    year: int | None = None,
    base_path: str = "dataset/standardized/",
    file_paths: list[str] | None = None,
) -> pd.DataFrame:
    """Load Sekolah Minggu / Remaja address lists (filtering short addresses <= 10 chars)."""
    if file_paths is not None:
        files = [f for f in file_paths if f and os.path.exists(f)]
    else:
        files = glob.glob(os.path.join(base_path, f"anak_*{year}.xlsx")) + glob.glob(
            os.path.join(base_path, f"remaja_*{year}.xlsx")
        )

    dfs = []
    for f in files:
        df = pd.read_excel(f)
        if "Alamat" not in df.columns:
            df = pd.read_excel(f, skiprows=1)
        if "Alamat" not in df.columns:
            df = pd.read_excel(f, skiprows=2)
        if "Alamat" in df.columns:
            if "Nomor" in df.columns:
                df = df[
                    df["Nomor"].isna()
                    | (df["Nomor"].astype(str).str.strip() == "")
                    | (df["Nomor"].astype(str).str.lower() == "nan")
                ]
            dfs.append(df[["Alamat"]].dropna())
    if not dfs:
        return pd.DataFrame(columns=["Alamat", "Alamat_Clean"])
    df_all = pd.concat(dfs, ignore_index=True)
    df_all["Alamat_Clean"] = df_all["Alamat"].apply(clean_address)
    df_all = df_all[df_all["Alamat_Clean"].str.len() > 10]
    return df_all


def _read_excel_with_nomor(path: str) -> pd.DataFrame:
    """Read a Gerejasoft Excel file auto-detecting header row containing 'Nomor'."""
    for skip in (0, 1, 2):
        df = pd.read_excel(path, skiprows=skip)
        if "Nomor" in df.columns:
            return df
    return pd.read_excel(path)


def _infer_primary_year(df: pd.DataFrame) -> int | None:
    """Infer the dominant calendar year from date columns in a Gerejasoft Excel export."""
    years: dict[int, int] = {}
    for c in df.columns:
        dt = parse_date(c)
        if dt is not None:
            years[dt.year] = years.get(dt.year, 0) + 1
    if not years:
        return None
    return max(years, key=years.get)


def build_base_dataset_from_raw_files(
    file_prev: str = "dataset/standardized/umum_2024.xlsx",
    file_base: str = "dataset/standardized/umum_2025.xlsx",
    file_target: str = "dataset/standardized/umum_2026.xlsx",
    file_pw: str | None = "dataset/standardized/pw_2025_2026.xlsx",
    file_usindah: str | None = "dataset/standardized/usindah_2024_2026.xlsx",
    year_prev: int | None = 2024,
    year_base: int | None = 2025,
    year_target: int | None = 2026,
    start_prev: date | None = date(2024, 11, 10),
    cutoff_target: date | None = date(2026, 7, 19),
    weeks_base: int | None = 52,
    weeks_target: int | None = 29,
    drop_ratio: float = 0.5,
) -> pd.DataFrame:
    """
    Deterministically reconstruct the unique adult member base dataset purely from
    raw Gerejasoft Excel exports (no dependency on old_csv).
    """
    df_prev = _read_excel_with_nomor(file_prev)
    df_base = _read_excel_with_nomor(file_base)
    df_target = _read_excel_with_nomor(file_target)

    if year_prev is None:
        year_prev = _infer_primary_year(df_prev)
    if year_base is None:
        year_base = _infer_primary_year(df_base)
    if year_target is None:
        year_target = _infer_primary_year(df_target)

    c_prev = filter_valid_member_rows(df_prev)
    c_base = filter_valid_member_rows(df_base)
    c_target = filter_valid_member_rows(df_target)

    # Coalesce metadata prioritizing most recent file (target -> base -> prev)
    meta_frames = []
    for frame in (c_target, c_base, c_prev):
        cols = [c for c in ("Nomor", "Gender", "Alamat", "Wilayah") if c in frame.columns]
        meta_frames.append(frame[cols])
    meta_all = pd.concat(meta_frames, ignore_index=True)

    def _first_valid(series: pd.Series) -> Any:
        for val in series.dropna():
            if str(val).strip() and str(val).strip().lower() != "nan":
                return val
        return np.nan

    df_members = (
        meta_all.groupby("Nomor", as_index=False)
        .agg({"Gender": _first_valid, "Alamat": _first_valid, "Wilayah": _first_valid})
        .sort_values("Nomor")
        .reset_index(drop=True)
    )
    df_members["Wilayah"] = df_members["Wilayah"].apply(
        lambda x: normalize_wilayah_value(x, keep_na=True)
    )
    df_members["Gender"] = df_members["Gender"].apply(
        lambda x: normalize_gender_value(x, keep_na=True)
    )

    sun_cols_prev, _ = get_sunday_columns(df_prev, year=year_prev, start_date=start_prev)
    sun_cols_base, dates_base = get_sunday_columns(df_base, year=year_base)
    sun_cols_target, dates_target = get_sunday_columns(
        df_target, year=year_target, cutoff_date=cutoff_target
    )

    eff_weeks_base = weeks_base if weeks_base is not None else max(len(dates_base), 1)
    eff_weeks_target = weeks_target if weeks_target is not None else max(len(dates_target), 1)

    att_prev = calc_sunday_attendance(df_prev, sun_cols_prev)
    att_base = calc_sunday_attendance(df_base, sun_cols_base)
    att_target = calc_sunday_attendance(df_target, sun_cols_target)

    komisi_target = pd.Series(dtype=float)
    if file_pw and os.path.exists(file_pw):
        df_pw = _read_excel_with_nomor(file_pw)
        komisi_target = komisi_target.add(
            get_komisi_attendance(df_pw, year=year_target, cutoff_date=cutoff_target),
            fill_value=0,
        )
    if file_usindah and os.path.exists(file_usindah):
        df_usindah = _read_excel_with_nomor(file_usindah)
        komisi_target = komisi_target.add(
            get_komisi_attendance(df_usindah, year=year_target, cutoff_date=cutoff_target),
            fill_value=0,
        )

    df_recon = pd.DataFrame({"Nomor": df_members["Nomor"]})
    df_recon = df_recon.merge(att_prev.rename("Total_Hadir_2024"), on="Nomor", how="left")
    df_recon = df_recon.merge(att_base.rename("Total_Hadir_2025"), on="Nomor", how="left")
    df_recon = df_recon.merge(att_target.rename("Total_Hadir_2026"), on="Nomor", how="left")
    df_recon = df_recon.merge(komisi_target.rename("Hadir_Komisi_2026"), on="Nomor", how="left")
    df_recon.fillna(0, inplace=True)

    rate_base = df_recon["Total_Hadir_2025"] / float(eff_weeks_base)
    rate_target = df_recon["Total_Hadir_2026"] / float(eff_weeks_target)
    df_recon[TARGET] = (
        (rate_base > 0)
        & (rate_target < (1.0 - drop_ratio) * rate_base)
        & (df_recon["Hadir_Komisi_2026"] == 0)
    ).astype(int)

    df_recon["Total_Hadir_2026"] = df_recon["Total_Hadir_2026"].astype(int)

    return df_members.merge(
        df_recon[["Nomor", "Total_Hadir_2024", "Total_Hadir_2025", "Total_Hadir_2026", TARGET]],
        on="Nomor",
        how="left",
    )


def generate_enhanced_features(
    df_jemaat: pd.DataFrame,
    file_2025: str = "dataset/standardized/umum_2025.xlsx",
    base_year: int | None = 2025,
    file_pw: str | None = "dataset/standardized/pw_2025_2026.xlsx",
    file_usindah: str | None = "dataset/standardized/usindah_2024_2026.xlsx",
    anak_prev_files: list[str] | None = None,
    anak_base_files: list[str] | None = None,
    anak_base_path: str = "dataset/standardized/",
) -> pd.DataFrame:
    """
    Generate the longitudinal, holiday, Komisi, and household-level Anak features
    strictly from historical data (<= base_year).
    """
    print("Generating enhanced features (Active_Months, Variability, Trend, Hari Raya)...")
    df_2025 = _read_excel_with_nomor(file_2025)
    eff_year = base_year if base_year is not None else (_infer_primary_year(df_2025) or 2025)
    sun_cols_25, _ = get_sunday_columns(df_2025, eff_year)
    hol_cols_25, unique_holidays = get_holiday_columns(df_2025, eff_year)

    nomor_list = [int(n) for n in df_jemaat["Nomor"].tolist()]
    att_25 = build_attendance_matrix(df_2025, sun_cols_25, nomor_list)
    hol_25 = build_attendance_matrix(df_2025, hol_cols_25, nomor_list)

    month_cols: dict[int, list[str]] = {m: [] for m in range(1, 13)}
    for dt_str in att_25.columns:
        dt = datetime.strptime(dt_str, "%Y-%m-%d").date()
        month_cols[dt.month].append(dt_str)

    df_enh = df_jemaat.copy()
    att_25 = att_25.reindex(nomor_list).fillna(0)
    hol_25 = hol_25.reindex(nomor_list).fillna(0)

    holiday_names = {
        date(2025, 3, 5): "Rabu Abu",
        date(2025, 4, 13): "Minggu Palma",
        date(2025, 4, 17): "Kamis Putih",
        date(2025, 4, 18): "Jumat Agung",
        date(2025, 4, 20): "Paskah",
        date(2025, 5, 29): "Kenaikan Yesus Kristus",
        date(2025, 6, 8): "Pentakosta",
        date(2025, 12, 25): "Natal",
        date(2025, 12, 31): "Malam Tahun Baru",
    }

    active_months = []
    var_attendance = []
    trend_h2_h1 = []
    rasio_hari_raya = []
    detail_hari_raya = []
    total_holidays = len(unique_holidays) if len(unique_holidays) > 0 else 9

    for idx, row in att_25.iterrows():
        monthly_att = []
        for m in range(1, 13):
            cols = month_cols[m]
            monthly_att.append(row[cols].sum() if cols else 0)

        active_months.append(sum(1 for x in monthly_att if x > 0))
        var_attendance.append(float(np.std(monthly_att, ddof=0)))
        trend_h2_h1.append(int(sum(monthly_att[6:]) - sum(monthly_att[:6])))

        if idx in hol_25.index and len(hol_25.columns) > 0:
            hol_row = hol_25.loc[idx]
            hol_att = float(hol_row.sum())
            attended_hols = [
                holiday_names.get(datetime.strptime(dt_str, "%Y-%m-%d").date(), dt_str)
                for dt_str, val in hol_row.items()
                if val > 0
            ]
            detail_hari_raya.append(", ".join(attended_hols))
        else:
            hol_att = 0.0
            detail_hari_raya.append("")
        rasio_hari_raya.append(hol_att / total_holidays)

    df_enh["Active_Months_2025"] = active_months
    df_enh["Variability_2025"] = var_attendance
    df_enh["Trend_H2_H1_2025"] = trend_h2_h1
    df_enh["Rasio_Hari_Raya"] = rasio_hari_raya
    df_enh["Detail_Hari_Raya"] = detail_hari_raya

    # KOMISI DATA INTEGRATION
    print("Integrating Komisi features (PW & Usindah)...")
    komisi_base = pd.Series(dtype=float)
    if file_pw and os.path.exists(file_pw):
        df_pw = _read_excel_with_nomor(file_pw)
        komisi_base = komisi_base.add(get_komisi_attendance(df_pw, eff_year), fill_value=0)
    if file_usindah and os.path.exists(file_usindah):
        df_usindah = _read_excel_with_nomor(file_usindah)
        komisi_base = komisi_base.add(get_komisi_attendance(df_usindah, eff_year), fill_value=0)

    df_enh = df_enh.merge(
        komisi_base.rename("Total_Hadir_Komisi_2025"), on="Nomor", how="left"
    ).fillna({"Total_Hadir_Komisi_2025": 0})

    # ANAK DATA INTEGRATION (Household-Level Fuzzy Matching > 90%)
    print("Integrating Anak features via Fuzzy Matching...")
    if anak_prev_files is not None or anak_base_files is not None:
        anak_prev = load_anak(file_paths=anak_prev_files or [])
        anak_base = load_anak(file_paths=anak_base_files or [])
    else:
        anak_prev = load_anak(eff_year - 1, base_path=anak_base_path)
        anak_base = load_anak(eff_year, base_path=anak_base_path)

    df_enh["Alamat_Clean"] = df_enh["Alamat"].apply(clean_address)

    def count_matched_anak(df_adult: pd.DataFrame, df_child: pd.DataFrame) -> list[int]:
        if df_child.empty:
            return [0] * len(df_adult)
        child_addrs = df_child["Alamat_Clean"].tolist()
        counts = []
        for addr in df_adult["Alamat_Clean"]:
            if len(addr) <= 10:
                counts.append(0)
            else:
                counts.append(sum(1 for ca in child_addrs if fuzz.ratio(addr, ca) > 90))
        return counts

    df_enh["Jumlah_Anak_Aktif_2024"] = count_matched_anak(df_enh, anak_prev)
    df_enh["Jumlah_Anak_Aktif_2025"] = count_matched_anak(df_enh, anak_base)
    df_enh["Anak_Berhenti"] = (
        (df_enh["Jumlah_Anak_Aktif_2024"] > 0) & (df_enh["Jumlah_Anak_Aktif_2025"] == 0)
    ).astype(int)

    df_enh.drop(columns=["Alamat_Clean", "Jumlah_Anak_Aktif_2024"], inplace=True)
    return df_enh


def generate_monthly_attendance_matrix(
    nomor_list: list[Any],
    file_2024: str = "dataset/standardized/umum_2024.xlsx",
    file_2025: str = "dataset/standardized/umum_2025.xlsx",
    file_2026: str = "dataset/standardized/umum_2026.xlsx",
    year_prev: int | None = 2024,
    year_base: int | None = 2025,
    year_target: int | None = 2026,
    start_prev: date | None = date(2024, 11, 10),
    cutoff_target: date | None = date(2026, 7, 19),
) -> pd.DataFrame:
    """
    Computes monthly Sunday attendance for each member across the three raw periods
    (default: Nov-Dec 2024, Jan-Dec 2025, Jan-Jul 2026 = 21 monthly columns).
    Supports auto-inferred years and open date boundaries for future rolling-window uploads.
    """
    clean_nomors = [int(n) for n in nomor_list]

    df_prev = _read_excel_with_nomor(file_2024)
    df_base = _read_excel_with_nomor(file_2025)
    df_target = _read_excel_with_nomor(file_2026)

    eff_y_prev = year_prev if year_prev is not None else _infer_primary_year(df_prev)
    eff_y_base = year_base if year_base is not None else _infer_primary_year(df_base)
    eff_y_target = year_target if year_target is not None else _infer_primary_year(df_target)

    cols_prev, _ = get_sunday_columns(df_prev, eff_y_prev, start_date=start_prev)
    att_prev = build_attendance_matrix(df_prev, cols_prev, clean_nomors).reindex(clean_nomors).fillna(0)

    cols_base, _ = get_sunday_columns(df_base, eff_y_base)
    att_base = build_attendance_matrix(df_base, cols_base, clean_nomors).reindex(clean_nomors).fillna(0)

    cols_target, _ = get_sunday_columns(df_target, eff_y_target, cutoff_date=cutoff_target)
    att_target = build_attendance_matrix(df_target, cols_target, clean_nomors).reindex(clean_nomors).fillna(0)

    monthly_data: dict[str, pd.Series] = {}
    for att_df in (att_prev, att_base, att_target):
        for c in att_df.columns:
            dt = datetime.strptime(c, "%Y-%m-%d").date()
            key = f"M_{dt.year}_{dt.month:02d}"
            monthly_data[key] = monthly_data.get(key, pd.Series(0, index=clean_nomors)) + att_df[c]

    if (
        eff_y_prev == 2024
        and eff_y_base == 2025
        and eff_y_target == 2026
        and start_prev == date(2024, 11, 10)
        and cutoff_target == date(2026, 7, 19)
    ):
        ordered_keys = (
            ["M_2024_11", "M_2024_12"]
            + [f"M_2025_{m:02d}" for m in range(1, 13)]
            + [f"M_2026_{m:02d}" for m in range(1, 8)]
        )
    else:
        ordered_keys = sorted(monthly_data.keys())

    return pd.DataFrame(
        {k: monthly_data.get(k, pd.Series(0, index=clean_nomors)) for k in ordered_keys},
        index=clean_nomors,
    )


def canonicalize_uploaded_columns(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """
    Map standard and year-agnostic rolling-window column aliases to canonical names.
    Returns (renamed_df, mapped_aliases_dict).
    """
    rename_map: dict[str, str] = {}
    mapped_aliases: dict[str, str] = {}
    existing_targets: set[str] = set()

    for col in df.columns:
        cleaned = str(col).strip()
        key = re.sub(r"[\s\-]+", "_", cleaned.lower())
        canonical = COLUMN_ALIASES.get(key)
        if canonical and canonical not in existing_targets:
            rename_map[col] = canonical
            existing_targets.add(canonical)
            if cleaned != canonical:
                mapped_aliases[cleaned] = canonical

    return df.rename(columns=rename_map), mapped_aliases


def validate_uploaded_dataframe(
    df_raw: pd.DataFrame,
    label_mode: str = "auto",
    weeks_base: int = 52,
    weeks_target: int = 29,
    drop_ratio: float = 0.5,
) -> dict[str, Any]:
    """
    Validate a structured dataset uploaded via the Admin Data Management page.
    Enforces the 11 locked features, zero temporal/identifier leakage, class balance
    minimums for 5-Fold Stratified CV, and supports verified or GKB rule-based labels.
    """
    errors: list[str] = []
    warnings: list[str] = []

    if df_raw is None or df_raw.empty:
        return {
            "valid": False,
            "errors": ["Dataset kosong atau tidak memiliki baris data."],
            "warnings": [],
            "summary": {},
            "preview": [],
            "cleaned_df": None,
        }

    df, mapped_aliases = canonicalize_uploaded_columns(df_raw.copy())

    # Detect forbidden columns (e.g., Sesi Ibadah / Jam Check-in)
    forbidden_found = [
        str(c)
        for c in df.columns
        if any(kw in str(c).lower() for kw in FORBIDDEN_FEATURE_KEYWORDS)
    ]
    if forbidden_found:
        warnings.append(
            f"Kolom terlarang terdeteksi ({', '.join(forbidden_found)}) dan akan diabaikan sepenuhnya sesuai aturan anti-bias perancangan."
        )

    # Check primary key Nomor
    if ID_COL not in df.columns:
        errors.append("Kolom wajib 'Nomor' (ID anonim jemaat) tidak ditemukan.")
    else:
        missing_id = int(df[ID_COL].isna().sum())
        if missing_id > 0:
            errors.append(f"Terdapat {missing_id} baris dengan nilai 'Nomor' kosong.")
        dup_id = int(df[ID_COL].astype(str).str.strip().duplicated().sum())
        if dup_id > 0:
            errors.append(f"Terdapat {dup_id} duplikasi 'Nomor' jemaat. Setiap baris harus merepresentasikan 1 jemaat unik.")

    # Check 11 required features
    missing_features = [f for f in FEATURES if f not in df.columns]
    if missing_features:
        errors.append(
            f"Atribut input model tidak lengkap ({len(FEATURES) - len(missing_features)}/11). Kolom hilang: {', '.join(missing_features)}."
        )

    # Check label source (verified Risiko_Turun vs rule-based from Total_Hadir_2026)
    has_label_col = TARGET in df.columns and df[TARGET].notna().any()
    has_target_att = "Total_Hadir_2026" in df.columns and df["Total_Hadir_2026"].notna().any()
    label_source = "none"

    if label_mode == "verified":
        if not has_label_col:
            errors.append(
                "Mode label terverifikasi dipilih, tetapi kolom 'Risiko_Turun' tidak ditemukan atau kosong."
            )
        else:
            label_source = "verified_column"
    elif label_mode == "rule_based":
        if not has_target_att:
            errors.append(
                "Mode konstruksi standar GKB dipilih, tetapi kolom 'Total_Hadir_2026' (atau 'Total_Hadir_Periode_Target') tidak ditemukan."
            )
        else:
            label_source = "rule_based_gkb"
    else:  # auto
        if has_label_col:
            label_source = "verified_column"
        elif has_target_att:
            label_source = "rule_based_gkb"
        else:
            errors.append(
                "Kolom target tidak ditemukan. Sertakan kolom 'Risiko_Turun' (0/1) hasil verifikasi ATAU kolom 'Total_Hadir_2026' (periode target) untuk konstruksi label standar GKB."
            )

    if errors:
        return {
            "valid": False,
            "errors": errors,
            "warnings": warnings,
            "summary": {
                "total_rows": int(len(df)),
                "valid_rows": 0,
                "mapped_aliases": mapped_aliases,
                "label_source": label_source,
            },
            "preview": [],
            "cleaned_df": None,
        }

    # Normalize categorical columns
    df = normalize_categorical_columns(df, keep_na_for_imputer=False)
    if "Alamat" not in df.columns:
        df["Alamat"] = "Tidak Diketahui"
        warnings.append("Kolom opsional 'Alamat' tidak ditemukan; diisi otomatis sebagai 'Tidak Diketahui'.")
    else:
        df["Alamat"] = df["Alamat"].fillna("Tidak Diketahui").astype(str)

    if "Detail_Hari_Raya" not in df.columns:
        df["Detail_Hari_Raya"] = ""

    # Validate numerical features
    schema_by_key = {s["key"]: s for s in FEATURE_SCHEMA}
    invalid_row_mask = pd.Series(False, index=df.index)

    for col in NUMERICAL_FEATURES:
        spec = schema_by_key[col]
        coerced = pd.to_numeric(df[col], errors="coerce")
        na_count = int(coerced.isna().sum())
        if na_count > 0:
            errors.append(f"Kolom '{col}' memiliki {na_count} nilai kosong/non-numerik.")
            invalid_row_mask |= coerced.isna()
            continue

        min_v = spec.get("min_val")
        max_v = spec.get("max_val")
        if min_v is not None and (coerced < min_v).any():
            bad_cnt = int((coerced < min_v).sum())
            errors.append(f"Kolom '{col}' memiliki {bad_cnt} nilai di bawah batas minimum ({min_v}).")
            invalid_row_mask |= coerced < min_v
        if max_v is not None and (coerced > max_v).any():
            bad_cnt = int((coerced > max_v).sum())
            warnings.append(
                f"Kolom '{col}' memiliki {bad_cnt} nilai di atas rentang tipikal ({max_v}); pastikan data sudah benar."
            )
        if spec["dtype"] == "binary" and (~coerced.isin([0, 1])).any():
            bad_cnt = int((~coerced.isin([0, 1])).sum())
            errors.append(f"Kolom biner '{col}' hanya boleh bernilai 0 atau 1 ({bad_cnt} baris tidak valid).")
            invalid_row_mask |= ~coerced.isin([0, 1])

        df[col] = coerced

    # Resolve target label
    if label_source == "verified_column":
        y_num = pd.to_numeric(df[TARGET], errors="coerce")
        bad_y = y_num.isna() | (~y_num.isin([0, 1]))
        if bad_y.any():
            errors.append(
                f"Kolom target '{TARGET}' memiliki {int(bad_y.sum())} nilai tidak valid (wajib 0 atau 1)."
            )
            invalid_row_mask |= bad_y
        else:
            df[TARGET] = y_num.astype(int)
    elif label_source == "rule_based_gkb":
        t_att = pd.to_numeric(df["Total_Hadir_2026"], errors="coerce")
        if t_att.isna().any() or (t_att < 0).any():
            errors.append("Kolom 'Total_Hadir_2026' mengandung nilai kosong atau negatif.")
        else:
            df["Total_Hadir_2026"] = t_att
            kom_t = (
                pd.to_numeric(df["Hadir_Komisi_2026"], errors="coerce").fillna(0)
                if "Hadir_Komisi_2026" in df.columns
                else pd.Series(0, index=df.index)
            )
            rate_base = df["Total_Hadir_2025"] / max(float(weeks_base), 1.0)
            rate_target = df["Total_Hadir_2026"] / max(float(weeks_target), 1.0)
            df[TARGET] = (
                (rate_base > 0)
                & (rate_target < (1.0 - float(drop_ratio)) * rate_base)
                & (kom_t == 0)
            ).astype(int)
            warnings.append(
                f"Label 'Risiko_Turun' dikonstruksi menggunakan standar GKB (penurunan >{int(drop_ratio * 100)}% & tidak aktif komisi periode target). Kolom periode target dikunci keluar dari fitur model."
            )

    if "Total_Hadir_2026" in df.columns:
        warnings.append(
            "Pemeriksaan Anti-Leakage LOLOS: Kolom 'Total_Hadir_2026' terdeteksi sebagai data periode target dan dipastikan TIDAK masuk ke 11 fitur masukan model."
        )

    # Check sample count & class balance for 5-Fold Stratified CV
    class_counts = {"0": 0, "1": 0}
    imbalance_ratio = "N/A"
    if not errors and TARGET in df.columns:
        n_total = len(df)
        n_aman = int((df[TARGET] == 0).sum())
        n_risk = int((df[TARGET] == 1).sum())
        class_counts = {"0": n_aman, "1": n_risk}
        if n_total > 0:
            imbalance_ratio = f"{(n_aman / n_total) * 100:.1f}% : {(n_risk / n_total) * 100:.1f}%"
        if n_total < 30:
            errors.append(f"Jumlah baris terlalu sedikit ({n_total}); minimal 30 jemaat untuk split 80:20 & 5-Fold CV.")
        if n_aman < 10 or n_risk < 10:
            errors.append(
                f"Distribusi kelas tidak memadai untuk 5-Fold Stratified CV (Aman={n_aman}, Berisiko={n_risk}; minimal 10 sampel per kelas)."
            )

    if mapped_aliases:
        alias_text = ", ".join(f"{k} -> {v}" for k, v in mapped_aliases.items())
        warnings.append(f"Alias kolom agnostik-tahun dipetakan otomatis: {alias_text}.")

    inactive_count = int((df["Total_Hadir_2025"] == 0).sum()) if "Total_Hadir_2025" in df.columns else 0
    cold_start_count = 0
    if not errors and inactive_count > 0:
        if "Total_Hadir_2026" in df.columns:
            t_col = pd.to_numeric(df["Total_Hadir_2026"], errors="coerce").fillna(0)
            cold_start_count = int(((df["Total_Hadir_2025"] == 0) & (t_col > 0)).sum())
            archive_only = inactive_count - cold_start_count
            warnings.append(
                f"Terdeteksi {inactive_count} jemaat tanpa riwayat hadir pada periode dasar "
                f"({cold_start_count} jemaat baru / cold-start yang mulai hadir di periode target dan "
                f"{archive_only} arsip tidak aktif). Sistem otomatis menempatkannya di luar prioritas "
                f"penurunan risiko (>50%) hingga melewati minimal 1 periode dasar."
            )
        else:
            warnings.append(
                f"Terdeteksi {inactive_count} jemaat tanpa riwayat hadir pada periode dasar (arsip tidak aktif / jemaat baru cold-start). "
                "Sistem otomatis menempatkannya di luar prioritas penurunan risiko (>50%)."
            )

    # Build clean preview (first 10 rows)
    preview_cols = [ID_COL] + FEATURES + ([TARGET] if TARGET in df.columns else [])
    preview_df = df[[c for c in preview_cols if c in df.columns]].head(10).copy()
    preview_records = json.loads(preview_df.to_json(orient="records"))

    wilayah_cats = sorted(df["Wilayah"].astype(str).unique().tolist()) if "Wilayah" in df.columns else []
    valid_rows = int((~invalid_row_mask).sum()) if not errors else 0

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "summary": {
            "total_rows": int(len(df)),
            "valid_rows": valid_rows,
            "error_count": len(errors),
            "warning_count": len(warnings),
            "class_distribution": class_counts,
            "imbalance_ratio": imbalance_ratio,
            "inactive_count": inactive_count,
            "cold_start_count": cold_start_count,
            "label_source": label_source,
            "mapped_aliases": mapped_aliases,
            "wilayah_categories": wilayah_cats,
            "feature_count": len(FEATURES),
            "leakage_check_passed": True,
        },
        "preview": preview_records,
        "cleaned_df": df if len(errors) == 0 else None,
    }


def load_thresholds(threshold_path: str | None = None) -> dict[str, float]:
    """Load optimal decision thresholds from single source of truth."""
    if threshold_path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        threshold_path = os.path.join(base_dir, "outputs", "models", "final_thresholds.json")
    if not os.path.exists(threshold_path):
        threshold_path = os.path.join("outputs", "models", "final_thresholds.json")
    with open(threshold_path, "r", encoding="utf-8") as f:
        return json.load(f)


REDACTED_ADDRESS_TEXT = "Dirahasiakan (Privasi Jemaat)"


def write_sanitized_public_dashboard_csv(src_csv_path: str, dst_csv_path: str) -> None:
    """
    Sync dashboard_data.csv to the public/Vercel path while redacting residential
    street addresses (`Alamat`) so public deployments and repositories never leak PII.
    """
    df = pd.read_csv(src_csv_path)
    if "Alamat" in df.columns:
        df["Alamat"] = REDACTED_ADDRESS_TEXT
    os.makedirs(os.path.dirname(dst_csv_path), exist_ok=True)
    df.to_csv(dst_csv_path, index=False)
