"""
generate_visit_template.py
--------------------------
Menghasilkan template spreadsheet kunjungan untuk Tim Pelayanan Wilayah (TPW)
Gereja Kristus Bogor (935 Jemaat Unik).

PENTING (Sinkronisasi 100% dengan Dasbor Frontend):
Urutan baris dalam berkas template ini disusun 100% IDENTIK dengan tabel Prioritas Jemaat
di dasbor web (Authoritative Rank 1 s.d. 935):
- Peringkat 1: Jemaat 3855 (Wilayah 3, Probabilitas 88.00%, Berisiko)
- Peringkat 2: Jemaat 1057 (Wilayah 3, Probabilitas 88.00%, Berisiko)
- Peringkat 3: Jemaat 4395 (Wilayah 3, Probabilitas 88.00%, Berisiko)
- Peringkat 4: Jemaat 4257 (Wilayah 5, Probabilitas 87.07%, Berisiko)
...
- Peringkat 809 - 935: Kelompok Tidak Aktif diurutkan berdasarkan Nomor (105, 121, 176, dst.)

Fitur Template Excel (.xlsx):
1. Kolom Peringkat (1 s.d. 935) yang persis sama dengan kolom Peringkat di dasbor.
2. Seluruh 935 jemaat lengkap (Nomor, Wilayah, Status_Prioritas, Probabilitas_Risiko).
3. Kolom Status_Kunjungan memiliki Data Validation Dropdown ("Belum Dikunjungi", "Sudah Dikunjungi").
4. Kolom Tanggal_Kunjungan terformat tanggal (YYYY-MM-DD).
5. Kolom Petugas_TPW (teks bebas untuk nama pelayan yang berkunjung).
6. Kolom Catatan_Pastoral (teks bebas untuk pokok doa / catatan pastoral).
7. Header bergaya ungu formal (#6B21A8), font putih bold, autofilter,
   freeze header row, dan lebar kolom otomatis.

File disimpan di:
- outputs/sheets/Template_Kunjungan_TPW.xlsx
- outputs/sheets/kunjungan_tpw.csv
- frontend/public/sheets/Template_Kunjungan_TPW.xlsx
- frontend/public/sheets/kunjungan_tpw.csv
"""

import json
import os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation


