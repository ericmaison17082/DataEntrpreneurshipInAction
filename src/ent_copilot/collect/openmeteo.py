"""Thu thập thời tiết + bụi mịn PM2.5 lịch sử của Hà Nội từ Open-Meteo (không cần API key).

Chạy từ thư mục gốc dự án:
    python -m ent_copilot.collect.openmeteo                 # dùng ngày trong config.yaml
    python -m ent_copilot.collect.openmeteo --start 2024-01-01 --end 2024-12-31

Đầu ra:
    data/raw/weather/weather_daily_<start>_<end>.csv   (thời tiết theo ngày)
    data/raw/aqi/air_hourly_<start>_<end>.csv          (PM2.5, PM10, US AQI theo giờ)
    data/public/hanoi_env_daily.csv                    (bảng ngày đã gộp, dùng cho mô hình dự báo)
    data/public/hanoi_env_daily.meta.json              (nguồn, thời điểm tải, độ phủ dữ liệu)

Lưu ý: dữ liệu chất lượng không khí của Open-Meteo là dữ liệu mô hình CAMS (độ phân giải ~40 km),
không phải số đo trạm quan trắc; cần ghi rõ điều này trong báo cáo.
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import date, datetime, timedelta

import pandas as pd
import requests

from ent_copilot.common.config import load_config, project_path, setup_console


def _get(url: str, params: dict, timeout: int, retries: int) -> dict:
    """GET có thử lại với thời gian chờ tăng dần."""
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, params=params, timeout=timeout)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:  # mạng chập chờn, 429, 5xx...
            if attempt == retries:
                raise RuntimeError(f"Không tải được {url}: {e}") from e
            wait = 2 ** attempt
            print(f"  ! Lỗi lần {attempt}: {e} -> thử lại sau {wait}s")
            time.sleep(wait)
    raise RuntimeError("unreachable")


def _year_chunks(start: date, end: date):
    """Chia khoảng ngày thành từng năm để mỗi request gọn nhẹ."""
    cur = start
    while cur <= end:
        stop = min(date(cur.year, 12, 31), end)
        yield cur, stop
        cur = stop + timedelta(days=1)


def fetch_weather_daily(cfg: dict, start: date, end: date) -> pd.DataFrame:
    om, loc = cfg["openmeteo"], cfg["location"]
    frames = []
    for s, e in _year_chunks(start, end):
        print(f"[weather] {s} -> {e}")
        js = _get(om["archive_url"], {
            "latitude": loc["latitude"], "longitude": loc["longitude"],
            "start_date": s.isoformat(), "end_date": e.isoformat(),
            "daily": ",".join(om["daily_weather_vars"]), "timezone": loc["timezone"],
        }, om["request_timeout_s"], om["max_retries"])
        frames.append(pd.DataFrame(js["daily"]))
    df = pd.concat(frames, ignore_index=True).rename(columns={"time": "date"})
    df["date"] = pd.to_datetime(df["date"])
    return df


def fetch_air_hourly(cfg: dict, start: date, end: date) -> pd.DataFrame:
    om, loc = cfg["openmeteo"], cfg["location"]
    frames = []
    for s, e in _year_chunks(start, end):
        print(f"[air] {s} -> {e}")
        js = _get(om["air_quality_url"], {
            "latitude": loc["latitude"], "longitude": loc["longitude"],
            "start_date": s.isoformat(), "end_date": e.isoformat(),
            "hourly": ",".join(om["hourly_air_vars"]), "timezone": loc["timezone"],
        }, om["request_timeout_s"], om["max_retries"])
        frames.append(pd.DataFrame(js["hourly"]))
    df = pd.concat(frames, ignore_index=True).rename(columns={"time": "datetime"})
    df["datetime"] = pd.to_datetime(df["datetime"])
    return df


def build_daily_env(weather: pd.DataFrame, air: pd.DataFrame) -> pd.DataFrame:
    """Gộp PM2.5 theo ngày (trung bình, lớn nhất, số giờ vượt 50 µg/m³) với thời tiết."""
    a = air.assign(date=air["datetime"].dt.normalize())
    agg = a.groupby("date").agg(
        pm25_mean=("pm2_5", "mean"), pm25_max=("pm2_5", "max"),
        pm10_mean=("pm10", "mean"), us_aqi_max=("us_aqi", "max"),
        pm25_hours_over_50=("pm2_5", lambda s: int((s > 50).sum())),
        air_hours_valid=("pm2_5", lambda s: int(s.notna().sum())),
    ).reset_index()
    out = weather.merge(agg, on="date", how="left").sort_values("date")
    return out.round(2)


def main() -> None:
    setup_console()
    cfg = load_config()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--start", default=cfg["openmeteo"]["start_date"])
    ap.add_argument("--end", default=cfg["openmeteo"]["end_date"])
    args = ap.parse_args()

    start = date.fromisoformat(args.start)
    end = min(date.fromisoformat(args.end), date.today() - timedelta(days=1))
    tag = f"{start}_{end}"

    weather = fetch_weather_daily(cfg, start, end)
    air = fetch_air_hourly(cfg, start, end)
    weather.to_csv(project_path("data", "raw", "weather", f"weather_daily_{tag}.csv"), index=False)
    air.to_csv(project_path("data", "raw", "aqi", f"air_hourly_{tag}.csv"), index=False)

    daily = build_daily_env(weather, air)
    out = project_path("data", "public", "hanoi_env_daily.csv")
    daily.to_csv(out, index=False, encoding="utf-8")

    meta = {
        "source": "Open-Meteo Historical Weather API (ERA5) + Air Quality API (CAMS)",
        "urls": [cfg["openmeteo"]["archive_url"], cfg["openmeteo"]["air_quality_url"]],
        "location": cfg["location"], "start": str(start), "end": str(end),
        "downloaded_at": datetime.now().isoformat(timespec="seconds"),
        "rows_daily": int(len(daily)),
        "pm25_days_missing": int(daily["pm25_mean"].isna().sum()),
        "note": "PM2.5 là dữ liệu mô hình CAMS (~40 km), không phải số đo trạm.",
    }
    with open(out.with_suffix(".meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(f"\nXong: {len(daily)} ngày -> {out}")
    print(f"PM2.5 trung bình toàn kỳ: {daily['pm25_mean'].mean():.1f} µg/m³; "
          f"ngày thiếu PM2.5: {meta['pm25_days_missing']}")


if __name__ == "__main__":
    main()
