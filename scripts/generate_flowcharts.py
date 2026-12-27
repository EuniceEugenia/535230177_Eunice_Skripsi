"""
generate_flowcharts.py
----------------------
Centralized, deterministic (300 DPI) generator for all system flowcharts and
supporting architecture diagrams with strict sharp 90-degree corners on all
rectangular process/container/label blocks (no rounded corners on ordinary
rectangles), while preserving standard ISO 5807 / UML symbols for terminators,
parallelograms (I/O), diamonds (decisions), cylinders (storage), circles
(connectors), and ellipses (use cases).

Generated outputs (when run with default or --out-dir):
- Code/figures/flowchart_training_l3_1.png   (single-page training flowchart)
- Code/figures/flowchart_testing_l4_1.png    (single-page testing flowchart)
- Optional --extra-dir outputs for thesis/prototype/paper packaging:
    - skripsi_l3_part1.png, skripsi_l3_part2.png (2623 x 3152 px)
    - skripsi_l4_part1.png, skripsi_l4_part2.png (2623 x 3152 px)
    - paper_fig1_methodology.png                 (2970 x 2083 px)
    - proto_use_case.png                         (3493 x 2203 px)
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.patches as patches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

DPI = 300
FONT_FAMILY = "DejaVu Sans"

# Consistent academic color palette
NAVY_FILL = "#14274E"
NAVY_EDGE = "#0F1D3A"
SLATE_FILL = "#F4F6FA"
SLATE_EDGE = "#475569"
SLATE_TITLE = "#334155"
TEXT_DARK = "#1E293B"
TEXT_MUTED = "#475569"
ARROW_COLOR = "#334155"

BLUE_FILL = "#EFF6FF"
BLUE_EDGE = "#1D4ED8"
BLUE_TITLE = "#1D4ED8"
INDIGO_EDGE = "#1E3A8A"
INDIGO_TITLE = "#1E3A8A"

PURPLE_FILL = "#F8F2FC"
PURPLE_EDGE = "#7E22CE"
PURPLE_TITLE = "#7E22CE"

AMBER_FILL = "#FFFBEB"
AMBER_EDGE = "#B45309"
AMBER_TITLE = "#92400E"

GREEN_FILL = "#ECFDF5"
GREEN_EDGE = "#047857"
GREEN_TITLE = "#065F46"

DASH_GRAY_FILL = "#F8FAFC"
DASH_GRAY_EDGE = "#94A3B8"
HEADER_GRAY_FILL = "#E2E8F0"

DASH_GREEN_FILL = "#F0FDF4"
DASH_GREEN_EDGE = "#10B981"
HEADER_GREEN_FILL = "#D1FAE5"


def create_canvas(
    width_px: int,
    height_px: int,
    xlim: tuple[float, float] = (0.0, 100.0),
    ylim: tuple[float, float] = (0.0, 120.0),
) -> tuple[plt.Figure, plt.Axes]:
    """Create a fixed-pixel-dimension figure and clean axes without margins."""
    fig = plt.figure(figsize=(width_px / DPI, height_px / DPI), dpi=DPI, facecolor="white")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.axis("off")
    return fig, ax


def save_exact_png(fig: plt.Figure, out_path: Path, width_px: int, height_px: int) -> None:
    """Save figure at 300 DPI and guarantee exact target pixel dimensions."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=DPI, facecolor="white")
    plt.close(fig)
    with Image.open(out_path) as im:
        if im.size != (width_px, height_px):
            resized = im.resize((width_px, height_px), Image.Resampling.LANCZOS)
            resized.save(out_path, dpi=(DPI, DPI))


def draw_rect(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    facecolor: str,
    edgecolor: str,
    lw: float = 2.0,
    linestyle: str = "-",
    zorder: int = 3,
) -> None:
    """Draw a strict 90-degree sharp-corner rectangle (no rounded corners)."""
    rect = patches.Rectangle(
        (x, y),
        w,
        h,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        linestyle=linestyle,
        joinstyle="miter",
        zorder=zorder,
    )
    ax.add_patch(rect)


def draw_terminator(
    ax: plt.Axes,
    cx: float,
    cy: float,
    w: float,
    h: float,
    text: str,
    fontsize: float = 13.0,
) -> None:
    """Draw an ISO 5807 stadium/pill terminator shape for Start/End nodes."""
    # Exact stadium polygon using true semicircular left/right caps
    r = h / 2.0
    x_left = cx - w / 2.0 + r
    x_right = cx + w / 2.0 - r
    theta_right = np.linspace(-np.pi / 2.0, np.pi / 2.0, 48)
    theta_left = np.linspace(np.pi / 2.0, 3.0 * np.pi / 2.0, 48)
    pts = np.vstack(
        [
            np.column_stack([x_right + r * np.cos(theta_right), cy + r * np.sin(theta_right)]),
            np.column_stack([x_left + r * np.cos(theta_left), cy + r * np.sin(theta_left)]),
        ]
    )
    poly = patches.Polygon(
        pts,
        closed=True,
        facecolor=NAVY_FILL,
        edgecolor=NAVY_EDGE,
        linewidth=1.8,
        zorder=4,
    )
    ax.add_patch(poly)
    ax.text(
        cx,
        cy,
        text,
        ha="center",
        va="center",
        color="white",
        fontsize=fontsize,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        zorder=5,
    )


def draw_parallelogram(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    skew: float,
    facecolor: str,
    edgecolor: str,
    lw: float = 2.0,
    zorder: int = 4,
) -> None:
    """Draw a sharp-corner ISO 5807 parallelogram for Input/Output nodes."""
    pts = [
        (x, y),
        (x + w - skew, y),
        (x + w, y + h),
        (x + skew, y + h),
    ]
    poly = patches.Polygon(
        pts,
        closed=True,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        joinstyle="miter",
        zorder=zorder,
    )
    ax.add_patch(poly)


def draw_diamond(
    ax: plt.Axes,
    cx: float,
    cy: float,
    w: float,
    h: float,
    facecolor: str = AMBER_FILL,
    edgecolor: str = AMBER_EDGE,
    lw: float = 2.1,
    zorder: int = 4,
) -> None:
    """Draw a sharp-corner ISO 5807 diamond for Decision nodes."""
    pts = [
        (cx, cy + h / 2.0),
        (cx + w / 2.0, cy),
        (cx, cy - h / 2.0),
        (cx - w / 2.0, cy),
    ]
    poly = patches.Polygon(
        pts,
        closed=True,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        joinstyle="miter",
        zorder=zorder,
    )
    ax.add_patch(poly)


def draw_cylinder(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    cap_h: float,
    facecolor: str = GREEN_FILL,
    edgecolor: str = GREEN_EDGE,
    lw: float = 2.0,
    zorder: int = 4,
) -> None:
    """Draw an ISO 5807 cylinder for Database / Model Artifact storage."""
    cx = x + w / 2.0
    body_bottom = y + cap_h / 2.0
    body_top = y + h - cap_h / 2.0
    t = np.linspace(0, np.pi, 64)
    # Full body silhouette: bottom curve + right side + top curve + left side
    bottom_x = cx + (w / 2.0) * np.cos(np.linspace(np.pi, 2 * np.pi, 64))
    bottom_y = body_bottom + (cap_h / 2.0) * np.sin(np.linspace(np.pi, 2 * np.pi, 64))
    top_x = cx + (w / 2.0) * np.cos(t)
    top_y = body_top + (cap_h / 2.0) * np.sin(t)
    pts = np.vstack(
        [
            np.column_stack([bottom_x, bottom_y]),
            np.column_stack([top_x, top_y]),
        ]
    )
    body = patches.Polygon(
        pts,
        closed=True,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        zorder=zorder,
    )
    ax.add_patch(body)
    # Top cap ellipse (slightly tinted)
    top_cap = patches.Ellipse(
        (cx, body_top),
        w,
        cap_h,
        facecolor="#D1FAE5",
        edgecolor=edgecolor,
        linewidth=lw,
        zorder=zorder + 1,
    )
    ax.add_patch(top_cap)


def draw_connector(
    ax: plt.Axes,
    cx: float,
    cy: float,
    radius: float,
    label: str,
    note_lines: list[str],
    fontsize_label: float = 15.0,
    fontsize_note: float = 10.5,
) -> None:
    """Draw an ISO 5807 circular connector node (A / B) with side annotation."""
    circle = patches.Circle(
        (cx, cy),
        radius,
        facecolor="#DBEAFE",
        edgecolor="#1E3A8A",
        linewidth=2.3,
        zorder=5,
    )
    ax.add_patch(circle)
    ax.text(
        cx,
        cy,
        label,
        ha="center",
        va="center",
        color="#0F172A",
        fontsize=fontsize_label,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        zorder=6,
    )
    ax.text(
        cx + radius + 1.8,
        cy,
        "\n".join(note_lines),
        ha="left",
        va="center",
        color=TEXT_DARK,
        fontsize=fontsize_note,
        fontstyle="italic",
        fontfamily=FONT_FAMILY,
        linespacing=1.25,
        zorder=6,
    )


def draw_badge(
    ax: plt.Axes,
    cx: float,
    cy: float,
    w: float,
    h: float,
    text: str,
    facecolor: str,
    edgecolor: str,
    textcolor: str,
    fontsize: float = 9.0,
) -> None:
    """Draw a sharp 90-degree rectangular branch badge (no rounded corners)."""
    draw_rect(
        ax,
        cx - w / 2.0,
        cy - h / 2.0,
        w,
        h,
        facecolor=facecolor,
        edgecolor=edgecolor,
        lw=1.4,
        zorder=6,
    )
    ax.text(
        cx,
        cy,
        text,
        ha="center",
        va="center",
        color=textcolor,
        fontsize=fontsize,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        zorder=7,
    )


