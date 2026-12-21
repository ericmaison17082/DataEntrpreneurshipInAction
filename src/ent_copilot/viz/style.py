"""Bảng màu & nhãn song ngữ dùng chung cho mọi biểu đồ (khớp template slide.pptx)."""
import matplotlib.pyplot as plt

BLUE, DARK, CREAM, RED = "#84A9C9", "#3D3832", "#F8F6EE", "#C0504D"
LIGHT = "#C9DAE8"


def apply_style() -> None:
    plt.rcParams.update({
        "figure.dpi": 100, "savefig.dpi": 300, "font.size": 10, "axes.edgecolor": DARK,
        "axes.labelcolor": DARK, "xtick.color": DARK, "ytick.color": DARK, "axes.titleweight": "bold",
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25,
        "figure.facecolor": "white", "savefig.facecolor": "white",
    })
