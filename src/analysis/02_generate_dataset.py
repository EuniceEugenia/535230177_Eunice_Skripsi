import pandas as pd
from datetime import datetime, date
import numpy as np

file_2025 = 'dataset/standardized/umum_2025.xlsx'
file_2026 = 'dataset/standardized/umum_2026.xlsx'
old_csv = 'archive/dataset_build/dataset_jemaat_final_old935.csv'
final_csv = 'dataset/processed/dataset_jemaat_final.csv'

print(f"Reading base data from {old_csv}...")
df_final = pd.read_csv(old_csv)

df_2025 = pd.read_excel(file_2025)
df_2026 = pd.read_excel(file_2026)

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

print(f"Sundays 2025: {unique_sun_25}")
print(f"Sundays 2026 (cutoff 19 July): {unique_sun_26}")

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
df_recon = df_recon.merge(att_25.rename('Total_Hadir_2025'), on='Nomor', how='left')
df_recon = df_recon.merge(att_26.rename('Total_Hadir_2026'), on='Nomor', how='left')
df_recon.fillna(0, inplace=True)

df_recon['Rate_2025'] = df_recon['Total_Hadir_2025'] / 52
df_recon['Rate_2026'] = df_recon['Total_Hadir_2026'] / 29
df_recon['Risiko_Turun'] = ((df_recon['Rate_2025'] > 0) & (df_recon['Rate_2026'] < 0.5 * df_recon['Rate_2025'])).astype(int)

# Update the dataset
cols_to_keep = ['Nomor', 'Gender', 'Alamat', 'Wilayah', 'Total_Hadir_2024']
df_new = df_final[cols_to_keep].merge(df_recon[['Nomor', 'Total_Hadir_2025', 'Total_Hadir_2026', 'Risiko_Turun']], on='Nomor', how='left')

# Save
df_new.to_csv(final_csv, index=False)
print(f"Saved to {final_csv}")
print("Class Distribution:")
print(df_new['Risiko_Turun'].value_counts())
