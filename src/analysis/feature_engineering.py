"""
Feature Engineering Module for Jemaat Church Attendance
Provides enhanced predictors using 2025 Sunday-only attendance, Komisi, and Anak data.
"""

import pandas as pd
import numpy as np
import re
import os
import glob
from datetime import datetime, date
from thefuzz import fuzz

def parse_date(c):
    date_str = str(c).split('.')[0].strip()
    if isinstance(c, datetime):
        try: return date(c.year, c.day, c.month)
        except ValueError: return c.date()
    try:
        if len(date_str) == 8: return datetime.strptime(date_str, '%d-%m-%y').date()
        else: return datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S').date()
    except Exception: return None

def get_sunday_columns(df, year):
    sundays = []
    unique_dates = set()
    for c in df.columns:
        if c in ['No.', 'Gender', 'Alamat', 'Wilayah', 'Nomor', 'Hadir/Total', 'Persentase(%)']: continue
        dt = parse_date(c)
        if dt and dt.year == year and dt.weekday() == 6:
            sundays.append(c)
            unique_dates.add(dt)
    return sundays, sorted(list(unique_dates))

def get_holiday_columns(df, year):
    holiday_dates = {
        2024: [date(2024, 2, 14), date(2024, 3, 24), date(2024, 3, 28), date(2024, 3, 29), date(2024, 3, 31), date(2024, 5, 9), date(2024, 5, 19), date(2024, 12, 25), date(2024, 12, 31)],
        2025: [date(2025, 3, 5), date(2025, 4, 13), date(2025, 4, 17), date(2025, 4, 18), date(2025, 4, 20), date(2025, 5, 29), date(2025, 6, 8), date(2025, 12, 25), date(2025, 12, 31)]
    }
    holidays = []
    unique_dates = set()
    for c in df.columns:
        if c in ['No.', 'Gender', 'Alamat', 'Wilayah', 'Nomor', 'Hadir/Total', 'Persentase(%)']: continue
        dt = parse_date(c)
        if dt and dt.year == year and dt in holiday_dates.get(year, []):
            holidays.append(c)
            unique_dates.add(dt)
    return holidays, sorted(list(unique_dates))

def build_attendance_matrix(df_raw, sun_cols, nomor_list):
    df_temp = pd.DataFrame({'Nomor': df_raw['Nomor']})
    date_to_cols = {}
    for c in sun_cols:
        dt = parse_date(c)
        if dt not in date_to_cols: date_to_cols[dt] = []
        date_to_cols[dt].append(c)
    for dt, c_list in date_to_cols.items():
        attended = df_raw[c_list].notna().sum(axis=1) > 0
        df_temp[str(dt)] = attended.astype(int)
    return df_temp[df_temp['Nomor'].isin(nomor_list)].set_index('Nomor')

