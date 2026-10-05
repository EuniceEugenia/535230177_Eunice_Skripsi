"""
Tujuan Script:
Merekonstruksi dan mengaudit lineage pembentukan target C2 dari raw data untuk menjamin 
reproducibility. Script ini BUKAN replacement untuk pipeline, melainkan murni untuk audit.

Definisi Target C2:
- Menggunakan Sunday-only attendance.
- Denominator 2025: 52 (seluruh hari Minggu di 2025).
- Denominator 2026: 29 (seluruh hari Minggu hingga cutoff 19 Juli 2026).
- Rate_2025 = Total_Hadir_2025_Sunday / 52
- Rate_2026 = Total_Hadir_2026_Sunday / 29
- Risiko_Turun = 1 JIKA Rate_2025 > 0 DAN Rate_2026 < 0.5 * Rate_2025, selain itu 0.
- Total_Hadir_2026 HANYA digunakan untuk membentuk target dan TIDAK BOLEH menjadi predictor.
"""

import pandas as pd
from datetime import datetime, date
import numpy as np
import sys

file_2025 = 'dataset/raw/attendance_2025.xls.xlsx'
file_2026 = 'dataset/raw/attendance_2026.xls.xlsx'
final_csv = 'dataset/processed/dataset_jemaat_final.csv'

print(f"Exact input files:\n1. {file_2025}\n2. {file_2026}\n3. {final_csv}\n")

try:
    df_2025 = pd.read_excel(file_2025)
    df_2026 = pd.read_excel(file_2026)
    df_final = pd.read_csv(final_csv)
except Exception as e:
    print(f"RECONSTRUCTION: NOT VERIFIED (Failed to load files: {e})")
    sys.exit(0)

def parse_date(c):
    date_str = str(c).split('.')[0].strip()
    if isinstance(c, datetime):
        try:
            return date(c.year, c.day, c.month)
        except ValueError:
            return c.date()
    try:
        if len(date_str) == 8:
            return datetime.strptime(date_str, '%d-%m-%y').date()
        else:
            dt_wrong = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
            return date(dt_wrong.year, dt_wrong.day, dt_wrong.month)
    except Exception:
        return None

def get_sunday_columns(df, year, cutoff_date=None):
    sundays = []
    unique_dates = set()
    for c in df.columns:
        if c in ['No.', 'Gender', 'Alamat', 'Wilayah', 'Nomor', 'Hadir/Total', 'Persentase(%)']:
            continue
        dt = parse_date(c)
        if dt and dt.year == year and dt.weekday() == 6:
            if cutoff_date and dt > cutoff_date:
                continue
            sundays.append(c)
            unique_dates.add(dt)
    return sundays, len(unique_dates), sorted(list(unique_dates))

sun_cols_25, unique_sun_25, dates_25 = get_sunday_columns(df_2025, 2025)
cutoff_2026 = date(2026, 7, 19)
sun_cols_26, unique_sun_26, dates_26 = get_sunday_columns(df_2026, 2026, cutoff_date=cutoff_2026)

print("B. TEMPORAL VALIDATION")
print(f"Sunday dates 2025 = {unique_sun_25} (Expected: 52)")
print(f"Sunday dates 2026 = {unique_sun_26} (Expected: 29)")
if unique_sun_25 > 0:
    print(f"Earliest 2025 Sunday = {dates_25[0]}")
    print(f"Latest 2025 Sunday = {dates_25[-1]}")
if unique_sun_26 > 0:
    print(f"Earliest 2026 Sunday = {dates_26[0]}")
    print(f"Latest 2026 Sunday = {dates_26[-1]} (Cutoff <= 2026-07-19)")

if unique_sun_25 != 52 or unique_sun_26 != 29:
    print("STATUS: FAIL (Denominator mismatch)")
    sys.exit(0)

def calc_attendance(df, cols):
    df_temp = pd.DataFrame({'Nomor': df['Nomor']})
    date_to_cols = {}
    for c in cols:
        dt = parse_date(c)
        if dt not in date_to_cols:
            date_to_cols[dt] = []
        date_to_cols[dt].append(c)
    
    for dt, c_list in date_to_cols.items():
        attended = df[c_list].notna().sum(axis=1) > 0
        df_temp[str(dt)] = attended.astype(int)
    
    return df_temp.set_index('Nomor').sum(axis=1)

att_25 = calc_attendance(df_2025, sun_cols_25)
att_26 = calc_attendance(df_2026, sun_cols_26)

df_recon = pd.DataFrame({'Nomor': df_final['Nomor']})
df_recon = df_recon.merge(att_25.rename('Total_Hadir_2025_Sunday'), on='Nomor', how='left')
df_recon = df_recon.merge(att_26.rename('Total_Hadir_2026_Sunday'), on='Nomor', how='left')
df_recon.fillna(0, inplace=True)

print("\nC. ATTENDANCE INTEGRITY")
has_negative = (df_recon['Total_Hadir_2025_Sunday'] < 0).any() or (df_recon['Total_Hadir_2026_Sunday'] < 0).any()
print(f"Negative attendance? {has_negative}")
print("Double counting handled by grouping dates? Yes")

df_recon['Rate_2025'] = df_recon['Total_Hadir_2025_Sunday'] / 52
df_recon['Rate_2026'] = df_recon['Total_Hadir_2026_Sunday'] / 29
df_recon['Risiko_Turun_Recon'] = ((df_recon['Rate_2025'] > 0) & (df_recon['Rate_2026'] < 0.5 * df_recon['Rate_2025'])).astype(int)

print("\nA. POPULATION VALIDATION")
print(f"Jumlah ID = {len(df_recon)}")
print(f"Unique ID = {df_recon['Nomor'].nunique()}")
print(f"Missing ID = {df_recon['Nomor'].isna().sum()}")

print("\nD. TARGET VALIDATION")
dist = df_recon['Risiko_Turun_Recon'].value_counts()
print(f"Aman (0) = {dist.get(0, 0)} (Expected: 747)")
print(f"Berisiko (1) = {dist.get(1, 0)} (Expected: 191)")

print("\nCOMPARISON DENGAN DATASET EXISTING")
comparison = df_final.merge(df_recon, on='Nomor', how='inner')
print(f"Jumlah ID overlap = {len(comparison)}")

mismatch_df = comparison[comparison['Risiko_Turun'] != comparison['Risiko_Turun_Recon']]
print(f"Jumlah label mismatch = {len(mismatch_df)}")
if len(mismatch_df) > 0:
    print("Contoh Mismatch (Max 10):")
    cols = ['Nomor', 'Risiko_Turun', 'Risiko_Turun_Recon', 'Total_Hadir_2025', 'Total_Hadir_2025_Sunday', 'Total_Hadir_2026', 'Total_Hadir_2026_Sunday']
    print(mismatch_df[cols].head(10))

if len(mismatch_df) == 0 and dist.get(0, 0) == 747 and dist.get(1, 0) == 191 and unique_sun_25 == 52 and unique_sun_26 == 29:
    print("\nRECONSTRUCTION: PASS")
else:
    print("\nRECONSTRUCTION: FAIL")