def draw_arrow(
    ax: plt.Axes,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    lw: float = 2.0,
    color: str = ARROW_COLOR,
    zorder: int = 5,
) -> None:
    """Draw a clean straight arrow."""
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops={
            "arrowstyle": "-|>,head_length=0.65,head_width=0.38",
            "color": color,
            "lw": lw,
            "shrinkA": 0,
            "shrinkB": 0,
        },
        zorder=zorder,
    )


def draw_polyline(
    ax: plt.Axes,
    pts: list[tuple[float, float]],
    lw: float = 2.0,
    color: str = ARROW_COLOR,
    arrow_end: bool = False,
    zorder: int = 5,
) -> None:
    """Draw an orthogonal connector line with optional arrowhead on final segment."""
    if arrow_end and len(pts) >= 2:
        if len(pts) > 2:
            xs = [p[0] for p in pts[:-1]]
            ys = [p[1] for p in pts[:-1]]
            ax.plot(xs, ys, color=color, lw=lw, solid_joinstyle="miter", zorder=zorder)
        draw_arrow(ax, pts[-2][0], pts[-2][1], pts[-1][0], pts[-1][1], lw=lw, color=color, zorder=zorder)
    else:
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        ax.plot(xs, ys, color=color, lw=lw, solid_joinstyle="miter", zorder=zorder)


def draw_group_container(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    header_text: str,
    header_w: float,
    header_h: float,
    fill: str = DASH_GRAY_FILL,
    edge: str = DASH_GRAY_EDGE,
    header_fill: str = HEADER_GRAY_FILL,
    header_edge: str = SLATE_EDGE,
    header_color: str = TEXT_DARK,
    fontsize: float = 10.5,
) -> None:
    """Draw a dashed sharp-corner group container with a sharp-corner title bar."""
    draw_rect(ax, x, y, w, h, facecolor=fill, edgecolor=edge, lw=1.6, linestyle="--", zorder=1)
    hx = x + (w - header_w) / 2.0
    hy = y + h - header_h / 2.0
    draw_rect(ax, hx, hy, header_w, header_h, facecolor=header_fill, edgecolor=header_edge, lw=1.5, zorder=4)
    ax.text(
        x + w / 2.0,
        y + h,
        header_text,
        ha="center",
        va="center",
        color=header_color,
        fontsize=fontsize,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        zorder=5,
    )


def draw_process_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    lines: list[str],
    facecolor: str,
    edgecolor: str,
    title_color: str,
    title_size: float = 11.2,
    body_size: float = 9.5,
    body_align: str = "left",
    title_y_frac: float = 0.80,
    body_y_frac: float = 0.40,
    line_spacing: float = 1.38,
) -> None:
    """Draw a sharp-corner process rectangle with bold title and body text."""
    draw_rect(ax, x, y, w, h, facecolor=facecolor, edgecolor=edgecolor, lw=2.0, zorder=3)
    ax.text(
        x + w / 2.0,
        y + h * title_y_frac,
        title,
        ha="center",
        va="center",
        color=title_color,
        fontsize=title_size,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        zorder=5,
    )
    body = "\n".join(lines)
    if body_align == "left":
        bx = x + 2.6
        ha = "left"
    else:
        bx = x + w / 2.0
        ha = "center"
    ax.text(
        bx,
        y + h * body_y_frac,
        body,
        ha=ha,
        va="center",
        color=TEXT_DARK,
        fontsize=body_size,
        fontfamily=FONT_FAMILY,
        linespacing=line_spacing,
        zorder=5,
    )


# =============================================================================
# 1. BUKU SKRIPSI — LAMPIRAN 3 (TRAINING PART 1/2 & PART 2/2) — 2623 x 3152 px
# =============================================================================
def build_skripsi_l3_part1(out_path: Path) -> None:
    """Generate Gambar L.3.1 Flowchart Training Model (Tahap 1/2)."""
    w_px, h_px = 2623, 3152
    fig, ax = create_canvas(w_px, h_px, xlim=(0, 100), ylim=(0, 120))

    # Terminator
    draw_terminator(ax, 50.0, 113.0, 61.0, 6.8, "Mulai: Pelatihan Model (Tahap 1/2)", fontsize=13.5)
    draw_arrow(ax, 50.0, 109.6, 50.0, 106.0)

    # Group 1 container (sharp dashed rect)
    draw_group_container(
        ax,
        x=3.0,
        y=76.5,
        w=94.0,
        h=27.8,
        header_text="1. Input 3 Sumber Data Gerejasoft (Gereja Kristus Bogor)",
        header_w=62.0,
        header_h=3.4,
        fontsize=11.0,
    )

    # Fan-out arrows from header bottom (y=102.6) to 3 parallelograms (top y=96.5)
    draw_polyline(ax, [(50.0, 102.6), (50.0, 99.6)])
    draw_polyline(ax, [(18.6, 99.6), (81.4, 99.6)])
    draw_arrow(ax, 18.6, 99.6, 18.6, 96.5)
    draw_arrow(ax, 50.0, 99.6, 50.0, 96.5)
    draw_arrow(ax, 81.4, 99.6, 81.4, 96.5)

    # 3 Parallelograms
    inputs = [
        (
            4.2,
            "1a. Ibadah Umum",
            [
                "Log QR (2024–Jul 2026)",
                "Deduplikasi 935 Jemaat",
                "Dewasa Unik; Imputasi",
                "Wilayah → 'Unknown'",
            ],
        ),
        (
            35.6,
            "1b. Data Komisi",
            [
                "Absensi PW & Usindah",
                "(2024–Jul 2026)",
                "Fitur Total_Hadir_",
                "Komisi_2025 & Cek 2026",
            ],
        ),
        (
            67.0,
            "1c. Sekolah Minggu",
            [
                "Record Linkage Alamat",
                "Fuzzy Levenshtein > 90%",
                "Fitur Jumlah_Anak_Aktif",
                "& Anak_Berhenti",
            ],
        ),
    ]
    for px, title, lines in inputs:
        draw_parallelogram(ax, px, 79.0, 29.0, 17.5, skew=2.6, facecolor=BLUE_FILL, edgecolor=INDIGO_EDGE, lw=2.0)
        cx_p = px + 14.5
        ax.text(
            cx_p,
            92.2,
            title,
            ha="center",
            va="center",
            color=INDIGO_TITLE,
            fontsize=11.0,
            fontweight="bold",
            fontfamily=FONT_FAMILY,
            zorder=5,
        )
        ax.text(
            cx_p,
            85.2,
            "\n".join(lines),
            ha="center",
            va="center",
            color=TEXT_DARK,
            fontsize=9.2,
            fontfamily=FONT_FAMILY,
            linespacing=1.32,
            zorder=5,
        )

    # Fan-in from parallelograms bottom (y=79.0) to Step 2 top (y=70.5)
    draw_polyline(ax, [(18.6, 79.0), (18.6, 74.2), (81.4, 74.2), (81.4, 79.0)])
    draw_arrow(ax, 50.0, 79.0, 50.0, 70.5)

    # Step 2: Sharp purple rectangle
    draw_process_box(
        ax,
        x=3.0,
        y=40.8,
        w=94.0,
        h=29.7,
        title="2. Rekayasa 11 Fitur Historis & Formulasi Proxy Label (Bebas Data Leakage)",
        lines=[
            "• Matriks Fitur X (10 Nov 2024 – 31 Des 2025): Demografi (2), Longitudinal Ibadah (6),",
            "  Komisi PW/Usindah (1), & Keluarga/Anak (2) — Tanpa fitur Sesi Ibadah & Jam Check-in",
            "• Target Proxy Label Y (1 Jan – 19 Jul 2026, 29 minggu): Risiko_Turun = 1 JIKA",
            "  Rata_2025 > 0 DAN Rata_2026 < 0,5 × Rata_2025 DAN Komisi_2026 = 0; else Aman (0)",
            "• Distribusi Populasi: 753 Aman (80,53%) vs 182 Berisiko (19,47%) — Rasio 4,14 : 1",
            "• Terverifikasi Konfirmasi Tertulis & Stempel Ketua Umum MJ GKB (9 Desember 2026)",
        ],
        facecolor=PURPLE_FILL,
        edgecolor=PURPLE_EDGE,
        title_color=PURPLE_TITLE,
        title_size=11.8,
        body_size=9.6,
        title_y_frac=0.84,
        body_y_frac=0.39,
        line_spacing=1.42,
    )
    draw_arrow(ax, 50.0, 40.8, 50.0, 36.2)

    # Step 3: Sharp slate rectangle
    draw_process_box(
        ax,
        x=3.0,
        y=16.8,
        w=94.0,
        h=19.4,
        title="3. One-Hot Encoding (25 Kolom) & Stratified Split 80:20 (seed = 42)",
        lines=[
            "• OneHotEncoder (handle_unknown='ignore'): Gender (2) + Wilayah (14) + Numerik/Biner (9)",
            "• Data Latih (Training Set 80%): 748 sampel (602 Aman : 146 Berisiko) — 5-Fold CV & OOF",
            "• Data Uji Terkunci (Frozen Test Set 20%): 187 sampel (151 Aman : 36 Berisiko) — Evaluasi",
        ],
        facecolor=SLATE_FILL,
        edgecolor=SLATE_EDGE,
        title_color=SLATE_TITLE,
        title_size=11.8,
        body_size=9.7,
        title_y_frac=0.80,
        body_y_frac=0.36,
        line_spacing=1.45,
    )
    draw_arrow(ax, 50.0, 16.8, 50.0, 12.2)

    # Connector A
    draw_connector(
        ax,
        50.0,
        8.0,
        4.1,
        "A",
        ["Lanjut ke Halaman Berikutnya", "(Pelatihan Model & Evaluasi)"],
        fontsize_label=16.0,
        fontsize_note=10.5,
    )
    save_exact_png(fig, out_path, w_px, h_px)


