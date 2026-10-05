"""
Feature Engineering Module for Jemaat Church Attendance
Provides enhanced predictors using 2025 Sunday-only attendance.
"""

import pandas as pd
import numpy as np
from datetime import datetime, date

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
        2024: [date(2024, 2, 14), date(2024, 3, 24), date(2024, 3, 28), date(2024, 3, 29), date(2024, 3, 31), date(2024, 5, 9), date(2024, 5, 19), date(2024, 12, 25)],
        2025: [date(2025, 3, 5), date(2025, 4, 13), date(2025, 4, 17), date(2025, 4, 18), date(2025, 4, 20), date(2025, 5, 29), date(2025, 6, 8), date(2025, 12, 25)]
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

def generate_enhanced_features(df_jemaat, file_2025='dataset/standardized/umum_2025.xlsx'):
    """
    Computes Active_Months_2025, Variability_2025, Trend_H2_H1_2025, and Rasio_Hari_Raya
    from raw 2025 attendance data, merging them into the provided df_jemaat.
    
    Definitions:
    - Active_Months_2025: count(monthly Sunday attendance > 0) in 2025
    - Variability_2025: np.std(monthly_attendance, ddof=0) in 2025
    - Trend_H2_H1_2025: sum(H2) - sum(H1) in 2025
    - Rasio_Hari_Raya: proportion of key holidays attended in 2025 (0.0 to 1.0)
    
    Source: Sunday-only attendance from 2025 (and specific holiday dates)
    Period: Jan 1, 2025 - Dec 31, 2025
    Leakage boundary: No data from 2026 is used.
    """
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
        date(2025, 3, 5): "Rabu Abu",
        date(2025, 4, 13): "Minggu Palma",
        date(2025, 4, 17): "Kamis Putih",
        date(2025, 4, 18): "Jumat Agung",
        date(2025, 4, 20): "Paskah",
        date(2025, 5, 29): "Kenaikan Yesus Kristus",
        date(2025, 6, 8): "Pentakosta",
        date(2025, 12, 25): "Natal"
    }

    active_months = []
    var_attendance = []
    trend_h2_h1 = []
    rasio_hari_raya = []
    detail_hari_raya = []
    
    total_holidays = len(unique_holidays) if len(unique_holidays) > 0 else 8
    
    for idx, row in att_25.iterrows():
        monthly_att = []
        for m in range(1, 13):
            cols = month_cols[m]
            m_att = row[cols].sum() if cols else 0
            monthly_att.append(m_att)
        
        active_months.append(sum([1 for x in monthly_att if x > 0]))
        var_attendance.append(np.std(monthly_att, ddof=0))
        
        h1 = sum(monthly_att[:6])
        h2 = sum(monthly_att[6:])
        trend_h2_h1.append(h2 - h1)
        
        if idx in hol_25.index:
            hol_row = hol_25.loc[idx]
            hol_att = hol_row.sum()
            attended_hols = []
            for dt_str, val in hol_row.items():
                if val > 0:
                    dt = datetime.strptime(dt_str, '%Y-%m-%d').date()
                    name = holiday_names.get(dt, str(dt))
                    attended_hols.append(name)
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
    
    return df_enh
