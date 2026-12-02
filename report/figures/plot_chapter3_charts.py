# -*- coding: utf-8 -*-
"""
plot_chapter3_charts.py
Sinh 02 biểu đồ định lượng chuẩn xuất bản (SVG vector + PNG 300 DPI) cho Chương 3:
  1. fig3_7_stage3_fpr.svg / .png   : Đối chứng FPR tổng & FPR mức ĐỎ Trước (0%) vs Sau (+5%) cho 5/5 mô hình
  2. fig3_8_stage4_fbeta.svg / .png : Đánh đổi Knife FNR vs FPR tổng và FPR mức ĐỎ ở Giai đoạn 4 (F_beta, 5/5 mô hình)

Toàn bộ số liệu được đọc trực tiếp từ các tệp CSV đã kiểm chứng trong workspace.
"""

import os
import csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches


OUT_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_DIR = os.path.dirname(OUT_DIR)
METRICS_DIR = os.path.join(REPORT_DIR, "metrics")
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "svg.fonttype": "path",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.9,
})


def load_stage3_fpr():
    # Đọc mốc 0% tại conf=0.35 từ metrics/stage1_2/benchmark_fpr_negative.csv
    pre = {}
    with open(os.path.join(METRICS_DIR, "stage1_2", "benchmark_fpr_negative.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if abs(float(row["conf_thres"]) - 0.35) < 1e-6:
                m = row["model"].replace(" Refined", "").strip()
                pre[m] = (float(row["fpr_all_pct"]), float(row["fpr_red_pct"]))

    # Đọc bản +5% tại conf=0.35 từ 5 file metrics/stage3/*/stage3_*_fpr_metrics.csv
    s3_files = {
        "YOLOv8s":   os.path.join(METRICS_DIR, "stage3", "stage3_exp1_yolov8s_neg5_100e", "stage3_exp1_yolov8s_neg5_100e_fpr_metrics.csv"),
        "YOLO11s":   os.path.join(METRICS_DIR, "stage3", "stage3_exp2_yolo11s_neg5_100e", "stage3_exp2_yolo11s_neg5_100e_fpr_metrics.csv"),
        "YOLOv9s":   os.path.join(METRICS_DIR, "stage3", "stage3_exp3_yolov9s_neg5_100e", "stage3_exp3_yolov9s_neg5_100e_fpr_metrics.csv"),
        "RT-DETR-L": os.path.join(METRICS_DIR, "stage3", "stage3_exp4_rtdetr_l_neg5_100e", "stage3_exp4_rtdetr_l_neg5_100e_fpr_metrics.csv"),
        "YOLOv10x":  os.path.join(METRICS_DIR, "stage3", "stage3_exp5_yolov10x_neg5_100e", "stage3_exp5_yolov10x_neg5_100e_fpr_metrics.csv"),
    }
    post = {}
    for m, path in s3_files.items():
        with open(path, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if abs(float(row["conf_thres"]) - 0.35) < 1e-6:
                    post[m] = (float(row["fpr_all_pct"]), float(row["fpr_red_pct"]))

    models = ["YOLOv8s", "YOLO11s", "YOLOv9s", "RT-DETR-L", "YOLOv10x"]
    return models, pre, post


def plot_fig3_7():
    models, pre, post = load_stage3_fpr()
    x = np.arange(len(models))
    w = 0.35

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.4), dpi=300)
    fig.patch.set_facecolor("white")

    # Panel A: FPR tổng (%)
    pre_all = [pre[m][0] for m in models]
    post_all = [post[m][0] for m in models]
    b1 = ax1.bar(x - w / 2, pre_all, w, label="Trước (0% ảnh sạch)", color="#94A3B8", edgecolor="#64748B", linewidth=0.8, zorder=3)
    b2 = ax1.bar(x + w / 2, post_all, w, label="Sau (+5% ảnh sạch)", color="#2563EB", edgecolor="#1D4ED8", linewidth=0.8, zorder=3)

    for i in range(len(models)):
        ax1.text(x[i] - w / 2, pre_all[i] + 0.18, f"{pre_all[i]:.2f}%", ha="center", va="bottom", fontsize=8.5, color="#475569", fontweight="bold")
        ax1.text(x[i] + w / 2, post_all[i] + 0.18, f"{post_all[i]:.2f}%", ha="center", va="bottom", fontsize=8.5, color="#1D4ED8", fontweight="bold")
        red_pct = round((1.0 - post_all[i] / pre_all[i]) * 100)
        y_badge = max(pre_all[i], post_all[i]) + 0.82
        ax1.text(
            x[i], y_badge, f"-{red_pct}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold",
            color="#0F766E", bbox=dict(boxstyle="round,pad=0.22", fc="#CCFBF1", ec="#14B8A6", lw=0.8)
        )

    ax1.set_title("(a) Tỷ lệ báo động giả tổng (FPR tổng, %)", fontsize=11.5, fontweight="bold", color="#0F172A", pad=12)
    ax1.set_xticks(x)
    ax1.set_xticklabels(models, fontsize=9.8, fontweight="bold", color="#1E293B")
    ax1.set_ylabel("FPR trên 1.500 ảnh sạch (%)", fontsize=10, color="#334155")
    ax1.set_ylim(0, 11.6)
    ax1.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1", zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper left", ncol=2, frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=8.8)

    # Panel B: FPR mức ĐỎ (%)
    pre_red = [pre[m][1] for m in models]
    post_red = [post[m][1] for m in models]
    ax2.bar(x - w / 2, pre_red, w, label="Trước (0% ảnh sạch)", color="#FCA5A5", edgecolor="#EF4444", linewidth=0.8, zorder=3)
    ax2.bar(x + w / 2, post_red, w, label="Sau (+5% ảnh sạch)", color="#DC2626", edgecolor="#991B1B", linewidth=0.8, zorder=3)
    ax2.axhline(1.0, color="#0F766E", linestyle="--", linewidth=1.3, zorder=2, label="Mốc tham chiếu FPR ĐỎ = 1,0%")

    for i in range(len(models)):
        ax2.text(x[i] - w / 2, pre_red[i] + 0.04, f"{pre_red[i]:.2f}%", ha="center", va="bottom", fontsize=8.5, color="#991B1B", fontweight="bold")
        ax2.text(x[i] + w / 2, post_red[i] + 0.04, f"{post_red[i]:.2f}%", ha="center", va="bottom", fontsize=8.5, color="#991B1B", fontweight="bold",
                 bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.85))
        red_pct = round((1.0 - post_red[i] / pre_red[i]) * 100)
        y_badge = max(pre_red[i], post_red[i]) + 0.20
        ax2.text(
            x[i], y_badge, f"-{red_pct}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold",
            color="#991B1B", bbox=dict(boxstyle="round,pad=0.22", fc="#FEE2E2", ec="#F87171", lw=0.8)
        )

    ax2.set_title("(b) Tỷ lệ báo động giả mức ĐỎ – Súng/Dao (FPR ĐỎ, %)", fontsize=11.5, fontweight="bold", color="#0F172A", pad=12)
    ax2.set_xticks(x)
    ax2.set_xticklabels(models, fontsize=9.8, fontweight="bold", color="#1E293B")
    ax2.set_ylabel("FPR mức ĐỎ trên 1.500 ảnh sạch (%)", fontsize=10, color="#334155")
    ax2.set_ylim(0, 2.38)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1", zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=8.8)

    fig.suptitle(
        "Giai đoạn 3: Hiệu quả bổ sung +5% ảnh sạch lên tỷ lệ báo động giả tại ngưỡng conf = 0,35 (5/5 mô hình)",
        fontsize=12.5, fontweight="bold", color="#0F172A", y=0.98
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])

    for ext in ("svg", "png"):
        out = os.path.join(OUT_DIR, f"fig3_7_stage3_fpr.{ext}")
        fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Saved fig3_7_stage3_fpr.svg & .png")