def build_skripsi_l3_part2(out_path: Path) -> None:
    """Generate Gambar L.3.1 Flowchart Training Model (lanjutan, Tahap 2/2)."""
    w_px, h_px = 2623, 3152
    fig, ax = create_canvas(w_px, h_px, xlim=(0, 100), ylim=(0, 120))

    # Connector A top
    draw_connector(
        ax,
        50.0,
        113.2,
        4.1,
        "A",
        ["Lanjutan dari Tahap 1/2", "(Data Latih 748 & Uji 187)"],
        fontsize_label=16.0,
        fontsize_note=10.5,
    )
    draw_arrow(ax, 50.0, 109.1, 50.0, 105.6)

    # Group 4 container (sharp dashed rect)
    draw_group_container(
        ax,
        x=3.0,
        y=75.8,
        w=94.0,
        h=28.0,
        header_text="4. Pelatihan & Penyetelan Setara 2 Kandidat Model (5-Fold CV, seed = 42)",
        header_w=75.0,
        header_h=3.4,
        fontsize=10.8,
    )

    # Split arrows to 4a and 4b
    draw_polyline(ax, [(50.0, 102.1), (50.0, 99.3)])
    draw_polyline(ax, [(26.5, 99.3), (73.5, 99.3)])
    draw_arrow(ax, 26.5, 99.3, 26.5, 96.2)
    draw_arrow(ax, 73.5, 99.3, 73.5, 96.2)

    # 4a Random Forest (sharp blue rect)
    draw_process_box(
        ax,
        x=4.6,
        y=78.0,
        w=43.8,
        h=18.2,
        title="4a. Kandidat 1: Random Forest",
        lines=[
            "• class_weight='balanced' (Penalti 2,561×)",
            "• GridSearchCV: 12 konfigurasi × 5-Fold",
            "• Optimasi Threshold OOF: τ = 0,45",
            "• Test: F1 60,61% | Rec 83,33% | AUC 0,8756",
        ],
        facecolor=BLUE_FILL,
        edgecolor=BLUE_EDGE,
        title_color=BLUE_TITLE,
        title_size=11.0,
        body_size=9.1,
        title_y_frac=0.81,
        body_y_frac=0.38,
        line_spacing=1.38,
    )

    # 4b XGBoost (sharp purple rect)
    draw_process_box(
        ax,
        x=51.6,
        y=78.0,
        w=43.8,
        h=18.2,
        title="4b. Kandidat 2: XGBoost",
        lines=[
            "• scale_pos_weight = 4,123 (Rasio 602/146)",
            "• GridSearchCV: 8 konfigurasi × 5-Fold",
            "• Optimasi Threshold OOF: τ = 0,55",
            "• Test: Rec 86,11% | F1 60,19% | AUC 0,8717",
        ],
        facecolor=PURPLE_FILL,
        edgecolor=PURPLE_EDGE,
        title_color=PURPLE_TITLE,
        title_size=11.0,
        body_size=9.1,
        title_y_frac=0.81,
        body_y_frac=0.38,
        line_spacing=1.38,
    )

    # Merge arrows from 4a & 4b into Step 5
    draw_polyline(ax, [(26.5, 78.0), (26.5, 73.4), (73.5, 73.4), (73.5, 78.0)])
    draw_arrow(ax, 50.0, 73.4, 50.0, 70.6)

    # Step 5: Audit Validasi Tambahan (sharp purple rect — synced RUS!)
    draw_process_box(
        ax,
        x=3.0,
        y=55.6,
        w=94.0,
        h=15.0,
        title="5. Audit Validasi Tambahan (Ketahanan Metodologis)",
        lines=[
            "• Perbandingan 5 Strategi Class Imbalance (No-Weight, Cost-Sensitive, ROS, RUS, SMOTE)",
            "• Uji Ketahanan Kelompok Jemaat Aktif (N = 808) & Keselarasan 97,80% Absen ≥ 8 Minggu GKB",
            "• Audit Multi-Seed CV (5 seed) & Scale-Invariance (Non-Scaled vs StandardScaler)",
        ],
        facecolor=PURPLE_FILL,
        edgecolor=PURPLE_EDGE,
        title_color=PURPLE_TITLE,
        title_size=11.2,
        body_size=9.2,
        title_y_frac=0.80,
        body_y_frac=0.36,
        line_spacing=1.40,
    )
    draw_arrow(ax, 50.0, 55.6, 50.0, 52.3)

    # Step 6: Decision Diamond
    draw_diamond(ax, 50.0, 44.3, 55.0, 16.0, facecolor=AMBER_FILL, edgecolor=AMBER_EDGE, lw=2.1)
    ax.text(
        50.0,
        44.3,
        "6. Evaluasi Frozen Test Set (N = 187)\n& Penetapan Peran Dashboard?",
        ha="center",
        va="center",
        color=AMBER_TITLE,
        fontsize=10.8,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        linespacing=1.28,
        zorder=5,
    )

    # Left branch -> Model Default RF
    draw_polyline(ax, [(22.5, 44.3), (18.4, 44.3), (18.4, 35.1)], arrow_end=True)
    draw_badge(
        ax,
        15.4,
        39.7,
        19.0,
        2.5,
        "F1 60,61% | AUC 0,8756",
        facecolor=BLUE_FILL,
        edgecolor=BLUE_EDGE,
        textcolor=INDIGO_TITLE,
        fontsize=8.6,
    )

    # Right branch -> Pembanding XGBoost
    draw_polyline(ax, [(77.5, 44.3), (81.6, 44.3), (81.6, 35.1)], arrow_end=True)
    draw_badge(
        ax,
        84.6,
        39.7,
        17.6,
        2.5,
        "Recall 86,11% (31/36)",
        facecolor=PURPLE_FILL,
        edgecolor=PURPLE_EDGE,
        textcolor=PURPLE_TITLE,
        fontsize=8.6,
    )

    # Role boxes (sharp rects)
    draw_process_box(
        ax,
        x=3.2,
        y=24.0,
        w=44.2,
        h=11.1,
        title="Model Default: Random Forest",
        lines=[
            "F1 Tertinggi (60,61%) & AUC (0,8756)",
            "Tekan False Positive untuk Kunjungan TPW",
        ],
        facecolor=BLUE_FILL,
        edgecolor=BLUE_EDGE,
        title_color=BLUE_TITLE,
        title_size=10.8,
        body_size=9.1,
        body_align="center",
        title_y_frac=0.76,
        body_y_frac=0.33,
        line_spacing=1.35,
    )
    draw_process_box(
        ax,
        x=52.6,
        y=24.0,
        w=44.2,
        h=11.1,
        title="Pembanding Interaktif: XGBoost",
        lines=[
            "Recall Tertinggi (86,11%, 31/36 Berisiko)",
            "Sensitivitas Maksimal pada Panel Model",
        ],
        facecolor=PURPLE_FILL,
        edgecolor=PURPLE_EDGE,
        title_color=PURPLE_TITLE,
        title_size=10.8,
        body_size=9.1,
        body_align="center",
        title_y_frac=0.76,
        body_y_frac=0.33,
        line_spacing=1.35,
    )

    # Merge into Cylinder 7 (touch upper rim cleanly)
    draw_polyline(ax, [(25.3, 24.0), (25.3, 22.4), (38.2, 22.4), (38.2, 21.1)], arrow_end=True, zorder=6)
    draw_polyline(ax, [(74.7, 24.0), (74.7, 22.4), (61.8, 22.4), (61.8, 21.1)], arrow_end=True, zorder=6)

    # Cylinder 7
    draw_cylinder(ax, 9.5, 9.8, 81.0, 11.4, cap_h=2.4, facecolor=GREEN_FILL, edgecolor=GREEN_EDGE, lw=2.0)
    ax.text(
        50.0,
        16.2,
        "7. Integrasi TreeSHAP & Penyimpanan File Model",
        ha="center",
        va="center",
        color=GREEN_TITLE,
        fontsize=11.2,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        zorder=6,
    )
    ax.text(
        50.0,
        12.7,
        "rf_final.pkl | xgb_final.pkl | preprocessor.pkl | final_thresholds.json | shap_values",
        ha="center",
        va="center",
        color=TEXT_DARK,
        fontsize=9.2,
        fontfamily=FONT_FAMILY,
        zorder=6,
    )

    draw_arrow(ax, 50.0, 9.8, 50.0, 7.6)

    # End Terminator
    draw_terminator(ax, 50.0, 4.4, 55.4, 6.4, "Selesai: File Model Siap Digunakan", fontsize=13.0)
    save_exact_png(fig, out_path, w_px, h_px)


