# -*- coding: utf-8 -*-
"""
File: 03_multi_arima_forecasting.py
Mục đích: 
1. Tự động huấn luyện mô hình ARIMA cho TẤT CẢ các mã cổ phiếu (Dùng statsmodels).
2. Lưu các mô hình đã huấn luyện vào thư mục 'data/models'.
3. Dự báo lợi suất tháng kế tiếp và lưu kết quả (CSV & PNG) vào 'data/reports/forecasts'.
"""

import pandas as pd
import numpy as np
import os
import logging
import matplotlib.pyplot as plt
import pickle
import itertools
import warnings
import time
from concurrent.futures import ProcessPoolExecutor

# --- THƯ VIỆN THAY THẾ PMDARIMA ---
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import adfuller

# --- CẤU HÌNH CHUNG ---
# Tắt cảnh báo hội tụ để log sạch hơn
warnings.filterwarnings("ignore")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("multi_arima_forecasting")

# Định vị thư mục project
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

# Thư mục đầu vào/đầu ra
PROCESSED_DATA_DIR = os.path.join(PROJECT_ROOT, 'data', 'processed')
MODEL_SAVE_DIR = os.path.join(PROJECT_ROOT, 'data', 'models')
FORECAST_REPORT_DIR = os.path.join(PROJECT_ROOT, 'data', 'reports', 'forecasts')

# ----------------------------------------------------------------------
## CÁC HÀM HỖ TRỢ TÍNH TOÁN (THAY THẾ AUTO_ARIMA)
# ----------------------------------------------------------------------

def check_stationarity_adf(series):
    """
    Dùng kiểm định ADF để xác định tham số d (Integration).
    d=0 nếu chuỗi đã dừng, d=1 nếu chưa dừng.
    """
    try:
        result = adfuller(series.dropna(), autolag='AIC')
        p_value = result[1]
        # Nếu p-value < 0.05 -> Chuỗi dừng -> d=0. Ngược lại d=1
        return 0 if p_value < 0.05 else 1
    except:
        return 1 

def find_best_arima_model(series, d_fixed):
    """
    Thay thế auto_arima bằng Grid Search thủ công.
    Tìm p, q (với d cố định) để có AIC thấp nhất.
    """
    best_aic = float("inf")
    best_model_fit = None
    best_order = None
    
    # Giới hạn p, q từ 0 đến 3 (Đủ cho dữ liệu tài chính tháng)
    # p: Auto-regressive, q: Moving Average
    p_range = range(0, 4) 
    q_range = range(0, 4)
    
    # Tạo tổ hợp tham số
    pdq_combinations = list(itertools.product(p_range, [d_fixed], q_range))
    
    for pdq in pdq_combinations:
        try:
            # enforce_stationarity=False giúp mô hình dễ hội tụ hơn
            model = ARIMA(series, order=pdq, enforce_stationarity=False, enforce_invertibility=False)
            results = model.fit()
            
            if results.aic < best_aic:
                best_aic = results.aic
                best_model_fit = results
                best_order = pdq
        except:
            continue
            
    return best_model_fit, best_order

# ----------------------------------------------------------------------
## QUY TRÌNH XỬ LÝ CHO TỪNG MÃ (PIPELINE)
# ----------------------------------------------------------------------

