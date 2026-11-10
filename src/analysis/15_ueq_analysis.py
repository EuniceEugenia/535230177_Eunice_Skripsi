"""
15_ueq_analysis.py
Analisis Evaluasi User Experience Questionnaire (UEQ) dari hasil survei responden.

Memproses data mentah CSV pada `dataset/raw/ueq_responses.csv` secara teranonimisasi,
melakukan transformasi skala simetris [-3, +3] sesuai polaritas 26 butir UEQ resmi,
menghitung statistik deskriptif 6 skala UEQ, kualitas tingkat tinggi (Pragmatic vs
Hedonic Quality), uji konsistensi responden (UEQ Consistency Check), pemetaan norma
benchmark global (Schrepp, Hinderks, & Thomaschewski, 2017), serta mengekspor tabel
hasil ke `outputs/ueq/` dan grafik beresolusi 300 DPI ke `figures/`.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Tuple

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import matplotlib
import numpy as np
import pandas as pd
from scipy import stats

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

RAW_CSV_PATH = os.path.join("dataset", "raw", "ueq_responses.csv")
OUT_DIR = os.path.join("outputs", "ueq")
FIG_DIR = "figures"

SCALE_ORDER = [
    "Attractiveness",
    "Perspicuity",
    "Efficiency",
    "Dependability",
    "Stimulation",
    "Novelty",
]

SCALE_LABELS_ID = {
    "Attractiveness": "Daya Tarik\n(Attractiveness)",
    "Perspicuity": "Kejelasan\n(Perspicuity)",
    "Efficiency": "Efisiensi\n(Efficiency)",
    "Dependability": "Ketepatan\n(Dependability)",
    "Stimulation": "Stimulasi\n(Stimulation)",
    "Novelty": "Kebaruan\n(Novelty)",
}

# Benchmark UEQ resmi (Schrepp, Hinderks, & Thomaschewski, 2017, Table 1)
# Tuple batas: (below_avg_min, above_avg_min, good_min, excellent_min)
BENCHMARK_THRESHOLDS: Dict[str, Tuple[float, float, float, float]] = {
    "Attractiveness": (0.70, 1.17, 1.52, 1.75),
    "Perspicuity": (0.64, 1.08, 1.56, 1.90),
    "Efficiency": (0.54, 0.98, 1.47, 1.78),
    "Dependability": (0.78, 1.14, 1.48, 1.65),
    "Stimulation": (0.50, 0.99, 1.31, 1.55),
    "Novelty": (0.30, 0.71, 1.05, 1.40),
}


@dataclass(frozen=True)
class UEQItemSpec:
    """Definisi spesifikasi tiap butir kuesioner UEQ standar 26 item."""

    item_no: int
    scale: str
    left_id: str
    right_id: str
    left_en: str
    right_en: str
    neg_to_pos: bool


UEQ_ITEMS: List[UEQItemSpec] = [
    UEQItemSpec(1, "Attractiveness", "Menyusahkan", "Menyenangkan", "Annoying", "Enjoyable", True),
    UEQItemSpec(2, "Perspicuity", "Tak dapat dipahami", "Dapat dipahami", "Not understandable", "Understandable", True),
    UEQItemSpec(3, "Novelty", "Kreatif", "Monoton", "Creative", "Dull", False),
    UEQItemSpec(4, "Perspicuity", "Mudah dipelajari", "Sulit dipelajari", "Easy to learn", "Difficult to learn", False),
    UEQItemSpec(5, "Stimulation", "Bermanfaat", "Kurang bermanfaat", "Valuable", "Inferior", False),
    UEQItemSpec(6, "Stimulation", "Membosankan", "Mengasyikkan", "Boring", "Exciting", True),
    UEQItemSpec(7, "Stimulation", "Tidak menarik", "Menarik", "Not interesting", "Interesting", True),
    UEQItemSpec(8, "Dependability", "Tidak dapat diprediksi", "Dapat diprediksi", "Unpredictable", "Predictable", True),
    UEQItemSpec(9, "Efficiency", "Cepat", "Lambat", "Fast", "Slow", False),
    UEQItemSpec(10, "Novelty", "Berdaya cipta", "Konvensional", "Inventive", "Conventional", False),
    UEQItemSpec(11, "Dependability", "Menghalangi", "Mendukung", "Obstructive", "Supportive", True),
    UEQItemSpec(12, "Attractiveness", "Baik", "Buruk", "Good", "Bad", False),
    UEQItemSpec(13, "Perspicuity", "Rumit", "Sederhana", "Complicated", "Easy", True),
    UEQItemSpec(14, "Attractiveness", "Tidak disukai", "Menggembirakan", "Unlikable", "Pleasing", True),
    UEQItemSpec(15, "Novelty", "Lazim", "Terdepan", "Usual", "Leading edge", True),
    UEQItemSpec(16, "Attractiveness", "Tidak menyenangkan", "Menyenangkan", "Unpleasant", "Pleasant", True),
    UEQItemSpec(17, "Dependability", "Aman", "Tidak aman", "Secure", "Not secure", False),
    UEQItemSpec(18, "Stimulation", "Memotivasi", "Tidak memotivasi", "Motivating", "Demotivating", False),
    UEQItemSpec(19, "Dependability", "Memenuhi ekspektasi", "Tidak memenuhi ekspektasi", "Meets expectations", "Does not meet expectations", False),
    UEQItemSpec(20, "Efficiency", "Tidak efisien", "Efisien", "Inefficient", "Efficient", True),
    UEQItemSpec(21, "Perspicuity", "Jelas", "Membingungkan", "Clear", "Confusing", False),
    UEQItemSpec(22, "Efficiency", "Tidak praktis", "Praktis", "Impractical", "Practical", True),
    UEQItemSpec(23, "Efficiency", "Terorganisasi", "Berantakan", "Organized", "Cluttered", False),
    UEQItemSpec(24, "Attractiveness", "Atraktif", "Tidak atraktif", "Attractive", "Unattractive", False),
    UEQItemSpec(25, "Attractiveness", "Ramah pengguna", "Tidak ramah pengguna", "Friendly", "Unfriendly", False),
    UEQItemSpec(26, "Novelty", "Konservatif", "Inovatif", "Conservative", "Innovative", True),
]


def format_half_up(value: float, decimals: int = 2, signed: bool = False) -> str:
    """Memformat angka desimal dengan pembulatan aritmetika standar (ROUND_HALF_UP)."""
    fmt = f"0.{'0' * decimals}"
    rounded = Decimal(str(value)).quantize(Decimal(fmt), rounding=ROUND_HALF_UP)
    prefix = "+" if signed and rounded > 0 else ""
    return f"{prefix}{rounded}"


def classify_benchmark(scale: str, mean_score: float) -> str:
    """Memetakan skor rata-rata skala ke kategori UEQ Benchmark global."""
    below_min, above_min, good_min, exc_min = BENCHMARK_THRESHOLDS[scale]
    if mean_score >= exc_min:
        return "Excellent"
    if mean_score >= good_min:
        return "Good"
    if mean_score >= above_min:
        return "Above Average"
    if mean_score >= below_min:
        return "Below Average"
    return "Bad"


def compute_cronbach_alpha(item_matrix: pd.DataFrame) -> float:
    """Menghitung koefisien reliabilitas Cronbach's Alpha untuk matriks item skala."""
    k = item_matrix.shape[1]
    if k < 2 or item_matrix.shape[0] < 2:
        return float("nan")
    item_vars = item_matrix.var(axis=0, ddof=1).sum()
    total_var = item_matrix.sum(axis=1).var(ddof=1)
    if total_var == 0:
        return float("nan")
    return float((k / (k - 1)) * (1.0 - (item_vars / total_var)))