# =============================================================================
# 2. BUKU SKRIPSI — LAMPIRAN 4 (TESTING PART 1/2 & PART 2/2) — 2623 x 3152 px
# =============================================================================
def build_skripsi_l4_part1(out_path: Path) -> None:
    """Generate Gambar L.4.1 Flowchart Testing Model (Tahap 1/2)."""
    w_px, h_px = 2623, 3152
    fig, ax = create_canvas(w_px, h_px, xlim=(0, 100), ylim=(0, 120))

    draw_terminator(ax, 50.0, 113.0, 66.8, 6.8, "Mulai: Pengujian & Operasional (Tahap 1/2)", fontsize=13.2)
    draw_arrow(ax, 50.0, 109.6, 50.0, 106.0)

    draw_group_container(
        ax,
        x=3.0,
        y=74.4,
        w=94.0,
        h=30.0,
        header_text="1. Tiga Jalur Masukan Data pada Sistem Web",
        header_w=49.0,
        header_h=3.4,
        fontsize=11.0,
    )

    draw_polyline(ax, [(50.0, 102.7), (50.0, 99.8)])
    draw_polyline(ax, [(18.6, 99.8), (81.4, 99.8)])
    draw_arrow(ax, 18.6, 99.8, 18.6, 96.4)
    draw_arrow(ax, 50.0, 99.8, 50.0, 96.4)
    draw_arrow(ax, 81.4, 99.8, 81.4, 96.4)

    inputs = [
        (
            4.2,
            BLUE_FILL,
            INDIGO_EDGE,
            INDIGO_TITLE,
            "1a. Data Operasional",
            [
                "Jemaat Anonim (Nomor)",
                "Alamat: 'Dirahasiakan'",
                "Histori Ibadah, Komisi,",
                "& Anak Sekolah Minggu",
            ],
        ),
        (
            35.6,
            BLUE_FILL,
            BLUE_EDGE,
            BLUE_TITLE,
            "1b. Simulasi 11 Input",
            [
                "Formulir Interaktif",
                "(/models?tab=simulasi)",
                "Skenario Hipotetis &",
                "6 Preset SIM-01..SIM-06",
            ],
        ),
        (
            67.0,
            PURPLE_FILL,
            PURPLE_EDGE,
            PURPLE_TITLE,
            "1c. Rolling-Window",
            [
                "Modul Admin (/admin)",
                "Validasi Skema 11 Fitur,",
                "Audit Anti-Leakage,",
                "Retrain & Rollback 1-Klik",
            ],
        ),
    ]
    for px, bg, ed, tc, title, lines in inputs:
        draw_parallelogram(ax, px, 77.2, 29.0, 19.2, skew=2.6, facecolor=bg, edgecolor=ed, lw=2.0)
        cx_p = px + 14.5
        ax.text(
            cx_p,
            91.8,
            title,
            ha="center",
            va="center",
            color=tc,
            fontsize=11.0,
            fontweight="bold",
            fontfamily=FONT_FAMILY,
            zorder=5,
        )
        ax.text(
            cx_p,
            84.1,
            "\n".join(lines),
            ha="center",
            va="center",
            color=TEXT_DARK,
            fontsize=9.2,
            fontfamily=FONT_FAMILY,
            linespacing=1.34,
            zorder=5,
        )

    # Merge into Cylinder 2
    draw_polyline(ax, [(18.6, 77.2), (18.6, 69.5), (81.4, 69.5), (81.4, 77.2)])
    draw_arrow(ax, 50.0, 77.2, 50.0, 64.5)

    # Cylinder 2
    draw_cylinder(ax, 6.5, 46.2, 87.0, 18.2, cap_h=3.2, facecolor=GREEN_FILL, edgecolor=GREEN_EDGE, lw=2.0)
    ax.text(
        50.0,
        57.8,
        "2. Pemuatan File Model Terlatih (Backend FastAPI)",
        ha="center",
        va="center",
        color=GREEN_TITLE,
        fontsize=11.6,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        zorder=6,
    )
    cyl_lines = [
        "• preprocessor.pkl (OneHotEncoder terkunci — 25 kolom fitur konsisten)",
        "• rf_final.pkl (Model Default, τ = 0,45) & xgb_final.pkl (Pembanding, τ = 0,55)",
        "• final_thresholds.json, dataset_metadata.json, & Snapshot Backup Rollback",
    ]
    ax.text(
        50.0,
        51.5,
        "\n".join(cyl_lines),
        ha="center",
        va="center",
        color=TEXT_DARK,
        fontsize=9.4,
        fontfamily=FONT_FAMILY,
        linespacing=1.42,
        zorder=6,
    )
    draw_arrow(ax, 50.0, 46.2, 50.0, 38.2)

    # Step 3: Sharp slate rect
    draw_process_box(
        ax,
        x=3.0,
        y=17.4,
        w=94.0,
        h=20.8,
        title="3. Ekstraksi 11 Fitur & Transformasi Pipeline Pasca-OHE (25 Kolom)",
        lines=[
            "• Validasi tipe data & kelengkapan 11 atribut prediktor (tanpa pembentukan Proxy Label baru)",
            "• Imputasi otomatis nilai Wilayah kosong → kategori 'Unknown' & normalisasi kategorikal",
            "• Transformasi fitur ke matriks 25 kolom menggunakan preprocessor.pkl (bebas data leakage)",
            "• Pemeriksaan awal aktivitas tahun dasar (Total_Hadir_2025) untuk pemisahan jemaat aktif/pasif",
        ],
        facecolor=SLATE_FILL,
        edgecolor=SLATE_EDGE,
        title_color=SLATE_TITLE,
        title_size=11.6,
        body_size=9.5,
        title_y_frac=0.82,
        body_y_frac=0.37,
        line_spacing=1.42,
    )
    draw_arrow(ax, 50.0, 17.4, 50.0, 12.2)

    draw_connector(
        ax,
        50.0,
        8.0,
        4.1,
        "B",
        ["Lanjut ke Halaman Berikutnya", "(Inferensi, SHAP, & Dashboard TPW)"],
        fontsize_label=16.0,
        fontsize_note=10.5,
    )
    save_exact_png(fig, out_path, w_px, h_px)


def build_skripsi_l4_part2(out_path: Path) -> None:
    """Generate Gambar L.4.1 Flowchart Testing Model (lanjutan, Tahap 2/2)."""
    w_px, h_px = 2623, 3152
    fig, ax = create_canvas(w_px, h_px, xlim=(0, 100), ylim=(0, 120))

    draw_connector(
        ax,
        50.0,
        113.2,
        4.1,
        "B",
        ["Lanjutan dari Tahap 1/2", "(Matriks 25 Kolom Tertransformasi)"],
        fontsize_label=16.0,
        fontsize_note=10.5,
    )
    draw_arrow(ax, 50.0, 109.1, 50.0, 105.6)

    # Group 4 green dashed sharp rect
    draw_group_container(
        ax,
        x=3.0,
        y=75.0,
        w=94.0,
        h=28.8,
        header_text="4. Inferensi Prediktif & Penjelasan Explainable AI (Paralel)",
        header_w=61.4,
        header_h=3.4,
        fill=DASH_GREEN_FILL,
        edge=DASH_GREEN_EDGE,
        header_fill=HEADER_GREEN_FILL,
        header_edge=GREEN_EDGE,
        header_color=GREEN_TITLE,
        fontsize=11.0,
    )

    draw_polyline(ax, [(50.0, 102.1), (50.0, 99.4)])
    draw_polyline(ax, [(26.5, 99.4), (73.5, 99.4)])
    draw_arrow(ax, 26.5, 99.4, 26.5, 96.2)
    draw_arrow(ax, 73.5, 99.4, 73.5, 96.2)

    draw_process_box(
        ax,
        x=4.6,
        y=77.2,
        w=43.8,
        h=19.0,
        title="4a. Inferensi Probabilitas & Status",
        lines=[
            "• Skor probabilitas P(Risiko_Turun)",
            "• Klasifikasi Threshold Optimal:",
            "  RF τ = 0,45 | XGB τ = 0,55",
            "• Aturan Deterministik: Tidak Aktif",
            "  jika Total_Hadir_2025 = 0",
        ],
        facecolor=BLUE_FILL,
        edgecolor=BLUE_EDGE,
        title_color=BLUE_TITLE,
        title_size=11.0,
        body_size=9.2,
        title_y_frac=0.82,
        body_y_frac=0.39,
        line_spacing=1.36,
    )

    draw_process_box(
        ax,
        x=51.6,
        y=77.2,
        w=43.8,
        h=19.0,
        title="4b. Komputasi TreeSHAP Lokal",
        lines=[
            "• TreeExplainer pada RF & XGBoost",
            "• Kontribusi positif (+) pendorong",
            "  risiko & negatif (−) pelindung",
            "• Konstruksi Waterfall Plot per",
            "  individu & faktor utama pastoral",
        ],
        facecolor=PURPLE_FILL,
        edgecolor=PURPLE_EDGE,
        title_color=PURPLE_TITLE,
        title_size=11.0,
        body_size=9.2,
        title_y_frac=0.82,
        body_y_frac=0.39,
        line_spacing=1.36,
    )

    # Merge into Step 5
    draw_polyline(ax, [(26.5, 77.2), (26.5, 71.8), (73.5, 71.8), (73.5, 77.2)])
    draw_arrow(ax, 50.0, 71.8, 50.0, 68.0)

    # Step 5: Visualisasi Web Dashboard (sharp slate rect)
    draw_process_box(
        ax,
        x=3.0,
        y=49.0,
        w=94.0,
        h=19.0,
        title="5. Visualisasi Web Dashboard Interaktif (FastAPI + React/Vite)",
        lines=[
            "• Ringkasan KPI & Sebaran Wilayah (/overview) — 328 Berisiko, 480 Aman, 127 Tidak Aktif",
            "• Daftar Prioritas Jemaat & Pencatatan Kunjungan TPW (/priority)",
            "• Profil Jemaat Anonim, Tren Kehadiran 21 Bulan, & SHAP Lokal Waterfall (/member)",
            "• Perbandingan Model Setara, Diagnostik ROC/CM, Audit Metodologi, & Simulasi 11 Input (/models)",
        ],
        facecolor=SLATE_FILL,
        edgecolor=SLATE_EDGE,
        title_color=SLATE_TITLE,
        title_size=11.4,
        body_size=9.3,
        title_y_frac=0.81,
        body_y_frac=0.36,
        line_spacing=1.40,
    )
    draw_arrow(ax, 50.0, 49.0, 50.0, 45.2)

    # Step 6: Decision Diamond
    draw_diamond(ax, 50.0, 37.8, 42.0, 14.8, facecolor=AMBER_FILL, edgecolor=AMBER_EDGE, lw=2.1)
    ax.text(
        50.0,
        37.8,
        "6. Tindak Lanjut\nPastoral TPW?",
        ha="center",
        va="center",
        color=AMBER_TITLE,
        fontsize=11.0,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        linespacing=1.28,
        zorder=5,
    )

    # Ya branch -> clean elbow left from diamond vertex (x=29.0) down to Parallelogram
    draw_polyline(ax, [(29.0, 37.8), (25.2, 37.8), (25.2, 26.2)], arrow_end=True)
    draw_badge(
        ax,
        19.6,
        32.2,
        4.6,
        2.5,
        "Ya",
        facecolor=GREEN_FILL,
        edgecolor=GREEN_EDGE,
        textcolor=GREEN_TITLE,
        fontsize=9.4,
    )

    draw_parallelogram(ax, 4.4, 13.6, 46.8, 12.6, skew=2.8, facecolor=GREEN_FILL, edgecolor=GREEN_EDGE, lw=2.0)
    ax.text(
        27.8,
        23.0,
        "Sinkronisasi Google Sheets TPW",
        ha="center",
        va="center",
        color=GREEN_TITLE,
        fontsize=10.8,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        zorder=5,
    )
    ax.text(
        27.8,
        17.8,
        "Catat Status Kunjungan Wilayah / Unduh\nTemplate Kunjungan Pastoral (.xlsx)",
        ha="center",
        va="center",
        color=TEXT_DARK,
        fontsize=9.2,
        fontfamily=FONT_FAMILY,
        linespacing=1.35,
        zorder=5,
    )

    # Tidak branch -> directly down to Terminator
    draw_polyline(ax, [(71.0, 37.8), (76.6, 37.8), (76.6, 10.6), (57.8, 10.6), (57.8, 8.6)], arrow_end=True)
    draw_badge(
        ax,
        76.6,
        25.6,
        7.6,
        2.5,
        "Tidak",
        facecolor=AMBER_FILL,
        edgecolor=AMBER_EDGE,
        textcolor=AMBER_TITLE,
        fontsize=9.4,
    )

    # Ya output -> Terminator
    draw_polyline(ax, [(27.8, 13.6), (27.8, 10.6), (42.2, 10.6), (42.2, 8.6)], arrow_end=True)

    # End Terminator
    draw_terminator(ax, 50.0, 5.1, 61.0, 6.8, "Selesai: Rekomendasi Siap Digunakan", fontsize=13.2)
    save_exact_png(fig, out_path, w_px, h_px)