def load_stage4():
    data = {}
    with open(os.path.join(METRICS_DIR, "stage4", "stage4_threshold_eval_test.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f):
            m = row["model"].replace(" +5%", "").strip()
            meth = row["method"]
            if meth in ("Baseline_0.35", "PP1a_Fbeta_F2_F1", "PP1b_Fbeta_F2_F05"):
                data.setdefault(m, {})[meth] = {
                    "knife_fnr": float(row["knife_fnr_pct"]),
                    "fpr_all": float(row["fpr_all_pct"]),
                    "fpr_red": float(row["fpr_red_pct"]),
                    "prec100": float(row["prec_1_to_100_pct"]),
                }
    models = ["YOLOv8s", "YOLO11s", "YOLOv9s", "RT-DETR-L", "YOLOv10x"]
    return models, data


def plot_fig3_8():
    models, data = load_stage4()
    colors = {
        "YOLOv8s":   "#64748B",
        "YOLO11s":   "#0D9488",
        "YOLOv9s":   "#D97706",
        "RT-DETR-L": "#DC2626",
        "YOLOv10x":  "#2563EB",
    }

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.7), dpi=300)
    fig.patch.set_facecolor("white")

    # Panel A: Trade-off Trajectory (FPR tổng vs Knife FNR)
    # Vẽ vùng lý tưởng ở góc trái dưới
    ax1.axvspan(1.5, 3.0, ymin=0.0, ymax=0.35, color="#F0FDF4", alpha=0.85, zorder=0)
    ax1.text(1.58, 10.6, "Vùng đánh đổi tối ưu\n(FNR Dao thấp & FPR thấp)", fontsize=8.3, color="#15803D", fontweight="bold", style="italic")

    label_offsets = {
        "RT-DETR-L": (0.14, 0.45),
        "YOLOv10x":  (0.10, 0.72),
        "YOLO11s":   (0.10, -1.35),
        "YOLOv9s":   (-0.52, -1.65),
        "YOLOv8s":   (-0.18, 0.90),
    }

    for m in models:
        c = colors[m]
        b = data[m]["Baseline_0.35"]
        p1a = data[m]["PP1a_Fbeta_F2_F1"]
        p1b = data[m]["PP1b_Fbeta_F2_F05"]

        # Mũi tên từ Baseline -> PP1a và Baseline -> PP1b
        ax1.annotate("", xy=(p1a["fpr_all"], p1a["knife_fnr"]), xytext=(b["fpr_all"], b["knife_fnr"]),
                     arrowprops=dict(arrowstyle="->", color=c, lw=1.4, alpha=0.75), zorder=2)
        ax1.annotate("", xy=(p1b["fpr_all"], p1b["knife_fnr"]), xytext=(b["fpr_all"], b["knife_fnr"]),
                     arrowprops=dict(arrowstyle="->", color=c, lw=1.4, ls="--", alpha=0.75), zorder=2)

        ax1.scatter(b["fpr_all"], b["knife_fnr"], s=70, facecolors="white", edgecolors=c, linewidths=2.0, marker="o", zorder=4)
        ax1.scatter(p1a["fpr_all"], p1a["knife_fnr"], s=85, color=c, marker="^", zorder=5)
        ax1.scatter(p1b["fpr_all"], p1b["knife_fnr"], s=75, color=c, marker="s", zorder=5)

        dx, dy = label_offsets[m]
        anchor = p1b if m in ("RT-DETR-L", "YOLOv10x") else b
        if m == "RT-DETR-L":
            ax1.text(2.15, 15.1, "RT-DETR-L\n(PP1a: 12,4% / 2,7%)\n(PP1b: 12,4% / 1,9%)",
                     fontsize=8.2, fontweight="bold", color=c,
                     bbox=dict(boxstyle="round,pad=0.24", fc="#FEF2F2", ec="#FCA5A5", lw=0.8))
        elif m == "YOLOv10x":
            ax1.text(p1b["fpr_all"] - 0.15, p1b["knife_fnr"] + 0.95, "YOLOv10x\n(PP1b: 24,3% / 2,1%)",
                     fontsize=8.2, fontweight="bold", color=c, ha="left")
        elif m == "YOLO11s":
            ax1.text(p1a["fpr_all"] - 0.05, p1a["knife_fnr"] - 1.95, "YOLO11s\n(PP1a: 20,7%)",
                     fontsize=8.2, fontweight="bold", color=c, ha="center")
        elif m == "YOLOv9s":
            ax1.text(p1b["fpr_all"] - 0.55, p1b["knife_fnr"] - 1.45, "YOLOv9s",
                     fontsize=8.3, fontweight="bold", color=c)
        elif m == "YOLOv8s":
            ax1.text(b["fpr_all"] + 0.05, b["knife_fnr"] + 0.55, "YOLOv8s",
                     fontsize=8.3, fontweight="bold", color=c)

    # Legend cho marker hình dáng
    h_base = plt.Line2D([0], [0], marker="o", color="#334155", markerfacecolor="white", markeredgewidth=1.8, markersize=7, lw=0, label="Ngưỡng cố định 0,35")
    h_1a = plt.Line2D([0], [0], marker="^", color="#334155", markersize=8, lw=1.2, label="PP1a (F2 ĐỎ / F1 VÀNG)")
    h_1b = plt.Line2D([0], [0], marker="s", color="#334155", markersize=7.5, lw=1.2, ls="--", label="PP1b (F2 ĐỎ / F0.5 VÀNG)")
    ax1.legend(handles=[h_base, h_1a, h_1b], loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.4)

    ax1.set_title("(a) Đánh đổi Tỷ lệ bỏ sót Dao (Knife FNR) vs FPR tổng", fontsize=11.3, fontweight="bold", color="#0F172A", pad=12)
    ax1.set_xlabel("FPR tổng trên 1.500 ảnh sạch (%) — càng thấp càng tốt", fontsize=9.8, color="#334155")
    ax1.set_ylabel("Tỷ lệ bỏ sót Dao trên Test – Knife FNR (%) — càng thấp càng tốt", fontsize=9.8, color="#334155")
    ax1.set_xlim(1.5, 5.65)
    ax1.set_ylim(9.8, 28.8)
    ax1.grid(True, linestyle="--", alpha=0.45, color="#CBD5E1", zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: FPR mức ĐỎ (0.35 vs F2) giải thích lý do chỉ bật F_beta cho NMS-free
    x = np.arange(len(models))
    w = 0.35
    red_base = [data[m]["Baseline_0.35"]["fpr_red"] for m in models]
    red_f2 = [data[m]["PP1a_Fbeta_F2_F1"]["fpr_red"] for m in models]

    bar_colors_f2 = ["#F59E0B" if m in ("YOLOv8s", "YOLO11s", "YOLOv9s") else "#16A34A" for m in models]
    ax2.bar(x - w / 2, red_base, w, label="Ngưỡng cố định 0,35", color="#94A3B8", edgecolor="#64748B", lw=0.8, zorder=3)
    ax2.bar(x + w / 2, red_f2, w, color=bar_colors_f2, edgecolor="#334155", lw=0.8, zorder=3)
    ax2.axhline(1.0, color="#DC2626", linestyle="--", linewidth=1.4, zorder=2, label="Giới hạn an toàn FPR ĐỎ = 1,0%")

    for i, m in enumerate(models):
        ax2.text(x[i] - w / 2, red_base[i] + 0.05, f"{red_base[i]:.2f}%", ha="center", va="bottom", fontsize=8.4, color="#475569", fontweight="bold",
                 bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.85))
        txt_col = "#B45309" if red_f2[i] >= 1.0 else "#15803D"
        ax2.text(x[i] + w / 2, red_f2[i] + 0.05, f"{red_f2[i]:.2f}%", ha="center", va="bottom", fontsize=8.4, color=txt_col, fontweight="bold")

    p_warn = mpatches.Patch(facecolor="#F59E0B", edgecolor="#334155", label="F2 trên YOLO có NMS (vượt 1% → giữ 0,35)")
    p_ok = mpatches.Patch(facecolor="#16A34A", edgecolor="#334155", label="F2 trên mô hình không NMS (< 1% → bật Fβ)")
    p_b = mpatches.Patch(facecolor="#94A3B8", edgecolor="#64748B", label="Ngưỡng cố định 0,35")
    l_lim = plt.Line2D([0], [0], color="#DC2626", ls="--", lw=1.4, label="Giới hạn an toàn FPR ĐỎ = 1,0%")
    ax2.legend(handles=[p_b, p_warn, p_ok, l_lim], loc="upper right", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.1)

    ax2.set_title("(b) Biến động FPR mức ĐỎ khi áp dụng F2 theo họ kiến trúc", fontsize=11.3, fontweight="bold", color="#0F172A", pad=12)
    ax2.set_xticks(x)
    ax2.set_xticklabels(models, fontsize=9.6, fontweight="bold", color="#1E293B")
    ax2.set_ylabel("FPR mức ĐỎ trên 1.500 ảnh sạch (%)", fontsize=9.8, color="#334155")
    ax2.set_ylim(0, 2.75)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1", zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle(
        "Giai đoạn 4: Đánh giá hiệu chuẩn ngưỡng Fβ theo rủi ro trên tập Test độc lập (5/5 mô hình +5%)",
        fontsize=12.5, fontweight="bold", color="#0F172A", y=0.98
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])

    for ext in ("svg", "png"):
        out = os.path.join(OUT_DIR, f"fig3_8_stage4_fbeta.{ext}")
        fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Saved fig3_8_stage4_fbeta.svg & .png")


if __name__ == "__main__":
    plot_fig3_7()
    plot_fig3_8()