def transform_ueq_items(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Mengonversi nilai mentah skala 1-7 menjadi rentang UEQ [-3, +3]."""
    transformed = pd.DataFrame(index=raw_df.index)
    for spec in UEQ_ITEMS:
        col = f"Item {spec.item_no}"
        vals = pd.to_numeric(raw_df[col], errors="raise").astype(float)
        if not vals.between(1, 7).all():
            raise ValueError(f"Nilai di luar rentang 1-7 terdeteksi pada kolom {col}")
        transformed[col] = (vals - 4.0) if spec.neg_to_pos else (4.0 - vals)
    return transformed


def evaluate_consistency(raw_df: pd.DataFrame, trans_df: pd.DataFrame) -> pd.DataFrame:
    """Menjalankan pemeriksaan konsistensi responden sesuai heuristik UEQ Handbook."""
    scale_items: Dict[str, List[str]] = {
        scale: [f"Item {spec.item_no}" for spec in UEQ_ITEMS if spec.scale == scale]
        for scale in SCALE_ORDER
    }
    records = []
    for idx in raw_df.index:
        flagged: List[str] = []
        for scale, cols in scale_items.items():
            row_vals = trans_df.loc[idx, cols]
            if float(row_vals.max() - row_vals.min()) > 3.0:
                flagged.append(scale)

        raw_row = pd.to_numeric(raw_df.loc[idx, [f"Item {i}" for i in range(1, 27)]])
        max_same = int(raw_row.value_counts().max())
        unique_cnt = int(raw_row.nunique())
        inconsistent_cnt = len(flagged)

        if inconsistent_cnt >= 3:
            status = "Kritis (>=3 Skala Inkonsisten)"
        elif inconsistent_cnt == 2:
            status = "Perhatian (2 Skala Inkonsisten)"
        elif max_same >= 16:
            status = "Perhatian (Dominan Jawaban Identik)"
        else:
            status = "Konsisten"

        records.append(
            {
                "Respondent_ID": f"R{idx + 1:02d}",
                "Role": str(raw_df.loc[idx, "role_col"]).strip(),
                "Dashboard_Usage_Freq": int(raw_df.loc[idx, "freq_col"]),
                "Prior_Demo_Exposure": str(raw_df.loc[idx, "demo_col"]).strip(),
                "Inconsistent_Scales_Count": inconsistent_cnt,
                "Flagged_Scales": ", ".join(flagged) if flagged else "-",
                "Raw_Unique_Values": unique_cnt,
                "Max_Same_Raw_Count": max_same,
                "Consistency_Status": status,
                "Include_Consistent_Subset": (inconsistent_cnt < 3) and (max_same < 16),
            }
        )
    return pd.DataFrame(records)


def summarize_scales(
    trans_df: pd.DataFrame, consistent_mask: pd.Series
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Menghitung ringkasan 6 skala, kualitas tingkat tinggi, dan 26 item UEQ."""
    n_total = len(trans_df)
    t_crit_full = float(stats.t.ppf(0.975, df=n_total - 1)) if n_total > 1 else 0.0

    trans_cons = trans_df.loc[consistent_mask]
    n_cons = len(trans_cons)

    respondent_scales = pd.DataFrame(index=trans_df.index)
    scale_rows = []
    for scale in SCALE_ORDER:
        cols = [f"Item {spec.item_no}" for spec in UEQ_ITEMS if spec.scale == scale]
        scores_full = trans_df[cols].mean(axis=1)
        respondent_scales[scale] = scores_full

        mean_val = float(scores_full.mean())
        sd_val = float(scores_full.std(ddof=1))
        var_val = float(scores_full.var(ddof=1))
        ci_half = float(t_crit_full * (sd_val / np.sqrt(n_total)))
        alpha_val = compute_cronbach_alpha(trans_df[cols])
        bench = classify_benchmark(scale, mean_val)

        scores_cons = trans_cons[cols].mean(axis=1)
        mean_cons = float(scores_cons.mean()) if n_cons > 0 else float("nan")
        sd_cons = float(scores_cons.std(ddof=1)) if n_cons > 1 else float("nan")
        bench_cons = classify_benchmark(scale, mean_cons) if n_cons > 0 else "-"

        scale_rows.append(
            {
                "Scale": scale,
                "Item_Count": len(cols),
                "N_Full": n_total,
                "Mean": round(mean_val, 4),
                "Std": round(sd_val, 4),
                "Variance": round(var_val, 4),
                "CI_95_HalfWidth_t": round(ci_half, 4),
                "CI_95_Lower": round(mean_val - ci_half, 4),
                "CI_95_Upper": round(mean_val + ci_half, 4),
                "Cronbachs_Alpha": round(alpha_val, 4) if not np.isnan(alpha_val) else None,
                "Benchmark_Category": bench,
                "N_Consistent": n_cons,
                "Mean_Consistent_Only": round(mean_cons, 4),
                "Std_Consistent_Only": round(sd_cons, 4),
                "Benchmark_Consistent_Only": bench_cons,
            }
        )

    scale_summary = pd.DataFrame(scale_rows)

    # Kualitas tingkat tinggi sesuai UEQ Handbook
    higher_defs = [
        ("Attractiveness", ["Attractiveness"]),
        ("Pragmatic Quality", ["Perspicuity", "Efficiency", "Dependability"]),
        ("Hedonic Quality", ["Stimulation", "Novelty"]),
    ]
    higher_rows = []
    for dim_name, included_scales in higher_defs:
        dim_scores = respondent_scales[included_scales].mean(axis=1)
        mean_val = float(dim_scores.mean())
        sd_val = float(dim_scores.std(ddof=1))
        ci_half = float(t_crit_full * (sd_val / np.sqrt(n_total)))

        dim_scores_cons = dim_scores.loc[consistent_mask]
        mean_cons = float(dim_scores_cons.mean()) if n_cons > 0 else float("nan")
        sd_cons = float(dim_scores_cons.std(ddof=1)) if n_cons > 1 else float("nan")

        higher_rows.append(
            {
                "Quality_Dimension": dim_name,
                "Scales_Included": ", ".join(included_scales),
                "N_Full": n_total,
                "Mean": round(mean_val, 4),
                "Std": round(sd_val, 4),
                "CI_95_HalfWidth_t": round(ci_half, 4),
                "CI_95_Lower": round(mean_val - ci_half, 4),
                "CI_95_Upper": round(mean_val + ci_half, 4),
                "N_Consistent": n_cons,
                "Mean_Consistent_Only": round(mean_cons, 4),
                "Std_Consistent_Only": round(sd_cons, 4),
            }
        )
    higher_summary = pd.DataFrame(higher_rows)

    return scale_summary, higher_summary, respondent_scales


def summarize_items(raw_df: pd.DataFrame, trans_df: pd.DataFrame) -> pd.DataFrame:
    """Menyusun statistik deskriptif untuk masing-masing dari 26 butir UEQ."""
    rows = []
    for spec in UEQ_ITEMS:
        col = f"Item {spec.item_no}"
        raw_vals = pd.to_numeric(raw_df[col])
        tr_vals = trans_df[col]
        rows.append(
            {
                "Item_No": spec.item_no,
                "Scale": spec.scale,
                "Left_ID": spec.left_id,
                "Right_ID": spec.right_id,
                "Left_EN": spec.left_en,
                "Right_EN": spec.right_en,
                "Polarity": "Neg->Pos" if spec.neg_to_pos else "Pos->Neg (Reversed)",
                "Raw_Mean": round(float(raw_vals.mean()), 4),
                "Transformed_Mean": round(float(tr_vals.mean()), 4),
                "Transformed_Std": round(float(tr_vals.std(ddof=1)), 4),
                "Transformed_Min": round(float(tr_vals.min()), 4),
                "Transformed_Max": round(float(tr_vals.max()), 4),
            }
        )
    return pd.DataFrame(rows)


def generate_benchmark_figure(scale_summary: pd.DataFrame) -> str:
    """Membuat grafik perbandingan 6 skala terhadap pita interval UEQ Benchmark (300 DPI)."""
    fig, ax = plt.subplots(figsize=(11.5, 6.5), dpi=300)

    x_positions = np.arange(len(SCALE_ORDER))
    bar_width = 0.68

    band_colors = {
        "Bad": "#FCA5A5",
        "Below Average": "#FDBA74",
        "Above Average": "#FDE047",
        "Good": "#86EFAC",
        "Excellent": "#22C55E",
    }

    for idx, scale in enumerate(SCALE_ORDER):
        b_min, a_min, g_min, e_min = BENCHMARK_THRESHOLDS[scale]
        bands = [
            ("Bad", -1.05, b_min),
            ("Below Average", b_min, a_min),
            ("Above Average", a_min, g_min),
            ("Good", g_min, e_min),
            ("Excellent", e_min, 2.75),
        ]
        for label, low, high in bands:
            ax.bar(
                idx,
                high - low,
                bottom=low,
                width=bar_width,
                color=band_colors[label],
                alpha=0.52,
                edgecolor="white",
                linewidth=0.8,
                zorder=1,
            )

    means = scale_summary["Mean"].values
    ci_halfs = scale_summary["CI_95_HalfWidth_t"].values
    categories = scale_summary["Benchmark_Category"].values

    ax.plot(x_positions, means, color="#1E293B", linewidth=2.2, zorder=3, label="Rata-rata Sistem (N = 10)")
    ax.errorbar(
        x_positions,
        means,
        yerr=ci_halfs,
        fmt="o",
        color="#1E3A8A",
        ecolor="#1E3A8A",
        elinewidth=2.0,
        capsize=6,
        markersize=9,
        markeredgecolor="white",
        markeredgewidth=1.5,
        zorder=4,
        label="Interval Kepercayaan 95% (t-dist)",
    )

    for idx, (m_val, ci_val, cat) in enumerate(zip(means, ci_halfs, categories)):
        y_text = min(2.50, m_val + ci_val + 0.08)
        ax.text(
            idx,
            y_text,
            f"{format_half_up(m_val, 2, signed=True)}\n({cat})",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#CBD5E1", alpha=0.92),
            zorder=5,
        )

    ax.axhline(0.0, color="#64748B", linestyle="--", linewidth=1.0, alpha=0.8, zorder=2)
    ax.set_xticks(x_positions)
    ax.set_xticklabels([SCALE_LABELS_ID[s] for s in SCALE_ORDER], fontsize=10, fontweight="bold")
    ax.set_ylim(-1.05, 2.82)
    ax.set_ylabel("Skor Rata-rata UEQ (Rentang -3 s.d. +3)", fontsize=11, fontweight="bold")
    ax.set_title(
        "Perbandingan Skor UEQ Sistem Dashboard terhadap Benchmark Global\n"
        "(N = 10 Responden, Norma Schrepp et al., 2017)",
        fontsize=13,
        fontweight="bold",
        pad=14,
    )
    ax.grid(axis="y", linestyle=":", alpha=0.5, zorder=0)

    legend_handles = [
        Patch(facecolor=band_colors["Excellent"], alpha=0.55, label="Excellent (Top 10%)"),
        Patch(facecolor=band_colors["Good"], alpha=0.55, label="Good"),
        Patch(facecolor=band_colors["Above Average"], alpha=0.55, label="Above Average"),
        Patch(facecolor=band_colors["Below Average"], alpha=0.55, label="Below Average"),
        Patch(facecolor=band_colors["Bad"], alpha=0.55, label="Bad (Bottom 25%)"),
    ]
    line_handles, line_labels = ax.get_legend_handles_labels()
    ax.legend(
        handles=line_handles + legend_handles,
        loc="lower left",
        ncol=2,
        fontsize=8.8,
        frameon=True,
        facecolor="white",
        edgecolor="#CBD5E1",
    )

    plt.tight_layout()
    out_path = os.path.join(FIG_DIR, "ueq_benchmark_comparison.png")
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()
    return out_path


def generate_higher_quality_figure(higher_summary: pd.DataFrame) -> str:
    """Membuat grafik ringkasan Attractiveness, Pragmatic Quality, dan Hedonic Quality (300 DPI)."""
    fig, ax = plt.subplots(figsize=(8.5, 5.2), dpi=300)

    labels = [
        "Daya Tarik\n(Attractiveness)",
        "Kualitas Pragmatis\n(Perspicuity, Efficiency, Dependability)",
        "Kualitas Hedonis\n(Stimulation, Novelty)",
    ]
    means = higher_summary["Mean"].values
    ci_halfs = higher_summary["CI_95_HalfWidth_t"].values
    colors = ["#4F46E5", "#0284C7", "#7C3AED"]

    x_pos = np.arange(len(labels))
    bars = ax.bar(
        x_pos,
        means,
        yerr=ci_halfs,
        width=0.52,
        color=colors,
        alpha=0.88,
        capsize=7,
        error_kw={"ecolor": "#1E293B", "elinewidth": 1.8},
        zorder=3,
    )

    for bar, m_val, ci_val in zip(bars, means, ci_halfs):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            m_val + ci_val + 0.08,
            f"{format_half_up(m_val, 2, signed=True)}\n(±{format_half_up(ci_val, 2)})",
            ha="center",
            va="bottom",
            fontsize=10.5,
            fontweight="bold",
            color="#0F172A",
        )

    ax.axhline(0.8, color="#16A34A", linestyle="--", linewidth=1.2, alpha=0.85, label="Batas Evaluasi Positif (> +0,80)")
    ax.axhline(0.0, color="#64748B", linestyle="-", linewidth=0.9, alpha=0.7)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(labels, fontsize=9.8, fontweight="bold")
    ax.set_ylim(-0.2, 2.75)
    ax.set_ylabel("Skor Rata-rata (Rentang -3 s.d. +3)", fontsize=11, fontweight="bold")
    ax.set_title(
        "Ringkasan Dimensi Kualitas UEQ (Attractiveness, Pragmatic, Hedonic)\n"
        "Evaluasi Pengguna Dashboard GKB (N = 10, 95% CI)",
        fontsize=12.5,
        fontweight="bold",
        pad=14,
    )
    ax.grid(axis="y", linestyle=":", alpha=0.5, zorder=0)
    ax.legend(loc="upper right", fontsize=9.5, frameon=True)

    plt.tight_layout()
    out_path = os.path.join(FIG_DIR, "ueq_pragmatic_hedonic.png")
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()
    return out_path


