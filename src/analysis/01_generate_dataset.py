import pandas as pd
from datetime import datetime, date
import numpy as np

file_2024 = 'dataset/standardized/umum_2024.xlsx'
file_2025 = 'dataset/standardized/umum_2025.xlsx'
file_2026 = 'dataset/standardized/umum_2026.xlsx'
old_csv = 'dataset/processed/dataset_jemaat_final.csv'
final_csv = 'dataset/processed/dataset_jemaat_final.csv'

# Komisi files
file_pw = 'dataset/standardized/pw_2025_2026.xlsx'
file_usindah = 'dataset/standardized/usindah_2024_2026.xlsx'

print(f"Reading base data from {old_csv}...")
df_final = pd.read_csv(old_csv)

# Fix Wilayah Luar Kota (Jakarta) to LK
df_final['Wilayah'] = df_final['Wilayah'].replace('Luar Kota (Jakarta)', 'LK')

df_2024 = pd.read_excel(file_2024)
df_2025 = pd.read_excel(file_2025)
df_2026 = pd.read_excel(file_2026)
df_pw = pd.read_excel(file_pw)
df_usindah = pd.read_excel(file_usindah, skiprows=1)

def parse_date(c):
    date_str = str(c).split('.')[0].strip()
    if isinstance(c, datetime):
        try: return date(c.year, c.day, c.month)
        except ValueError: return c.date()
    try:
        if len(date_str) == 8: return datetime.strptime(date_str, '%d-%m-%y').date()
        else: return datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S').date()
    except Exception: return None

def get_sunday_columns(df, year, start_date=None, cutoff_date=None):
    sundays = []
    unique_dates = set()
    for c in df.columns:
        if c in ['No.', 'Gender', 'Alamat', 'Wilayah', 'Nomor', 'Hadir/Total', 'Persentase(%)']: continue
        dt = parse_date(c)
        if dt and dt.year == year and dt.weekday() == 6:
            if start_date and dt < start_date: continue
            if cutoff_date and dt > cutoff_date: continue
            sundays.append(c)
            unique_dates.add(dt)
    return sundays, len(unique_dates), sorted(list(unique_dates))

start_2024 = date(2024, 11, 10)
sun_cols_24, unique_sun_24, dates_24 = get_sunday_columns(df_2024, 2024, start_date=start_2024)
sun_cols_25, unique_sun_25, dates_25 = get_sunday_columns(df_2025, 2025)
cutoff_2026 = date(2026, 7, 19)
sun_cols_26, unique_sun_26, dates_26 = get_sunday_columns(df_2026, 2026, cutoff_date=cutoff_2026)

def calc_attendance(df, cols):
    df_temp = pd.DataFrame({'Nomor': df['Nomor']})
    for c in cols:
        dt = parse_date(c)
        attended = df[c].notna()
        if str(dt) not in df_temp.columns:
            df_temp[str(dt)] = attended.astype(int)
        else:
            df_temp[str(dt)] = (df_temp[str(dt)] | attended.astype(int))
    return df_temp.set_index('Nomor').sum(axis=1)

att_24 = calc_attendance(df_2024, sun_cols_24)
att_25 = calc_attendance(df_2025, sun_cols_25)
att_26 = calc_attendance(df_2026, sun_cols_26)

# Komisi Attendance
def get_komisi_attendance(df, year, cutoff=None):
    cols = []
    for c in df.columns:
        dt = parse_date(c)
        if dt and dt.year == year:
            if cutoff and dt > cutoff: continue
            cols.append(c)
    if 'Nomor' not in df.columns: return pd.Series(dtype=int)
    att = df.groupby('Nomor')[cols].apply(lambda x: (x.notna().sum(axis=1) > 0).sum())
    return att

pw_26 = get_komisi_attendance(df_pw, 2026, cutoff=cutoff_2026)
usindah_26 = get_komisi_attendance(df_usindah, 2026, cutoff=cutoff_2026)
komisi_26 = pw_26.add(usindah_26, fill_value=0)

df_recon = pd.DataFrame({'Nomor': df_final['Nomor']})
df_recon = df_recon.merge(att_24.rename('Total_Hadir_2024'), on='Nomor', how='left')
df_recon = df_recon.merge(att_25.rename('Total_Hadir_2025'), on='Nomor', how='left')
df_recon = df_recon.merge(att_26.rename('Total_Hadir_2026'), on='Nomor', how='left')
df_recon = df_recon.merge(komisi_26.rename('Hadir_Komisi_2026'), on='Nomor', how='left')
df_recon.fillna(0, inplace=True)

df_recon['Rate_2025'] = df_recon['Total_Hadir_2025'] / 52
df_recon['Rate_2026'] = df_recon['Total_Hadir_2026'] / 29
# Berisiko JIKA (Rate 2026 < 0.5 * Rate 2025) DAN TIDAK hadir komisi sama sekali di 2026
df_recon['Risiko_Turun'] = ((df_recon['Rate_2025'] > 0) & 
                            (df_recon['Rate_2026'] < 0.5 * df_recon['Rate_2025']) & 
                            (df_recon['Hadir_Komisi_2026'] == 0)).astype(int)

# Update the dataset
cols_to_keep = ['Nomor', 'Gender', 'Alamat', 'Wilayah']
df_new = df_final[cols_to_keep].merge(df_recon[['Nomor', 'Total_Hadir_2024', 'Total_Hadir_2025', 'Total_Hadir_2026', 'Risiko_Turun']], on='Nomor', how='left')

# Save
df_new.to_csv(final_csv, index=False)
print(f"Saved to {final_csv}")
print("Class Distribution:")
print(df_new['Risiko_Turun'].value_counts())