# =============================================================================
# 3. SINGLE-PAGE FLOWCHARTS (Code/figures/ & Laporan Prototipe) — 2940 x 3200 px
# =============================================================================
def build_single_training_flowchart(out_path: Path) -> None:
    """Generate single-page Flowchart Pelatihan Model with sharp 90° corners."""
    w_px, h_px = 2940, 3200
    fig, ax = create_canvas(w_px, h_px, xlim=(0, 100), ylim=(0, 110))

    draw_terminator(ax, 50.0, 105.6, 46.0, 5.2, "Mulai: Pelatihan Model", fontsize=13.5)
    draw_arrow(ax, 50.0, 103.0, 50.0, 100.8)

    draw_group_container(
        ax,
        x=2.6,
        y=82.2,
        w=94.8,
        h=17.2,
        header_text="1. Integrasi 3 Sumber Data Gerejasoft (GKB)",
        header_w=46.0,
        header_h=2.8,
        fontsize=11.0,
    )

    draw_polyline(ax, [(50.0, 98.0), (50.0, 96.4)])
    draw_polyline(ax, [(18.4, 96.4), (81.6, 96.4)])
    draw_arrow(ax, 18.4, 96.4, 18.4, 94.3)
    draw_arrow(ax, 50.0, 96.4, 50.0, 94.3)
    draw_arrow(ax, 81.6, 96.4, 81.6, 94.3)

    inps = [
        (3.8, "1a. Ibadah Umum", ["Log QR (2024–Jul 2026)", "935 Jemaat Dewasa Unik", "Wilayah Kosong → Unknown"]),
        (35.5, "1b. Data Komisi", ["Absensi PW & Usindah", "Fitur Total_Hadir_Komisi", "2025 & Verifikasi 2026"]),
        (67.2, "1c. Sekolah Minggu", ["Record Linkage Alamat", "Fuzzy Levenshtein > 90%", "Anak Aktif & Berhenti"]),
    ]
    for px, title, lines in inps:
        draw_parallelogram(ax, px, 83.6, 29.0, 10.7, skew=2.2, facecolor=BLUE_FILL, edgecolor=INDIGO_EDGE, lw=1.9)
        cx_p = px + 14.5
        ax.text(
            cx_p,
            91.5,
            title,
            ha="center",
            va="center",
            color=INDIGO_TITLE,
            fontsize=10.8,
            fontweight="bold",
            fontfamily=FONT_FAMILY,
            zorder=5,
        )
        ax.text(
            cx_p,
            86.8,
            "\n".join(lines),
            ha="center",
            va="center",
            color=TEXT_DARK,
            fontsize=9.1,
            fontfamily=FONT_FAMILY,
            linespacing=1.26,
            zorder=5,
        )

    draw_polyline(ax, [(18.4, 83.6), (18.4, 80.5), (81.6, 80.5), (81.6, 83.6)])
    draw_arrow(ax, 50.0, 83.6, 50.0, 78.3)

    # Step 2 (sharp purple rect)
    draw_process_box(
        ax,
        x=2.6,
        y=62.5,
        w=94.8,
        h=15.8,
        title="2. Rekayasa 11 Fitur (10 Nov 2024–31 Des 2025) & Proxy Label (1 Jan–19 Jul 2026)",
        lines=[
            "• 11 Fitur Historis: Demografi (2), Longitudinal Ibadah (6), Komisi (1), Keluarga/Anak (2) — Tanpa Sesi/Jam Check-in",
            "• Target Y: Berisiko (1) jika Rata_2025 > 0, Rata_2026 < 0,5 × Rata_2025, & Komisi_2026 = 0; selain itu Aman (0)",
            "• Distribusi: 753 Aman (80,53%) vs 182 Berisiko (19,47%) | Konfirmasi Tertulis Ketua Umum MJ GKB (9 Des 2026)",
        ],
        facecolor=PURPLE_FILL,
        edgecolor=PURPLE_EDGE,
        title_color=PURPLE_TITLE,
        title_size=11.4,
        body_size=9.2,
        title_y_frac=0.80,
        body_y_frac=0.35,
        line_spacing=1.38,
    )
    draw_arrow(ax, 50.0, 62.5, 50.0, 59.7)

    # Step 3 (sharp slate rect)
    draw_process_box(
        ax,
        x=2.6,
        y=50.5,
        w=94.8,
        h=9.2,
        title="3. One-Hot Encoding (25 Kolom) & Stratified Train-Test Split 80:20 (seed = 42)",
        lines=[
            "Training Set: 748 Sampel (602 Aman : 146 Berisiko) untuk 5-Fold CV  |  Frozen Test Set: 187 Sampel (151 Aman : 36 Berisiko)",
        ],
        facecolor=SLATE_FILL,
        edgecolor=SLATE_EDGE,
        title_color=SLATE_TITLE,
        title_size=11.4,
        body_size=9.4,
        body_align="center",
        title_y_frac=0.73,
        body_y_frac=0.29,
    )

    # Split to 4a & 4b
    draw_polyline(ax, [(50.0, 50.5), (50.0, 48.6)])
    draw_polyline(ax, [(26.3, 48.6), (73.7, 48.6)])
    draw_arrow(ax, 26.3, 48.6, 26.3, 46.8)
    draw_arrow(ax, 73.7, 48.6, 73.7, 46.8)

    # 4a & 4b (sharp rects)
    draw_process_box(
        ax,
        x=3.8,
        y=34.0,
        w=44.8,
        h=12.8,
        title="4a. Kandidat 1: Random Forest",
        lines=[
            "• class_weight='balanced' (2,561×)",
            "• 5-Fold Stratified CV (12 konfig), τ = 0,45",
            "• Test: F1 60,61% | Rec 83,33% | AUC 0,8756",
        ],
        facecolor=BLUE_FILL,
        edgecolor=BLUE_EDGE,
        title_color=BLUE_TITLE,
        title_size=11.2,
        body_size=9.3,
        title_y_frac=0.80,
        body_y_frac=0.35,
        line_spacing=1.35,
    )
    draw_process_box(
        ax,
        x=51.4,
        y=34.0,
        w=44.8,
        h=12.8,
        title="4b. Kandidat 2: XGBoost",
        lines=[
            "• scale_pos_weight = 4,123 (602/146)",
            "• 5-Fold Stratified CV (8 konfig), τ = 0,55",
            "• Test: Rec 86,11% | F1 60,19% | AUC 0,8717",
        ],
        facecolor=PURPLE_FILL,
        edgecolor=PURPLE_EDGE,
        title_color=PURPLE_TITLE,
        title_size=11.2,
        body_size=9.3,
        title_y_frac=0.80,
        body_y_frac=0.35,
        line_spacing=1.35,
    )

    # Merge into Step 5
    draw_polyline(ax, [(26.3, 34.0), (26.3, 32.5), (73.7, 32.5), (73.7, 34.0)])
    draw_arrow(ax, 50.0, 32.5, 50.0, 30.8)

    # Step 5 (sharp amber rect — synced RUS & Perbandingan!)
    draw_process_box(
        ax,
        x=2.6,
        y=22.0,
        w=94.8,
        h=8.8,
        title="5. Audit Validasi Tambahan (5 Strategi Imbalance & Kelompok Jemaat Aktif N = 808)",
        lines=[
            "Perbandingan No-Weight, Cost-Sensitive, ROS, RUS, SMOTE | Keselarasan 97,80% Absen ≥ 8 Minggu GKB | Multi-Seed CV",
        ],
        facecolor=AMBER_FILL,
        edgecolor=AMBER_EDGE,
        title_color=AMBER_TITLE,
        title_size=11.0,
        body_size=9.2,
        body_align="center",
        title_y_frac=0.73,
        body_y_frac=0.29,
    )
    draw_arrow(ax, 50.0, 22.0, 50.0, 19.3)

    # Cylinder 6
    draw_cylinder(ax, 7.6, 8.8, 84.8, 10.6, cap_h=2.1, facecolor=GREEN_FILL, edgecolor=GREEN_EDGE, lw=2.0)
    ax.text(
        50.0,
        15.2,
        "6. Penetapan Peran, Integrasi TreeSHAP & Penyimpanan File Model",
        ha="center",
        va="center",
        color=GREEN_TITLE,
        fontsize=11.2,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        zorder=6,
    )
    ax.text(
        50.0,
        11.6,
        "Default Operasional: RF (F1 60,61%) | Pembanding Interaktif: XGBoost (Rec 86,11%)\nSimpan: rf_final.pkl, xgb_final.pkl, preprocessor.pkl, final_thresholds.json, SHAP",
        ha="center",
        va="center",
        color=TEXT_DARK,
        fontsize=9.1,
        fontfamily=FONT_FAMILY,
        linespacing=1.32,
        zorder=6,
    )
    draw_arrow(ax, 50.0, 8.8, 50.0, 6.4)

    draw_terminator(ax, 50.0, 3.6, 52.0, 5.2, "Selesai: File Model Siap Digunakan", fontsize=13.2)
    save_exact_png(fig, out_path, w_px, h_px)