def clean_address(text):
    if pd.isna(text): return ""
    text = str(text).lower()
    text = re.sub(r'[^\w\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'\b(jl|jln|jalan)\b', 'jalan', text)
    text = re.sub(r'\b(gg|gang)\b', 'gang', text)
    text = re.sub(r'\b(blk|blok)\b', 'blok', text)
    text = re.sub(r'\b(no|nomor)\b', 'no', text)
    text = re.sub(r'\bbnr\b', 'bogor nirwana residence', text)
    text = re.sub(r'\bbsi\b', 'baranangsiang indah', text)
    text = re.sub(r'\bbtn\b', 'perumahan btn', text)
    text = re.sub(r'\bkp\b', 'kampung', text)
    text = re.sub(r'\bperum\b', 'perumahan', text)
    text = re.sub(r'\bkomp\b', 'komplek', text)
    return text

def load_anak(year, base_path='dataset/standardized/'):
    files = glob.glob(os.path.join(base_path, f'anak_*{year}.xlsx')) + glob.glob(os.path.join(base_path, f'remaja_*{year}.xlsx'))
    dfs = []
    for f in files:
        df = pd.read_excel(f)
        if 'Alamat' not in df.columns:
            df = pd.read_excel(f, skiprows=1)
        if 'Alamat' not in df.columns:
            df = pd.read_excel(f, skiprows=2)
        if 'Alamat' in df.columns:
            if 'Nomor' in df.columns:
                df = df[df['Nomor'].isna() | (df['Nomor'].astype(str).str.strip() == '') | (df['Nomor'].astype(str).str.lower() == 'nan')]
            dfs.append(df[['Alamat']].dropna())
    if not dfs: return pd.DataFrame(columns=['Alamat', 'Alamat_Clean'])
    df_all = pd.concat(dfs, ignore_index=True)
    df_all['Alamat_Clean'] = df_all['Alamat'].apply(clean_address)
    df_all = df_all[df_all['Alamat_Clean'].str.len() > 10]
    return df_all

def generate_enhanced_features(df_jemaat, file_2025='dataset/standardized/umum_2025.xlsx'):
    print("Generating enhanced features (Active_Months, Variability, Trend, Hari Raya)...")
    df_2025 = pd.read_excel(file_2025)
    sun_cols_25, _ = get_sunday_columns(df_2025, 2025)
    hol_cols_25, unique_holidays = get_holiday_columns(df_2025, 2025)
    
    nomor_list = df_jemaat['Nomor'].tolist()
    att_25 = build_attendance_matrix(df_2025, sun_cols_25, nomor_list)
    hol_25 = build_attendance_matrix(df_2025, hol_cols_25, nomor_list)
    
    month_cols = {m: [] for m in range(1, 13)}
    for dt_str in att_25.columns:
        dt = datetime.strptime(dt_str, '%Y-%m-%d').date()
        month_cols[dt.month].append(dt_str)
        
    df_enh = df_jemaat.copy()
    att_25 = att_25.reindex(nomor_list).fillna(0)
    hol_25 = hol_25.reindex(nomor_list).fillna(0)
    
    holiday_names = {
        date(2025, 3, 5): "Rabu Abu", date(2025, 4, 13): "Minggu Palma",
        date(2025, 4, 17): "Kamis Putih", date(2025, 4, 18): "Jumat Agung",
        date(2025, 4, 20): "Paskah", date(2025, 5, 29): "Kenaikan Yesus Kristus",
        date(2025, 6, 8): "Pentakosta", date(2025, 12, 25): "Natal",
        date(2025, 12, 31): "Malam Tahun Baru"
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
        
        active_months.append(sum([1 for x in monthly_att if x > 0]))
        var_attendance.append(np.std(monthly_att, ddof=0))
        trend_h2_h1.append(sum(monthly_att[6:]) - sum(monthly_att[:6]))
        
        if idx in hol_25.index:
            hol_row = hol_25.loc[idx]
            hol_att = hol_row.sum()
            attended_hols = [holiday_names.get(datetime.strptime(dt_str, '%Y-%m-%d').date(), dt_str)
                             for dt_str, val in hol_row.items() if val > 0]
            detail_hari_raya.append(", ".join(attended_hols))
        else:
            hol_att = 0
            detail_hari_raya.append("")
        rasio_hari_raya.append(hol_att / total_holidays)
        
    df_enh['Active_Months_2025'] = active_months
    df_enh['Variability_2025'] = var_attendance
    df_enh['Trend_H2_H1_2025'] = trend_h2_h1
    df_enh['Rasio_Hari_Raya'] = rasio_hari_raya
    df_enh['Detail_Hari_Raya'] = detail_hari_raya
    
    # ---------------------------
    # KOMISI DATA INTEGRATION
    # ---------------------------
    print("Integrating Komisi features (PW & Usindah)...")
    file_pw = 'dataset/standardized/pw_2025_2026.xlsx'
    file_usindah = 'dataset/standardized/usindah_2024_2026.xlsx'
    df_pw = pd.read_excel(file_pw)
    df_usindah = pd.read_excel(file_usindah, skiprows=1)
    
    def get_komisi_attendance(df, year):
        cols = []
        for c in df.columns:
            dt = parse_date(c)
            if dt and dt.year == year: cols.append(c)
        if 'Nomor' not in df.columns: return pd.Series(dtype=int)
        return df.groupby('Nomor')[cols].apply(lambda x: (x.notna().sum(axis=1) > 0).sum())
        
    pw_25 = get_komisi_attendance(df_pw, 2025)
    usindah_25 = get_komisi_attendance(df_usindah, 2025)
    komisi_25 = pw_25.add(usindah_25, fill_value=0)
    
    df_enh = df_enh.merge(komisi_25.rename('Total_Hadir_Komisi_2025'), on='Nomor', how='left').fillna({'Total_Hadir_Komisi_2025': 0})
    
    # ---------------------------
    # ANAK DATA INTEGRATION (Household-Level Fuzzy Matching)
    # ---------------------------
    print("Integrating Anak features via Fuzzy Matching...")
    anak_24 = load_anak(2024)
    anak_25 = load_anak(2025)
    
    df_enh['Alamat_Clean'] = df_enh['Alamat'].apply(clean_address)
    
    def count_matched_anak(df_adult, df_child):
        counts = []
        if df_child.empty: return [0]*len(df_adult)
        child_addrs = df_child['Alamat_Clean'].tolist()
        for addr in df_adult['Alamat_Clean']:
            if len(addr) <= 10:
                counts.append(0)
            else:
                counts.append(sum(1 for ca in child_addrs if fuzz.ratio(addr, ca) > 90))
        return counts
        
    df_enh['Jumlah_Anak_Aktif_2024'] = count_matched_anak(df_enh, anak_24)
    df_enh['Jumlah_Anak_Aktif_2025'] = count_matched_anak(df_enh, anak_25)
    df_enh['Anak_Berhenti'] = ((df_enh['Jumlah_Anak_Aktif_2024'] > 0) & (df_enh['Jumlah_Anak_Aktif_2025'] == 0)).astype(int)
    
    # Drop temp columns
    df_enh.drop(columns=['Alamat_Clean', 'Jumlah_Anak_Aktif_2024'], inplace=True)
    
    return df_enh

def generate_monthly_attendance_matrix(
    nomor_list,
    file_2024='dataset/standardized/umum_2024.xlsx',
    file_2025='dataset/standardized/umum_2025.xlsx',
    file_2026='dataset/standardized/umum_2026.xlsx'
):
    """
    Computes monthly Sunday attendance for each member across:
    - 2024: Nov - Dec (effective window 10 Nov - 31 Dec 2024, 8 Sundays)
    - 2025: Jan - Dec (full year 2025, 52 Sundays)
    - 2026: Jan - Jul (observation cutoff window 1 Jan - 19 Jul 2026, 29 Sundays)
    Returns a DataFrame indexed by Nomor with 21 monthly columns.
    """
    # 2024
    df_2024 = pd.read_excel(file_2024)
    cols_24, _ = get_sunday_columns(df_2024, 2024)
    att_24 = build_attendance_matrix(df_2024, cols_24, nomor_list).reindex(nomor_list).fillna(0)
    keep_24 = [c for c in att_24.columns if date(2024, 11, 10) <= datetime.strptime(c, '%Y-%m-%d').date() <= date(2024, 12, 31)]
    att_24 = att_24[keep_24]

    # 2025
    df_2025 = pd.read_excel(file_2025)
    cols_25, _ = get_sunday_columns(df_2025, 2025)
    att_25 = build_attendance_matrix(df_2025, cols_25, nomor_list).reindex(nomor_list).fillna(0)

    # 2026
    df_2026 = pd.read_excel(file_2026)
    cols_26, _ = get_sunday_columns(df_2026, 2026)
    att_26 = build_attendance_matrix(df_2026, cols_26, nomor_list).reindex(nomor_list).fillna(0)
    keep_26 = [c for c in att_26.columns if date(2026, 1, 1) <= datetime.strptime(c, '%Y-%m-%d').date() <= date(2026, 7, 19)]
    att_26 = att_26[keep_26]

    monthly_data = {}
    for c in att_24.columns:
        m = datetime.strptime(c, '%Y-%m-%d').month
        key = f'M_2024_{m:02d}'
        monthly_data[key] = monthly_data.get(key, pd.Series(0, index=nomor_list)) + att_24[c]

    for c in att_25.columns:
        m = datetime.strptime(c, '%Y-%m-%d').month
        key = f'M_2025_{m:02d}'
        monthly_data[key] = monthly_data.get(key, pd.Series(0, index=nomor_list)) + att_25[c]

    for c in att_26.columns:
        m = datetime.strptime(c, '%Y-%m-%d').month
        key = f'M_2026_{m:02d}'
        monthly_data[key] = monthly_data.get(key, pd.Series(0, index=nomor_list)) + att_26[c]

    expected_keys = (
        ['M_2024_11', 'M_2024_12'] +
        [f'M_2025_{m:02d}' for m in range(1, 13)] +
        [f'M_2026_{m:02d}' for m in range(1, 8)]
    )
    res_df = pd.DataFrame({k: monthly_data.get(k, pd.Series(0, index=nomor_list)) for k in expected_keys}, index=nomor_list)
    return res_df

# -------------------------------------------------------------
# STANDARDIZED PIPELINE CONSTANTS (DRY Principle)
# -------------------------------------------------------------
FEATURES = [
    "Gender", "Wilayah", "Total_Hadir_2024", "Total_Hadir_2025",
    "Active_Months_2025", "Variability_2025", "Trend_H2_H1_2025", "Rasio_Hari_Raya",
    "Total_Hadir_Komisi_2025", "Jumlah_Anak_Aktif_2025", "Anak_Berhenti"
]
CATEGORICAL_FEATURES = ["Gender", "Wilayah"]
NUMERICAL_FEATURES = [
    "Total_Hadir_2024", "Total_Hadir_2025", "Active_Months_2025",
    "Variability_2025", "Trend_H2_H1_2025", "Rasio_Hari_Raya",
    "Total_Hadir_Komisi_2025", "Jumlah_Anak_Aktif_2025", "Anak_Berhenti"
]
TARGET = "Risiko_Turun"
ID_COL = "Nomor"
EXCLUDED = ["Total_Hadir_2026"]

def load_thresholds(threshold_path=None):
    """Load optimal decision thresholds from single source of truth."""
    import json
    if threshold_path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        threshold_path = os.path.join(base_dir, 'outputs', 'models', 'final_thresholds.json')
    if not os.path.exists(threshold_path):
        threshold_path = os.path.join('outputs', 'models', 'final_thresholds.json')
    with open(threshold_path, 'r') as f:
        return json.load(f)