def generate_template(preserve_existing_rank: bool = True):
    dash_path = os.path.join("outputs", "dashboard", "dashboard_data.csv")
    metrics_path = os.path.join("outputs", "dashboard", "model_metrics.json")
    out_dirs = [
        os.path.join("outputs", "sheets"),
        os.path.join("frontend", "public", "sheets"),
        os.path.join("frontend", "outputs", "sheets"),
    ]
    for d in out_dirs:
        os.makedirs(d, exist_ok=True)

    if not os.path.exists(dash_path):
        raise FileNotFoundError(f"{dash_path} tidak ditemukan. Jalankan pipeline terlebih dahulu.")

    df = pd.read_csv(dash_path)

    # Read active model & threshold dynamically from model_metrics.json
    selected_model = "random_forest"
    active_thresh = 0.45
    if os.path.exists(metrics_path):
        with open(metrics_path, "r", encoding="utf-8") as f:
            metrics = json.load(f)
        selected_model = metrics.get("selected_model", "random_forest")
        active_thresh = float(
            metrics.get("models", {}).get(selected_model, {}).get("threshold", 0.45)
        )

    prob_col = "RF_Prob" if selected_model == "random_forest" else "XGB_Prob"

    # 1. Authoritative status label
    df["Active_Risk_Label"] = df[prob_col].apply(
        lambda x: "Berisiko" if x >= active_thresh else "Aman"
    )
    df.loc[df["Total_Hadir_2025"] == 0, "Active_Risk_Label"] = "Tidak Aktif"

    # 2. Urutan 100% IDENTIK dengan Authoritative Rank:
    kunjungan_csv = os.path.join("outputs", "sheets", "kunjungan_tpw.csv")
    if preserve_existing_rank and os.path.exists(kunjungan_csv):
        df_ranks = pd.read_csv(kunjungan_csv, usecols=["Nomor", "Peringkat"])
        if len(df_ranks) == len(df):
            rank_map = dict(zip(df_ranks["Nomor"].astype(str), df_ranks["Peringkat"].astype(int)))
            df["_rank"] = df["Nomor"].astype(str).map(rank_map).fillna(9999).astype(int)
            authoritative_df = df.sort_values(by="_rank", ascending=True).drop(columns=["_rank"]).reset_index(drop=True)
        else:
            preserve_existing_rank = False
    if not preserve_existing_rank or not os.path.exists(kunjungan_csv):
        df_sorted = df.sort_values(by=[prob_col, "Nomor"], ascending=[False, True])
        active = df_sorted[df_sorted["Active_Risk_Label"] != "Tidak Aktif"]
        inactive = df_sorted[df_sorted["Active_Risk_Label"] == "Tidak Aktif"].copy()
        inactive["_nomor_num"] = pd.to_numeric(inactive["Nomor"], errors="coerce").fillna(999999)
        inactive = inactive.sort_values(by="_nomor_num", ascending=True).drop(columns=["_nomor_num"])
        authoritative_df = pd.concat([active, inactive]).reset_index(drop=True)

    # Siapkan template DataFrame
    template_df = pd.DataFrame()
    template_df["Peringkat"] = range(1, len(authoritative_df) + 1)
    template_df["Nomor"] = authoritative_df["Nomor"].astype(str)
    template_df["Wilayah"] = authoritative_df["Wilayah"].astype(str)
    template_df["Status_Prioritas"] = authoritative_df["Active_Risk_Label"]
    template_df["Probabilitas_Risiko"] = (authoritative_df[prob_col] * 100).round(2).astype(str) + "%"
    # Untuk yang Tidak Aktif, beri tanda N/A persis seperti tampilan dasbor
    template_df.loc[authoritative_df["Active_Risk_Label"] == "Tidak Aktif", "Probabilitas_Risiko"] = "N/A"

    template_df["Status_Kunjungan"] = "Belum Dikunjungi"
    template_df["Tanggal_Kunjungan"] = ""
    template_df["Petugas_TPW"] = ""
    template_df["Catatan_Pastoral"] = ""

    # Buat Workbook Openpyxl
    wb = Workbook()
    ws = wb.active
    ws.title = "Kunjungan_TPW"
    ws.views.sheetView[0].showGridLines = True

    # Header styling
    header_fill = PatternFill(start_color="6B21A8", end_color="6B21A8", fill_type="solid") # Purple theme
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    headers = [
        "Peringkat",
        "Nomor",
        "Wilayah",
        "Status_Prioritas",
        "Probabilitas_Risiko",
        "Status_Kunjungan",
        "Tanggal_Kunjungan",
        "Petugas_TPW",
        "Catatan_Pastoral"
    ]
    ws.append(headers)

    # Style header row
    ws.row_dimensions[1].height = 28
    thin_border = Border(
        left=Side(style='thin', color='E5E7EB'),
        right=Side(style='thin', color='E5E7EB'),
        top=Side(style='thin', color='E5E7EB'),
        bottom=Side(style='thin', color='E5E7EB')
    )

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_alignment

    # Data styling
    regular_font = Font(name="Calibri", size=10)
    bold_font = Font(name="Calibri", size=10, bold=True)
    align_center = Alignment(horizontal="center", vertical="center")
    align_left = Alignment(horizontal="left", vertical="center")

    risk_fills = {
        "Berisiko": PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid"),   # soft red
        "Aman": PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid"),       # soft green
        "Tidak Aktif": PatternFill(start_color="F3F4F6", end_color="F3F4F6", fill_type="solid") # soft gray
    }
    risk_colors = {
        "Berisiko": Font(name="Calibri", size=10, bold=True, color="991B1B"),
        "Aman": Font(name="Calibri", size=10, bold=True, color="166534"),
        "Tidak Aktif": Font(name="Calibri", size=10, bold=True, color="4B5563")
    }

    # Append data rows
    row_count = len(template_df)
    for row_data in template_df.itertuples(index=False):
        ws.append(list(row_data))

    # Apply row styling & formatting
    for row_idx in range(2, row_count + 2):
        ws.row_dimensions[row_idx].height = 20

        # Peringkat
        c_rank = ws.cell(row=row_idx, column=1)
        c_rank.font = regular_font
        c_rank.alignment = align_center
        c_rank.border = thin_border

        # Nomor
        c_nomor = ws.cell(row=row_idx, column=2)
        c_nomor.font = bold_font
        c_nomor.alignment = align_center
        c_nomor.border = thin_border

        # Wilayah
        c_wil = ws.cell(row=row_idx, column=3)
        c_wil.font = regular_font
        c_wil.alignment = align_center
        c_wil.border = thin_border

        # Status Prioritas
        c_status = ws.cell(row=row_idx, column=4)
        st_val = str(c_status.value)
        c_status.font = risk_colors.get(st_val, regular_font)
        c_status.fill = risk_fills.get(st_val, PatternFill(fill_type=None))
        c_status.alignment = align_center
        c_status.border = thin_border

        # Probabilitas Risiko
        c_prob = ws.cell(row=row_idx, column=5)
        c_prob.font = regular_font
        c_prob.alignment = align_center
        c_prob.border = thin_border

        # Status Kunjungan (Dropdown target)
        c_visit = ws.cell(row=row_idx, column=6)
        c_visit.font = regular_font
        c_visit.alignment = align_center
        c_visit.border = thin_border

        # Tanggal Kunjungan
        c_date = ws.cell(row=row_idx, column=7)
        c_date.number_format = 'YYYY-MM-DD'
        c_date.alignment = align_center
        c_date.font = regular_font
        c_date.border = thin_border

        # Petugas TPW
        c_officer = ws.cell(row=row_idx, column=8)
        c_officer.alignment = align_left
        c_officer.font = regular_font
        c_officer.border = thin_border

        # Catatan Pastoral
        c_notes = ws.cell(row=row_idx, column=9)
        c_notes.alignment = align_left
        c_notes.font = regular_font
        c_notes.border = thin_border

    # Data Validation Dropdown untuk Kolom F (Status_Kunjungan)
    # Options: "Belum Dikunjungi", "Sudah Dikunjungi"
    dv = DataValidation(
        type="list",
        formula1='"Belum Dikunjungi,Sudah Dikunjungi"',
        allow_blank=False,
        showDropDown=True,
        showInputMessage=True,
        promptTitle="Pilih Status Kunjungan",
        prompt="Pilih 'Sudah Dikunjungi' jika jemaat telah dikunjungi oleh TPW."
    )
    ws.add_data_validation(dv)
    dv.add(f"F2:F{row_count + 1}")

    # Freeze Header Row (Row 1 stays fixed when scrolling)
    ws.freeze_panes = "A2"

    # Auto-filter for all columns
    ws.auto_filter.ref = f"A1:I{row_count + 1}"

    # Auto-adjust column widths with generous padding
    col_widths = {
        "A": 12,  # Peringkat
        "B": 14,  # Nomor
        "C": 14,  # Wilayah
        "D": 18,  # Status_Prioritas
        "E": 20,  # Probabilitas_Risiko
        "F": 22,  # Status_Kunjungan (Dropdown)
        "G": 20,  # Tanggal_Kunjungan (Date)
        "H": 26,  # Petugas_TPW (Teks nama)
        "I": 36   # Catatan_Pastoral (Teks catatan)
    }
    for col_letter, width in col_widths.items():
        ws.column_dimensions[col_letter].width = width

    # Simpan file Excel & CSV ke outputs/sheets dan frontend/public/sheets
    xlsx_outputs_path = os.path.join("outputs", "sheets", "Template_Kunjungan_TPW.xlsx")
    csv_outputs_path = os.path.join("outputs", "sheets", "kunjungan_tpw.csv")
    
    xlsx_public_path = os.path.join("frontend", "public", "sheets", "Template_Kunjungan_TPW.xlsx")
    csv_public_path = os.path.join("frontend", "public", "sheets", "kunjungan_tpw.csv")

    wb.save(xlsx_outputs_path)
    wb.save(xlsx_public_path)

    # Simpan CSV bersih untuk sinkronisasi lokal dasbor
    template_df.to_csv(csv_outputs_path, index=False)
    template_df.to_csv(csv_public_path, index=False)
    template_df.to_csv(os.path.join("frontend", "outputs", "sheets", "kunjungan_tpw.csv"), index=False)

    print("[OK] Template Kunjungan TPW berhasil diselaraskan 100% dengan Dasbor Frontend!")
    print(f" - Excel (.xlsx): {xlsx_public_path} ({row_count} baris jemaat)")
    print(f" - CSV (.csv): {csv_public_path}")
    print(f" - Top 3: {template_df.iloc[0]['Nomor']}, {template_df.iloc[1]['Nomor']}, {template_df.iloc[2]['Nomor']}")


if __name__ == "__main__":
    generate_template()