def generate_item_profile_figure(item_summary: pd.DataFrame) -> str:
    """Membuat grafik profil skor rata-rata 26 item UEQ terkelompok per skala (300 DPI)."""
    ordered = item_summary.copy()
    ordered["Scale_Rank"] = ordered["Scale"].map({s: i for i, s in enumerate(SCALE_ORDER)})
    ordered = ordered.sort_values(["Scale_Rank", "Item_No"], ascending=[False, False]).reset_index(drop=True)

    scale_palette = {
        "Attractiveness": "#4F46E5",
        "Perspicuity": "#0284C7",
        "Efficiency": "#0D9488",
        "Dependability": "#2563EB",
        "Stimulation": "#9333EA",
        "Novelty": "#DB2777",
    }

    fig, ax = plt.subplots(figsize=(11, 10.5), dpi=300)
    y_pos = np.arange(len(ordered))
    colors = [scale_palette[s] for s in ordered["Scale"]]
    means = ordered["Transformed_Mean"].values

    ax.barh(y_pos, means, height=0.66, color=colors, alpha=0.88, zorder=3)

    y_labels = [
        f"Item {int(r.Item_No):02d} [{r.Scale[:3].upper()}]: {r.Left_ID} / {r.Right_ID}"
        for r in ordered.itertuples()
    ]
    for y_val, m_val in zip(y_pos, means):
        offset = 0.06 if m_val >= 0 else -0.06
        ha = "left" if m_val >= 0 else "right"
        ax.text(
            m_val + offset,
            y_val,
            format_half_up(m_val, 2, signed=True),
            va="center",
            ha=ha,
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.85),
            zorder=4,
        )

    ax.axvline(0.0, color="#475569", linewidth=1.1, zorder=2)
    ax.axvline(0.8, color="#16A34A", linestyle="--", linewidth=1.0, alpha=0.8, zorder=2, label="Ambang Evaluasi Positif (+0,80)")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(y_labels, fontsize=8.8)
    ax.set_xlim(-1.0, 2.95)
    ax.set_xlabel("Rata-rata Skor Tertransformasi (Negatif -3 s.d. Positif +3)", fontsize=10.5, fontweight="bold")
    ax.set_title(
        "Profil Rata-rata Skor 26 Butir UEQ Dikelompokkan Berdasarkan Skala\n"
        "(N = 10 Responden)",
        fontsize=13,
        fontweight="bold",
        pad=14,
    )
    ax.grid(axis="x", linestyle=":", alpha=0.5, zorder=0)

    legend_handles = [Patch(facecolor=scale_palette[s], label=s) for s in SCALE_ORDER]
    line_handles, _ = ax.get_legend_handles_labels()
    ax.legend(
        handles=legend_handles + line_handles,
        loc="upper center",
        bbox_to_anchor=(0.45, -0.065),
        ncol=4,
        fontsize=8.8,
        frameon=True,
        facecolor="white",
        edgecolor="#CBD5E1",
    )

    plt.tight_layout()
    out_path = os.path.join(FIG_DIR, "ueq_item_profile.png")
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()
    return out_path


