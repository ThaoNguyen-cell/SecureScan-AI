# -*- coding: utf-8 -*-
"""
Vẽ Biểu đồ Gantt 14 tuần cho Chương 1 báo cáo CT250H (SecureScan-AI).
Xuất đồng thời:
  - fig1_1_gantt_14w.svg (Vector sắc nét, chuyển chữ sang path chống lỗi font trên mọi máy Word)
  - fig1_1_gantt_14w.png (300 DPI để xem trước trực tiếp)
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

# Cấu hình font hỗ trợ tiếng Việt sắc nét và xuất SVG chuẩn vector
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans", "Segoe UI"]
plt.rcParams["svg.fonttype"] = "path"
plt.rcParams["axes.edgecolor"] = "#CBD5E1"
plt.rcParams["axes.linewidth"] = 0.8

COLORS = {
    "DATA": "#2563EB",  # Khảo sát & Dữ liệu
    "AI":   "#0D9488",  # Lõi AI & Thực nghiệm
    "APP":  "#D97706",  # Ứng dụng SecureScan-AI
    "QA":   "#475569",  # Kiểm thử & Báo cáo
}

# (Mã + tên ngắn, tuần bắt đầu [1-based], tuần kết thúc [inclusive], nhóm công việc, thành viên thực hiện)
TASKS = [
    ("T1. Khảo sát & lập kế hoạch",            1,  2, "DATA", "Trân, Quý, Nguyên"),
    ("T2. Chuẩn hóa dữ liệu Sixray-4",         3,  4, "DATA", "Trân, Quý"),
    ("T3. Huấn luyện đợt đầu (v8/v11/v9)",     3,  5, "AI",   "Quý, Trân"),
    ("T4. Đặc tả SRS & thiết kế UML",          4,  5, "APP",  "Nguyên, Trân"),
    ("T5. Lập trình ứng dụng SecureScan-AI",   6,  8, "APP",  "Nguyên, Quý"),
    ("T6. Pilot Probe & tinh chỉnh 5 mô hình", 6,  9, "AI",   "Quý, Trân"),
    ("T7. Đánh giá Test & độ trễ batch=1",     9, 10, "AI",   "Quý, Nguyên"),
    ("T8. Tích hợp 5 mô hình vào ứng dụng",   10, 10, "APP",  "Nguyên, Quý"),
    ("T9. Ảnh sạch SIXray & Giai đoạn 3",     11, 11, "AI",   "Trân, Quý"),
    ("T10. Hiệu chuẩn ngưỡng (Giai đoạn 4)",  12, 12, "AI",   "Quý, Trân"),
    ("T11. Hoàn thiện App & kiểm thử",        12, 13, "QA",   "Nguyên, Trân, Quý"),
    ("T12. Báo cáo cuối kỳ & chuẩn bị demo",  13, 14, "QA",   "Trân, Quý, Nguyên"),
]

def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    fig, ax = plt.subplots(figsize=(11.5, 5.8), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    y_positions = list(range(len(TASKS)))

    # Nền xen kẽ nhẹ theo hàng để dễ dóng mắt
    for y in y_positions:
        if y % 2 == 1:
            ax.axhspan(y - 0.45, y + 0.45, color="#F8FAFC", zorder=0)

    # Vẽ các thanh Gantt
    for idx, (label, start_w, end_w, lead, members) in enumerate(TASKS):
        duration = (end_w - start_w) + 1
        color = COLORS[lead]
        ax.barh(
            idx,
            duration - 0.12,
            left=start_w + 0.06,
            height=0.56,
            color=color,
            edgecolor="none",
            alpha=0.92,
            zorder=3,
        )
        # Ghi tên thành viên bên phải thanh (trừ thanh sát tuần 14 thì ghi bên trái để không tràn lề)
        bar_end = start_w + duration
        if end_w >= 13:
            ax.text(
                start_w - 0.12,
                idx,
                members,
                va="center",
                ha="right",
                fontsize=8.5,
                color="#334155",
                fontweight="medium",
                zorder=4,
            )
        else:
            ax.text(
                bar_end + 0.12,
                idx,
                members,
                va="center",
                ha="left",
                fontsize=8.5,
                color="#334155",
                fontweight="medium",
                zorder=4,
            )

    # Trục Y (T1 trên cùng -> T12 dưới cùng)
    ax.set_yticks(y_positions)
    ax.set_yticklabels([t[0] for t in TASKS], fontsize=9.5, color="#0F172A")
    ax.invert_yaxis()

    # Trục X (Tuần 1 -> Tuần 14)
    ax.set_xlim(0.8, 15.6)
    ax.set_xticks([w + 0.5 for w in range(1, 15)])
    ax.set_xticklabels([f"T{w}" for w in range(1, 15)], fontsize=9, color="#334155")
    ax.set_xlabel("Thời gian thực hiện theo tuần (Học phần CT250H – 14 tuần)", fontsize=10, fontweight="bold", color="#1E293B", labelpad=8)

    # Lưới dọc chia ranh giới từng tuần
    for w in range(1, 16):
        ax.axvline(w, color="#E2E8F0", linestyle="--", linewidth=0.8, zorder=1)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=6)
    ax.tick_params(axis="x", length=3, color="#94A3B8")

    # Tiêu đề và Chú thích
    ax.set_title(
        "Biểu đồ Gantt kế hoạch thực hiện dự án SecureScan-AI (14 tuần)",
        fontsize=12.5,
        fontweight="bold",
        color="#0F172A",
        pad=26,
    )

    legend_handles = [
        mpatches.Patch(color=COLORS["DATA"], label="Khảo sát & Dữ liệu"),
        mpatches.Patch(color=COLORS["AI"],   label="Lõi AI & Thực nghiệm"),
        mpatches.Patch(color=COLORS["APP"],  label="Ứng dụng SecureScan-AI"),
        mpatches.Patch(color=COLORS["QA"],   label="Kiểm thử & Báo cáo"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.09),
        ncol=4,
        frameon=False,
        fontsize=8.8,
        columnspacing=1.5,
        handletextpad=0.5,
    )

    plt.tight_layout()
    svg_path = os.path.join(out_dir, "fig1_1_gantt_14w.svg")
    png_path = os.path.join(out_dir, "fig1_1_gantt_14w.png")
    fig.savefig(svg_path, format="svg", bbox_inches="tight")
    fig.savefig(png_path, format="png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved SVG: {svg_path} ({os.path.getsize(svg_path)/1024:.1f} KB)")
    print(f"Saved PNG: {png_path} ({os.path.getsize(png_path)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