def build_single_testing_flowchart(out_path: Path) -> None:
    """Generate single-page Flowchart Pengujian & Operasional Sistem with sharp 90° corners."""
    w_px, h_px = 2940, 3200
    fig, ax = create_canvas(w_px, h_px, xlim=(0, 100), ylim=(0, 110))

    draw_terminator(ax, 50.0, 105.6, 56.0, 5.2, "Mulai: Pengujian & Operasional Sistem", fontsize=13.2)
    draw_arrow(ax, 50.0, 103.0, 50.0, 100.8)

    draw_group_container(
        ax,
        x=2.6,
        y=82.0,
        w=94.8,
        h=17.4,
        header_text="1. Tiga Jalur Masukan Sistem Web",
        header_w=36.0,
        header_h=2.8,
        fontsize=11.0,
    )

    draw_polyline(ax, [(50.0, 98.0), (50.0, 96.4)])
    draw_polyline(ax, [(18.4, 96.4), (81.6, 96.4)])
    draw_arrow(ax, 18.4, 96.4, 18.4, 94.3)
    draw_arrow(ax, 50.0, 96.4, 50.0, 94.3)
    draw_arrow(ax, 81.6, 96.4, 81.6, 94.3)

    inps = [
        (3.8, BLUE_FILL, INDIGO_EDGE, INDIGO_TITLE, "1a. Data Operasional", ["Jemaat Anonim (Nomor)", "Alamat 'Dirahasiakan'", "Histori Ibadah & Keluarga"]),
        (35.5, BLUE_FILL, BLUE_EDGE, BLUE_TITLE, "1b. Simulasi 11 Input", ["/models?tab=simulasi", "Input Hipotetis Langsung", "& 6 Preset SIM-01..SIM-06"]),
        (67.2, PURPLE_FILL, PURPLE_EDGE, PURPLE_TITLE, "1c. Rolling-Window", ["Modul Admin (/admin)", "Validasi 11 Fitur, Anti-", "Leakage, Retrain & Rollback"]),
    ]
    for px, bg, ed, tc, title, lines in inps:
        draw_parallelogram(ax, px, 83.4, 29.0, 10.9, skew=2.2, facecolor=bg, edgecolor=ed, lw=1.9)
        cx_p = px + 14.5
        ax.text(
            cx_p,
            91.5,
            title,
            ha="center",
            va="center",
            color=tc,
            fontsize=10.8,
            fontweight="bold",
            fontfamily=FONT_FAMILY,
            zorder=5,
        )
        ax.text(
            cx_p,
            86.8,
            "\n".join(lines),
            ha="center",
            va="center",
            color=TEXT_DARK,
            fontsize=9.1,
            fontfamily=FONT_FAMILY,
            linespacing=1.26,
            zorder=5,
        )

    draw_polyline(ax, [(18.4, 83.4), (18.4, 80.1), (81.6, 80.1), (81.6, 83.4)])
    draw_arrow(ax, 50.0, 83.4, 50.0, 77.6)

    # Step 2 (sharp slate rect)
    draw_process_box(
        ax,
        x=2.6,
        y=66.2,
        w=94.8,
        h=11.4,
        title="2. Pemuatan File Model & Transformasi Pipeline 11 Fitur → 25 Kolom Pasca-OHE",
        lines=[
            "• Muat preprocessor.pkl, rf_final.pkl (τ = 0,45), xgb_final.pkl (τ = 0,55), & final_thresholds.json",
            "• Ekstraksi 11 atribut prediktor, imputasi Wilayah → 'Unknown', & encoding 25 kolom (tanpa Proxy Label baru)",
        ],
        facecolor=SLATE_FILL,
        edgecolor=SLATE_EDGE,
        title_color=SLATE_TITLE,
        title_size=11.4,
        body_size=9.3,
        title_y_frac=0.77,
        body_y_frac=0.33,
        line_spacing=1.42,
    )
    draw_arrow(ax, 50.0, 66.2, 50.0, 63.8)

    # Group 3 green dashed sharp container
    draw_group_container(
        ax,
        x=2.6,
        y=47.0,
        w=94.8,
        h=15.4,
        header_text="3. Inferensi Prediktif & Penjelasan Explainable AI (Paralel)",
        header_w=54.0,
        header_h=2.8,
        fill=DASH_GREEN_FILL,
        edge=DASH_GREEN_EDGE,
        header_fill=HEADER_GREEN_FILL,
        header_edge=GREEN_EDGE,
        header_color=GREEN_TITLE,
        fontsize=11.0,
    )
    draw_polyline(ax, [(50.0, 61.0), (50.0, 59.5)])
    draw_polyline(ax, [(26.3, 59.5), (73.7, 59.5)])
    draw_arrow(ax, 26.3, 59.5, 26.3, 58.0)
    draw_arrow(ax, 73.7, 59.5, 73.7, 58.0)

    draw_process_box(
        ax,
        x=4.2,
        y=48.4,
        w=44.2,
        h=9.6,
        title="3a. Probabilitas & Klasifikasi Threshold",
        lines=[
            "P(Risiko_Turun) | RF 0,45 / XGB 0,55",
            "Aturan Deterministik: Tidak Aktif jika Hadir 2025 = 0",
        ],
        facecolor=BLUE_FILL,
        edgecolor=BLUE_EDGE,
        title_color=BLUE_TITLE,
        title_size=10.6,
        body_size=9.1,
        body_align="center",
        title_y_frac=0.76,
        body_y_frac=0.33,
        line_spacing=1.35,
    )
    draw_process_box(
        ax,
        x=51.6,
        y=48.4,
        w=44.2,
        h=9.6,
        title="3b. Komputasi TreeSHAP Lokal",
        lines=[
            "TreeExplainer Kontribusi Fitur (+/−) Individu",
            "Visualisasi Waterfall Plot & Faktor Pastoral",
        ],
        facecolor=PURPLE_FILL,
        edgecolor=PURPLE_EDGE,
        title_color=PURPLE_TITLE,
        title_size=10.6,
        body_size=9.1,
        body_align="center",
        title_y_frac=0.76,
        body_y_frac=0.33,
        line_spacing=1.35,
    )

    # Merge into Step 4
    draw_polyline(ax, [(26.3, 48.4), (26.3, 45.2), (73.7, 45.2), (73.7, 48.4)])
    draw_arrow(ax, 50.0, 45.2, 50.0, 43.2)

    # Step 4 (sharp slate rect)
    draw_process_box(
        ax,
        x=2.6,
        y=32.4,
        w=94.8,
        h=10.8,
        title="4. Visualisasi Web Dashboard (FastAPI + React/Vite)",
        lines=[
            "• Ringkasan KPI (/overview) | Daftar Prioritas & Filter Wilayah (/priority)",
            "• Detail Jemaat, Tren 21 Bulan & SHAP Lokal (/member) | Perbandingan Model & Simulasi (/models)",
        ],
        facecolor=SLATE_FILL,
        edgecolor=SLATE_EDGE,
        title_color=SLATE_TITLE,
        title_size=11.4,
        body_size=9.3,
        body_align="center",
        title_y_frac=0.77,
        body_y_frac=0.33,
        line_spacing=1.40,
    )
    draw_arrow(ax, 50.0, 32.4, 50.0, 29.8)

    # Step 5: Decision Diamond
    draw_diamond(ax, 50.0, 24.4, 39.0, 10.8, facecolor=AMBER_FILL, edgecolor=AMBER_EDGE, lw=2.0)
    ax.text(
        50.0,
        24.4,
        "5. Tindak Lanjut\nPastoral TPW?",
        ha="center",
        va="center",
        color=AMBER_TITLE,
        fontsize=10.8,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        linespacing=1.26,
        zorder=5,
    )

    # Ya branch
    draw_polyline(ax, [(30.5, 24.4), (27.4, 24.4), (27.4, 18.0)], arrow_end=True)
    draw_badge(
        ax,
        21.6,
        21.4,
        4.2,
        2.3,
        "Ya",
        facecolor=GREEN_FILL,
        edgecolor=GREEN_EDGE,
        textcolor=GREEN_TITLE,
        fontsize=9.2,
    )

    draw_parallelogram(ax, 4.4, 9.6, 46.0, 8.4, skew=2.4, facecolor=GREEN_FILL, edgecolor=GREEN_EDGE, lw=2.0)
    ax.text(
        27.4,
        15.6,
        "Sinkronisasi Google Sheets TPW",
        ha="center",
        va="center",
        color=GREEN_TITLE,
        fontsize=10.6,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        zorder=5,
    )
    ax.text(
        27.4,
        12.1,
        "Catat Kunjungan / Unduh Template (.xlsx)",
        ha="center",
        va="center",
        color=TEXT_DARK,
        fontsize=9.2,
        fontfamily=FONT_FAMILY,
        zorder=5,
    )

    # Tidak branch
    draw_polyline(ax, [(69.5, 24.4), (76.4, 24.4), (76.4, 7.6), (57.4, 7.6), (57.4, 6.2)], arrow_end=True)
    draw_badge(
        ax,
        76.4,
        16.8,
        7.6,
        2.3,
        "Tidak",
        facecolor=AMBER_FILL,
        edgecolor=AMBER_EDGE,
        textcolor=AMBER_TITLE,
        fontsize=9.2,
    )

    # Ya output -> Terminator
    draw_polyline(ax, [(27.4, 9.6), (27.4, 7.6), (42.6, 7.6), (42.6, 6.2)], arrow_end=True)

    draw_terminator(ax, 50.0, 3.6, 56.0, 5.2, "Selesai: Rekomendasi Siap Digunakan", fontsize=13.2)
    save_exact_png(fig, out_path, w_px, h_px)


