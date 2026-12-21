"""Kiểm tra nhanh môi trường máy trước khi chạy dự án.  Chạy: python scripts/check_env.py"""
import importlib, platform, sys, urllib.request

print(f"Python {sys.version.split()[0]} | {platform.system()} {platform.release()}")
for mod in ["numpy", "pandas", "yaml", "requests", "sklearn", "lightgbm", "matplotlib", "cv2",
            "streamlit", "pptx", "torch", "timm", "pytorch_grad_cam"]:
    try:
        m = importlib.import_module(mod)
        print(f"  [OK] {mod} {getattr(m, '__version__', '')}")
    except Exception:
        print(f"  [--] {mod} chưa cài")
for url in ["https://archive-api.open-meteo.com/v1/archive?latitude=21.03&longitude=105.85&start_date=2025-01-01&end_date=2025-01-01&daily=temperature_2m_mean",
            "https://air-quality-api.open-meteo.com/v1/air-quality?latitude=21.03&longitude=105.85&start_date=2025-01-01&end_date=2025-01-01&hourly=pm2_5"]:
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            print(f"  [OK] mạng tới {url.split('/')[2]} (HTTP {r.status})")
    except Exception as e:
        print(f"  [LỖI] không vào được {url.split('/')[2]}: {e}")
try:
    import ent_copilot  # noqa
    print("  [OK] gói ent_copilot đã cài (pip install -e .)")
except Exception:
    print("  [--] chưa chạy: pip install -e .")