def main() -> None:
    """Menjalankan pipeline lengkap analisis UEQ dan menghasilkan berkas output serta grafik."""
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(FIG_DIR, exist_ok=True)

    raw_df = pd.read_csv(RAW_CSV_PATH)
    raw_df.columns = [c.strip() for c in raw_df.columns]

    role_col = next(c for c in raw_df.columns if c.startswith("Peran Pelayanan"))
    freq_col = next(c for c in raw_df.columns if c.startswith("Seberapa sering"))
    demo_col = next(c for c in raw_df.columns if c.startswith("Apakah sebelumnya"))
    improve_col = next(c for c in raw_df.columns if c.startswith("Menurut Anda"))
    feature_col = next(c for c in raw_df.columns if c.startswith("Apakah ada fitur"))

    work_df = raw_df.copy()
    work_df = work_df.rename(
        columns={
            role_col: "role_col",
            freq_col: "freq_col",
            demo_col: "demo_col",
            improve_col: "improve_col",
            feature_col: "feature_col",
        }
    )

    trans_df = transform_ueq_items(work_df)
    consistency_df = evaluate_consistency(work_df, trans_df)
    consistent_mask = consistency_df["Include_Consistent_Subset"]

    scale_summary, higher_summary, _ = summarize_scales(trans_df, consistent_mask)
    item_summary = summarize_items(work_df, trans_df)

    feedback_df = pd.DataFrame(
        {
            "Respondent_ID": consistency_df["Respondent_ID"],
            "Role": consistency_df["Role"],
            "Improvement_Feedback": work_df["improve_col"].fillna("-").astype(str).str.strip(),
            "Additional_Feature_Suggestion": work_df["feature_col"].fillna("-").astype(str).str.strip(),
        }
    )

    # Ekspor CSV teranonimisasi ke outputs/ueq/
    scale_summary.to_csv(os.path.join(OUT_DIR, "ueq_scale_summary.csv"), index=False)
    higher_summary.to_csv(os.path.join(OUT_DIR, "ueq_higher_level_quality.csv"), index=False)
    item_summary.to_csv(os.path.join(OUT_DIR, "ueq_item_summary.csv"), index=False)
    consistency_df.to_csv(os.path.join(OUT_DIR, "ueq_respondent_consistency.csv"), index=False)
    feedback_df.to_csv(os.path.join(OUT_DIR, "ueq_qualitative_feedback.csv"), index=False)

    summary_payload = {
        "n_respondents": int(len(work_df)),
        "n_consistent_subset": int(consistent_mask.sum()),
        "role_distribution": consistency_df["Role"].value_counts().to_dict(),
        "dashboard_usage_freq_mean": round(float(consistency_df["Dashboard_Usage_Freq"].mean()), 4),
        "dashboard_usage_freq_min": int(consistency_df["Dashboard_Usage_Freq"].min()),
        "dashboard_usage_freq_max": int(consistency_df["Dashboard_Usage_Freq"].max()),
        "benchmark_reference": "Schrepp, Hinderks, & Thomaschewski (2017)",
        "scales": scale_summary.to_dict(orient="records"),
        "higher_level_quality": higher_summary.to_dict(orient="records"),
        "consistency_details": consistency_df.to_dict(orient="records"),
    }
    with open(os.path.join(OUT_DIR, "ueq_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary_payload, f, indent=2, ensure_ascii=False)

    # Visualisasi 300 DPI ke figures/
    fig_bench = generate_benchmark_figure(scale_summary)
    fig_hq = generate_higher_quality_figure(higher_summary)
    fig_items = generate_item_profile_figure(item_summary)

    print("=== RINGKASAN EVALUASI UEQ (N = {}) ===".format(len(work_df)))
    print(scale_summary[["Scale", "Mean", "Std", "CI_95_HalfWidth_t", "Cronbachs_Alpha", "Benchmark_Category"]].to_string(index=False))
    print("\n=== KUALITAS TINGKAT TINGGI ===")
    print(higher_summary[["Quality_Dimension", "Mean", "Std", "CI_95_HalfWidth_t"]].to_string(index=False))
    print("\n=== UJI KONSISTENSI RESPONDEN ===")
    print(consistency_df[["Respondent_ID", "Role", "Inconsistent_Scales_Count", "Consistency_Status", "Flagged_Scales"]].to_string(index=False))
    print(f"\n[OK] Output CSV/JSON tersimpan di: {OUT_DIR}/")
    print(f"[OK] Figures tersimpan: {fig_bench}, {fig_hq}, {fig_items}")


if __name__ == "__main__":
    main()