# =============================================================================
# 4. IEEE PAPER FIG. 1 (ENGLISH) — 2970 x 2083 px
# =============================================================================
def build_paper_fig1(out_path: Path) -> None:
    """Generate IEEE Paper Fig. 1 with sharp 90-degree corners on all 8 blocks."""
    w_px, h_px = 2970, 2083
    fig, ax = create_canvas(w_px, h_px, xlim=(0, 100), ylim=(0, 70))

    # Top row: 1a, 1b, 1c (sharp rectangles)
    top_boxes = [
        (2.4, "1a. Sunday Worship", ["QR Logs (2024–Jul 2026)", "935 Unique Adults"]),
        (34.8, "1b. Commissions", ["PW & Usindah Logs", "(2024–Jul 2026)"]),
        (67.2, "1c. Sunday School", ["Levenshtein > 90%", "Household Linkage"]),
    ]
    for bx, title, lines in top_boxes:
        draw_process_box(
            ax,
            x=bx,
            y=57.2,
            w=30.4,
            h=10.2,
            title=title,
            lines=lines,
            facecolor=BLUE_FILL,
            edgecolor=INDIGO_EDGE,
            title_color=INDIGO_TITLE,
            title_size=12.6,
            body_size=10.6,
            body_align="center",
            title_y_frac=0.74,
            body_y_frac=0.31,
            line_spacing=1.32,
        )
        draw_arrow(ax, bx + 15.2, 57.2, bx + 15.2, 54.0, lw=2.2)

    # Row 2: Temporal Split & 11-Feature Engineering (sharp purple rect)
    draw_process_box(
        ax,
        x=2.4,
        y=40.3,
        w=95.2,
        h=13.7,
        title="2. Temporal Split & 11-Feature Engineering (Leakage-Free)",
        lines=[
            "Predictors X (10 Nov 2024 – 31 Dec 2025): Demographics (2), Longitudinal Worship (6), Commission & Family (3)",
            "Proxy Target Y (1 Jan – 19 Jul 2026, 29 wks): At-Risk (1) if Rate2026 < 0.5 × Rate2025 AND Commission2026 = 0",
            "Class Distribution: 753 Safe (80.53%) vs. 182 At-Risk (19.47%) — Written GKB Confirmation (9 Dec 2026)",
        ],
        facecolor=PURPLE_FILL,
        edgecolor=PURPLE_EDGE,
        title_color=PURPLE_TITLE,
        title_size=12.8,
        body_size=10.2,
        body_align="center",
        title_y_frac=0.81,
        body_y_frac=0.36,
        line_spacing=1.35,
    )
    draw_arrow(ax, 50.0, 40.3, 50.0, 37.2, lw=2.2)

    # Row 3: OHE & Split & Audits (sharp slate rect)
    draw_process_box(
        ax,
        x=2.4,
        y=27.0,
        w=95.2,
        h=10.2,
        title="3. One-Hot Encoding (25 Features), Stratified 80:20 Split (seed = 42) & Validation Audits",
        lines=[
            "Train: 748 (5-Fold CV + OOF Tuning) | Frozen Test: 187 | 5-Strategy Imbalance Comparison & Active Cohort Audit (N = 808)",
        ],
        facecolor=SLATE_FILL,
        edgecolor=SLATE_EDGE,
        title_color=SLATE_TITLE,
        title_size=12.4,
        body_size=10.2,
        body_align="center",
        title_y_frac=0.73,
        body_y_frac=0.29,
    )
    draw_arrow(ax, 25.5, 27.0, 25.5, 23.9, lw=2.2)
    draw_arrow(ax, 74.5, 27.0, 74.5, 23.9, lw=2.2)

    # Row 4: 4a RF & 4b XGBoost (sharp rects)
    draw_process_box(
        ax,
        x=2.4,
        y=13.4,
        w=46.2,
        h=10.5,
        title="4a. Random Forest (Candidate 1)",
        lines=[
            "class_weight='balanced' | OOF τ = 0.45",
            "Test: Rec 83.33% | F1 60.61% | AUC 0.8756",
        ],
        facecolor=BLUE_FILL,
        edgecolor=BLUE_EDGE,
        title_color=BLUE_TITLE,
        title_size=12.4,
        body_size=10.3,
        body_align="center",
        title_y_frac=0.75,
        body_y_frac=0.31,
        line_spacing=1.34,
    )
    draw_process_box(
        ax,
        x=51.4,
        y=13.4,
        w=46.2,
        h=10.5,
        title="4b. XGBoost (Candidate 2)",
        lines=[
            "scale_pos_weight = 4.123 | OOF τ = 0.55",
            "Test: Rec 86.11% | F1 60.19% | AUC 0.8717",
        ],
        facecolor=PURPLE_FILL,
        edgecolor=PURPLE_EDGE,
        title_color=PURPLE_TITLE,
        title_size=12.4,
        body_size=10.3,
        body_align="center",
        title_y_frac=0.75,
        body_y_frac=0.31,
        line_spacing=1.34,
    )
    draw_arrow(ax, 25.5, 13.4, 25.5, 10.3, lw=2.2)
    draw_arrow(ax, 74.5, 13.4, 74.5, 10.3, lw=2.2)

    # Row 5: TreeSHAP & Web Dashboard (sharp green rect)
    draw_process_box(
        ax,
        x=2.4,
        y=1.0,
        w=95.2,
        h=9.3,
        title="5. TreeSHAP Explainability & Operational Web Dashboard (FastAPI + React/Vite)",
        lines=[
            "Global & Local SHAP Waterfall | TPW Google Sheets Sync & .xlsx Export | /admin Retrain & Rollback | 11-Input Simulator",
        ],
        facecolor=GREEN_FILL,
        edgecolor=GREEN_EDGE,
        title_color=GREEN_TITLE,
        title_size=12.4,
        body_size=10.2,
        body_align="center",
        title_y_frac=0.72,
        body_y_frac=0.28,
    )
    save_exact_png(fig, out_path, w_px, h_px)


# =============================================================================
# 5. PROTOTYPE USE CASE DIAGRAM (SHARP SYSTEM BOUNDARY & EXTERNAL BOX) — 3493 x 2203 px
# =============================================================================
def draw_stick_actor(
    ax: plt.Axes,
    cx: float,
    top_y: float,
    color: str,
    title: str,
    subtitle: str,
) -> None:
    """Draw a clean UML stick-figure actor with two-line label beneath."""
    head_r = 2.0
    head_cy = top_y - head_r
    head = patches.Circle((cx, head_cy), head_r, facecolor="white", edgecolor=color, linewidth=2.0, zorder=5)
    ax.add_patch(head)
    neck_y = head_cy - head_r
    hip_y = neck_y - 5.6
    arm_y = neck_y - 1.8
    foot_y = hip_y - 4.8
    ax.plot([cx, cx], [neck_y, hip_y], color=color, lw=2.0, zorder=5)
    ax.plot([cx - 2.6, cx + 2.6], [arm_y, arm_y], color=color, lw=2.0, zorder=5)
    ax.plot([cx, cx - 2.4], [hip_y, foot_y], color=color, lw=2.0, zorder=5)
    ax.plot([cx, cx + 2.4], [hip_y, foot_y], color=color, lw=2.0, zorder=5)
    ax.text(
        cx,
        foot_y - 2.2,
        title,
        ha="center",
        va="top",
        color="#0F172A",
        fontsize=10.6,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        zorder=5,
    )
    ax.text(
        cx,
        foot_y - 4.7,
        subtitle,
        ha="center",
        va="top",
        color=TEXT_MUTED,
        fontsize=9.2,
        fontfamily=FONT_FAMILY,
        zorder=5,
    )