def process_ticker_pipeline(data_packet):
    """
    Hàm xử lý trọn gói cho 1 mã: Train -> Save -> Forecast -> Report.
    Được thiết kế để chạy song song (Multiprocessing).
    """
    ticker, series = data_packet
    
    # 1. Kiểm tra dữ liệu đầu vào
    if len(series) < 12:
        return f"[{ticker}] ⚠️ Bỏ qua: Dữ liệu < 12 tháng."

    try:
        # 2. HUẤN LUYỆN (Tự động tìm tham số)
        # a. Tìm d tối ưu bằng ADF Test
        d_opt = check_stationarity_adf(series)
        
        # b. Grid Search tìm p, q tối ưu theo AIC
        model_fit, best_order = find_best_arima_model(series, d_opt)
        
        if model_fit is None:
            return f"[{ticker}] ❌ Thất bại: Không tìm được mô hình hội tụ."

        # 3. LƯU MÔ HÌNH (Pickle)
        # Lưu ý: Model này là object của statsmodels, không phải pmdarima
        model_path = os.path.join(MODEL_SAVE_DIR, f"arima_model_{ticker}.pkl")
        with open(model_path, 'wb') as f:
            pickle.dump(model_fit, f)

        # 4. DỰ BÁO
        # Dự báo 1 bước tương lai
        forecast_res = model_fit.get_forecast(steps=1)
        forecast_value = forecast_res.predicted_mean.iloc[0]
        conf_int = forecast_res.conf_int().iloc[0] # Index 0: lower, 1: upper
        
        # Xác định ngày tháng
        last_date = series.index[-1]
        next_month_end = last_date + pd.DateOffset(months=1)
        
        # 5. LƯU BÁO CÁO CSV (Giữ nguyên định dạng cũ)
        df_forecast = pd.DataFrame({
            'Date': [next_month_end.strftime('%Y-%m')],
            'Forecast_Return': [forecast_value],
            'Conf_Lower': [conf_int.iloc[0]],
            'Conf_Upper': [conf_int.iloc[1]],
            'Model_Order': [str(best_order)] # Ví dụ: (1, 0, 1)
        })
        csv_path = os.path.join(FORECAST_REPORT_DIR, 'csv', f"forecast_{ticker}.csv")
        df_forecast.to_csv(csv_path, index=False)

        # 6. LƯU HÌNH ẢNH PNG (Giữ nguyên định dạng cũ)
        plt.figure(figsize=(10, 5))
        plt.plot(series.index, series.values, label='Lợi suất Quan sát')
        
        # Vẽ điểm dự báo
        plt.plot([series.index[-1], next_month_end], [series.values[-1], forecast_value], 
                 color='red', linestyle='--', marker='o', markersize=6, 
                 label=f'Dự báo {next_month_end.strftime("%Y-%m")}')
        
        plt.fill_between([next_month_end], conf_int.iloc[0], conf_int.iloc[1], alpha=0.1, color='red')

        plt.title(f"Dự báo Lợi suất Tháng cho {ticker} (ARIMA{best_order})")
        plt.xlabel("Thời gian")
        plt.ylabel("Lợi suất tháng")
        plt.legend()
        plt.grid(True)
        plt.tight_layout()
        
        png_path = os.path.join(FORECAST_REPORT_DIR, 'images', f"forecast_{ticker}.png")
        plt.savefig(png_path)
        plt.close() # Quan trọng: Đóng plot để giải phóng RAM

        return f"[{ticker}] ✅ Hoàn tất. Order={best_order}, AIC={model_fit.aic:.2f}"

    except Exception as e:
        return f"[{ticker}] ❌ Lỗi không xác định: {str(e)}"

# ----------------------------------------------------------------------
## MAIN FUNCTION
# ----------------------------------------------------------------------

def main():
    # 1. Tải dữ liệu
    file_path = os.path.join(PROCESSED_DATA_DIR, "all_returns_monthly.csv")
    if not os.path.exists(file_path):
        logger.error(f"❌ Không tìm thấy file: {file_path}")
        return
    
    df_monthly = pd.read_csv(file_path, index_col='date', parse_dates=True)
    df_returns = df_monthly.iloc[1:].copy()
    
    # Đảm bảo tần suất index (Frequency) để statsmodels không cảnh báo
    if not df_returns.index.freq:
        df_returns.index.freq = pd.infer_freq(df_returns.index)

    # 2. Tạo cấu trúc thư mục
    os.makedirs(MODEL_SAVE_DIR, exist_ok=True)
    os.makedirs(os.path.join(FORECAST_REPORT_DIR, 'csv'), exist_ok=True)
    os.makedirs(os.path.join(FORECAST_REPORT_DIR, 'images'), exist_ok=True)
    
    tickers = df_returns.columns
    logger.info(f"Bắt đầu xử lý {len(tickers)} mã cổ phiếu...")
    logger.info(f"Thư mục lưu báo cáo: {FORECAST_REPORT_DIR}")

    # 3. Chuẩn bị dữ liệu chạy đa luồng
    tasks = []
    for ticker in tickers:
        series = df_returns[ticker].dropna()
        tasks.append((ticker, series))

    # 4. Thực thi (Parallel Processing)
    start_time = time.time()
    
    # max_workers=None: Tự động dùng tất cả nhân CPU
    with ProcessPoolExecutor(max_workers=None) as executor:
        results = executor.map(process_ticker_pipeline, tasks)
        
        # In log kết quả
        for res in results:
            logger.info(res)

    end_time = time.time()
    logger.info(f"\n--- QUÁ TRÌNH DỰ BÁO HOÀN TẤT TRONG {end_time - start_time:.2f} GIÂY ---")

if __name__ == "__main__":
    # Bắt buộc phải có dòng này để chạy multiprocessing trên Windows
    main()