def draw_use_case_oval(
    ax: plt.Axes,
    cx: float,
    cy: float,
    w: float,
    h: float,
    title: str,
    subtitle: str,
    facecolor: str,
    edgecolor: str,
) -> None:
    """Draw a UML Use Case ellipse with title and optional route subtitle."""
    oval = patches.Ellipse(
        (cx, cy),
        w,
        h,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=2.0,
        zorder=4,
    )
    ax.add_patch(oval)
    if subtitle:
        ax.text(
            cx,
            cy + 0.9,
            title,
            ha="center",
            va="center",
            color="#0F172A",
            fontsize=10.3,
            fontweight="bold",
            fontfamily=FONT_FAMILY,
            zorder=5,
        )
        ax.text(
            cx,
            cy - 1.25,
            subtitle,
            ha="center",
            va="center",
            color=TEXT_MUTED,
            fontsize=8.6,
            fontfamily=FONT_FAMILY,
            zorder=5,
        )
    else:
        ax.text(
            cx,
            cy,
            title,
            ha="center",
            va="center",
            color="#0F172A",
            fontsize=10.1,
            fontweight="bold",
            fontfamily=FONT_FAMILY,
            linespacing=1.22,
            zorder=5,
        )


def build_proto_use_case(out_path: Path) -> None:
    """Generate Prototype Use Case Diagram with sharp 90° rectangular boundaries."""
    w_px, h_px = 3493, 2203
    fig, ax = create_canvas(w_px, h_px, xlim=(0, 120), ylim=(0, 76))

    # System Boundary — strict 90-degree sharp rectangle
    sb_x, sb_y, sb_w, sb_h = 23.6, 3.2, 72.2, 69.6
    draw_rect(ax, sb_x, sb_y, sb_w, sb_h, facecolor="white", edgecolor="#1E1B4B", lw=2.3, zorder=1)
    # Header divider line
    ax.plot([sb_x, sb_x + sb_w], [sb_y + sb_h - 5.2, sb_y + sb_h - 5.2], color="#CBD5E1", lw=1.4, zorder=2)
    ax.text(
        sb_x + sb_w / 2.0,
        sb_y + sb_h - 2.6,
        "Dashboard Peringatan Dini Keaktifan Jemaat GKB (Aplikasi Web)",
        ha="center",
        va="center",
        color="#0F172A",
        fontsize=12.6,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        zorder=3,
    )

    # Actors
    draw_stick_actor(ax, 11.2, 60.4, "#334155", "Majelis Jemaat", "(Pendeta & TPW)")
    draw_stick_actor(ax, 11.2, 24.4, "#1E40AF", "Administrator GKB", "(Pengelola Data)")

    # Generalization arrow from Admin to Majelis (hollow triangle head, clean gap below subtitle)
    ax.annotate(
        "",
        xy=(11.2, 38.0),
        xytext=(11.2, 25.6),
        arrowprops={
            "arrowstyle": "-|>,head_length=0.85,head_width=0.52",
            "color": "#334155",
            "lw": 1.8,
            "fc": "white",
            "shrinkA": 0,
            "shrinkB": 0,
        },
        zorder=5,
    )

    # Main 6 Majelis use cases (purple) + 1 Admin use case (blue)
    uc_x = 47.2
    uc_w, uc_h = 35.6, 6.2
    majelis_ucs = [
        (62.2, "Autentikasi & Kelola Sesi", "(/login — Token Sesi)"),
        (54.2, "Melihat Ringkasan Eksekutif", "(/overview — KPI & Sebaran Wilayah)"),
        (46.2, "Mengelola Prioritas Follow-Up", "(/priority — Filter, Status & Ekspor)"),
        (38.2, "Analisis Detail & SHAP Lokal", "(/member — Tren 21 Bulan & Waterfall)"),
        (30.2, "Evaluasi Model & Simulasi 11 Input", "(/models — RF, XGBoost & Prediksi Baru)"),
        (22.2, "Mengakses Buku Panduan Sistem", "(/about — Metodologi & Unduh PDF)"),
    ]
    actor1_anchor = (14.4, 54.2)
    for cy, title, sub in majelis_ucs:
        draw_use_case_oval(ax, uc_x, cy, uc_w, uc_h, title, sub, facecolor=PURPLE_FILL, edgecolor=PURPLE_EDGE)
        ax.plot([actor1_anchor[0], uc_x - uc_w / 2.0], [actor1_anchor[1], cy], color="#334155", lw=1.6, zorder=3)

    # Admin use case
    admin_cy = 10.6
    draw_use_case_oval(
        ax,
        uc_x,
        admin_cy,
        uc_w,
        6.8,
        "Unggah Data & Latih Ulang Model",
        "(/admin — Rolling-Window & Validasi)",
        facecolor=BLUE_FILL,
        edgecolor="#1E40AF",
    )
    ax.plot([14.4, uc_x - uc_w / 2.0], [18.8, admin_cy], color="#1E40AF", lw=1.7, zorder=3)

    # Extended use cases (right column inside system boundary)
    ext_x = 83.2
    ext_w, ext_h = 21.2, 6.2
    draw_use_case_oval(
        ax,
        ext_x,
        46.2,
        ext_w,
        ext_h,
        "Sinkronisasi Status\nKunjungan TPW",
        "",
        facecolor=PURPLE_FILL,
        edgecolor=PURPLE_EDGE,
    )
    draw_use_case_oval(
        ax,
        ext_x,
        admin_cy,
        ext_w,
        6.6,
        "Pemulihan Model\nBaseline (Rollback)",
        "",
        facecolor=BLUE_FILL,
        edgecolor="#1E40AF",
    )

    # <<extend>> dashed arrows (open chevron arrowhead)
    for cy in (46.2, admin_cy):
        ax.annotate(
            "",
            xy=(uc_x + uc_w / 2.0 + 0.2, cy),
            xytext=(ext_x - ext_w / 2.0 - 0.2, cy),
            arrowprops={
                "arrowstyle": "->,head_length=0.7,head_width=0.4",
                "color": TEXT_MUTED,
                "lw": 1.6,
                "ls": "--",
                "shrinkA": 0,
                "shrinkB": 0,
            },
            zorder=5,
        )
        ax.text(
            (uc_x + uc_w / 2.0 + ext_x - ext_w / 2.0) / 2.0,
            cy + 1.5,
            "<<extend>>",
            ha="center",
            va="bottom",
            color=TEXT_MUTED,
            fontsize=8.6,
            fontfamily=FONT_FAMILY,
            zorder=5,
        )

    # External system — strict 90-degree sharp rectangle
    ext_box_x, ext_box_y, ext_box_w, ext_box_h = 99.4, 41.2, 18.2, 10.2
    draw_rect(
        ax,
        ext_box_x,
        ext_box_y,
        ext_box_w,
        ext_box_h,
        facecolor=GREEN_FILL,
        edgecolor=GREEN_EDGE,
        lw=2.0,
        zorder=4,
    )
    ax.text(
        ext_box_x + ext_box_w / 2.0,
        ext_box_y + 7.8,
        "<<external system>>",
        ha="center",
        va="center",
        color=GREEN_TITLE,
        fontsize=8.6,
        fontfamily=FONT_FAMILY,
        zorder=5,
    )
    ax.text(
        ext_box_x + ext_box_w / 2.0,
        ext_box_y + 4.0,
        "Google Sheets\nKunjungan TPW",
        ha="center",
        va="center",
        color="#0F172A",
        fontsize=10.4,
        fontweight="bold",
        fontfamily=FONT_FAMILY,
        linespacing=1.35,
        zorder=5,
    )
    ax.plot([ext_x + ext_w / 2.0, ext_box_x], [46.2, 46.2], color=GREEN_EDGE, lw=1.9, zorder=3)

    save_exact_png(fig, out_path, w_px, h_px)


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for flexible output directories."""
    parser = argparse.ArgumentParser(
        description="Generate 300 DPI sharp-corner flowcharts & Use Case diagrams."
    )
    parser.add_argument(
        "--figures-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "figures",
        help="Output directory for repository figures (default: Code/figures).",
    )
    parser.add_argument(
        "--extra-dir",
        type=Path,
        default=None,
        help="Optional directory to also emit 2-part thesis, IEEE Fig. 1, and Use Case PNGs.",
    )
    return parser.parse_args()


def main() -> None:
    """Run diagram generation pipeline."""
    args = parse_args()
    fig_dir: Path = args.figures_dir
    fig_dir.mkdir(parents=True, exist_ok=True)

    train_single = fig_dir / "flowchart_training_l3_1.png"
    test_single = fig_dir / "flowchart_testing_l4_1.png"
    build_single_training_flowchart(train_single)
    build_single_testing_flowchart(test_single)
    print(f"[OK] {train_single}")
    print(f"[OK] {test_single}")

    if args.extra_dir is not None:
        extra: Path = args.extra_dir
        extra.mkdir(parents=True, exist_ok=True)
        jobs = [
            ("skripsi_l3_part1.png", build_skripsi_l3_part1),
            ("skripsi_l3_part2.png", build_skripsi_l3_part2),
            ("skripsi_l4_part1.png", build_skripsi_l4_part1),
            ("skripsi_l4_part2.png", build_skripsi_l4_part2),
            ("paper_fig1_methodology.png", build_paper_fig1),
            ("proto_use_case.png", build_proto_use_case),
        ]
        for fname, builder in jobs:
            target = extra / fname
            builder(target)
            with Image.open(target) as im:
                print(f"[OK] {target} ({im.size[0]}x{im.size[1]} px, dpi={im.info.get('dpi')})")


if __name__ == "__main__":
    main()
