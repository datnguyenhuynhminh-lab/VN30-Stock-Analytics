# -*- coding: utf-8 -*-
"""
File: 02_data_processing.py
Mục đích:
1. XÓA SẠCH thư mục 'data/processed/'.
2. Đọc file thô, LÀM SẠCH (sửa lỗi giá 0, biên độ, logic OHLC).
3. LƯU TỪNG FILE đã xử lý (vd: 'ACB-processed.csv').
4. TỔNG HỢP file lợi suất (daily & monthly) và lưu.
(Phiên bản Đã Sửa Lỗi Duplicate Index)
"""

import pandas as pd
import numpy as np
import os
import glob
import logging
import warnings
from datetime import datetime

# --- CẤU HÌNH ---
warnings.filterwarnings('ignore')
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("data_processing")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
RAW_DATA_DIR = os.path.join(PROJECT_ROOT, 'data', 'raw')
PROCESSED_DATA_DIR = os.path.join(PROJECT_ROOT, 'data', 'processed')

PRICE_LIMITS = {
    'VN30': 0.07,
    'HNX30': 0.10,
    'VNINDEX': 0.07,
    'HNXINDEX': 0.10
}
TICKER_GROUP = 'VN30' # Giả định MSSV chẵn
# ------------------

def clear_processed_directory():
    """Xóa tất cả file trong thư mục processed trước khi chạy."""
    logger.info(f"--- BẮT ĐẦU DỌN DẸP THƯ MỤC: {PROCESSED_DATA_DIR} ---")
    os.makedirs(PROCESSED_DATA_DIR, exist_ok=True)
    
    files_to_delete = glob.glob(os.path.join(PROCESSED_DATA_DIR, "*"))
    
    if not files_to_delete:
        logger.info("Thư mục 'processed' đã sạch.")
        return

    deleted_count = 0
    for f_path in files_to_delete:
        try:
            if os.path.isfile(f_path): # Chỉ xóa file
                os.remove(f_path)
                deleted_count += 1
        except Exception as e:
            logger.error(f"Không thể xóa file {f_path}: {e}")
            
    logger.info(f"Đã dọn dẹp xong. Xóa {deleted_count} file cũ.")


def clean_and_validate_data(df: pd.DataFrame, ticker: str, exchange_group: str) -> pd.DataFrame:
    """Hàm làm sạch và xác thực dữ liệu OHLCV chuyên sâu."""
    
    if df.empty:
        return df
    df = df.copy()
    
    # 1. Sắp xếp theo ngày (index)
    df = df.sort_index()
    
    # 2. Tính giá tham chiếu (prev_close)
    df['prev_close'] = df['close'].shift(1)
    price_cols = ['open', 'high', 'low', 'close']
    
    # 3. Xử lý Giá bằng 0 (thay bằng NaN để ffill)
    df[price_cols] = df[price_cols].replace(0, np.nan)
    
    # 4. Lấp đầy NaN (Missing Values do ngày lễ, giá 0)
    # Dùng ffill() (lấp đầy về phía trước) để lấp các ngày nghỉ
    df[['open', 'high', 'low', 'close']] = df[['open', 'high', 'low', 'close']].ffill()
    df['volume'] = df['volume'].fillna(0) # Nếu volume thiếu, coi như 0
    
    # Bỏ các hàng NaN còn sót lại (ví dụ: ở hàng đầu tiên do .shift(1))
    df = df.dropna(subset=['prev_close', 'close'])
    
    if df.empty:
        logger.warning(f"[{ticker}] Không còn dữ liệu sau khi ffill() và dropna().")
        return df

    # 5. Xử lý Lỗi Biên độ (Outliers)
    limit = PRICE_LIMITS.get(exchange_group, 0.07)
    df['ceiling'] = df['prev_close'] * (1 + limit)
    df['floor'] = df['prev_close'] * (1 - limit)
    
    # Kẹp (clip) giá
    df['high'] = df['high'].clip(lower=df['floor'], upper=df['ceiling'])
    df['low'] = df['low'].clip(lower=df['floor'], upper=df['ceiling'])
    df['open'] = df['open'].clip(lower=df['floor'], upper=df['ceiling'])
    df['close'] = df['close'].clip(lower=df['floor'], upper=df['ceiling'])

    # 6. Sửa lỗi Logic OHLC 
    
    # 6a. Sửa lỗi high < low
    high_lt_low = df['high'] < df['low']
    if high_lt_low.any():
        logger.debug(f"[{ticker}] Sửa {high_lt_low.sum()} lỗi high < low.")
        temp_high = df.loc[high_lt_low, 'high']
        df.loc[high_lt_low, 'high'] = df.loc[high_lt_low, 'low']
        df.loc[high_lt_low, 'low'] = temp_high
        
    # 6b. Đảm bảo high là cao nhất
    df['high'] = df[['open', 'close', 'high']].max(axis=1)
    
    # 6c. Đảm bảo low là thấp nhất
    df['low'] = df[['open', 'close', 'low']].min(axis=1)
    
    # 6d. Kẹp (clip) lần 2 để đảm bảo open/close nằm trong [low, high] đã sửa
    df['close'] = df['close'].clip(lower=df['low'], upper=df['high'])
    df['open'] = df['open'].clip(lower=df['low'], upper=df['high'])
    
    # 7. Xóa các cột tạm
    df = df.drop(columns=['prev_close', 'ceiling', 'floor'])
    return df

def process_and_save_files(all_raw_files: list):
    """Đọc file thô -> Sạch -> Lưu file processed đơn lẻ. Trả về danh sách các DataFrame đã xử lý."""
    logger.info(f"Tìm thấy {len(all_raw_files)} file dữ liệu thô. Bắt đầu xử lý...")
    
    processed_dfs = {} 

    for filepath in all_raw_files:
        try:
            ticker = os.path.basename(filepath).replace('.csv', '')
            
            df_raw = pd.read_csv(filepath, parse_dates=['date'], index_col='date')
            
            if df_raw.empty:
                logger.warning(f"File {ticker}.csv rỗng, bỏ qua.")
                continue

            # 🛑 BƯỚC KHẮC PHỤC LỖI DUPLICATE INDEX 🛑
            if df_raw.index.has_duplicates:
                duplicate_count = df_raw.index.duplicated().sum()
                logger.warning(f"[{ticker}] Phát hiện {duplicate_count} chỉ mục (ngày) bị trùng lặp. Đang loại bỏ...")
                # Giữ lại bản ghi cuối cùng khi có trùng lặp
                df_raw = df_raw[~df_raw.index.duplicated(keep='last')]
            
            df_raw = df_raw.sort_index()

            exchange_group = 'VNINDEX' if ticker == 'VNINDEX' else 'HNXINDEX' if ticker == 'HNXINDEX' else TICKER_GROUP
            
            # Chỉ lấy các cột cần thiết
            ohlcv_cols = ['open', 'high', 'low', 'close', 'volume', 'ticker']
            df_bizday = df_raw[df_raw.index.dayofweek < 5].copy() # Lọc bỏ T7, CN
            
            # GỌI HÀM LÀM SẠCH CHUYÊN SÂU
            df_clean = clean_and_validate_data(df_bizday[ohlcv_cols], ticker, exchange_group)
            
            if df_clean.empty:
                logger.warning(f"[{ticker}] Không còn dữ liệu sau khi làm sạch.")
                continue

            # LƯU FILE ĐÃ XỬ LÝ (Theo yêu cầu của bạn)
            processed_path = os.path.join(PROCESSED_DATA_DIR, f"{ticker}-processed.csv")
            df_clean.to_csv(processed_path)
            logger.info(f"[{ticker}] Đã xử lý và lưu: {processed_path}")

            # GÓP KẾT QUẢ VÀO BỘ NHỚ
            processed_dfs[ticker] = df_clean
        
        except Exception as e:
            logger.error(f"Lỗi nghiêm trọng khi xử lý file {filepath}: {e}")
            continue
            
    return processed_dfs

def aggregate_returns(processed_dfs: dict):
    """Tạo 2 file lợi suất tổng hợp từ các df đã xử lý."""
    if not processed_dfs:
        logger.error("Không có dữ liệu nào được xử lý thành công. Dừng tổng hợp.")
        return
        
    logger.info("\n--- BẮT ĐẦU TỔNG HỢP LỢI SUẤT ---")

    # Tạo DataFrame giá đóng cửa "sạch" (wide format)
    all_clean_prices = {ticker: df['close'] for ticker, df in processed_dfs.items()}
    # Dữ liệu hiện tại đã được đảm bảo không trùng index nhờ bước sửa lỗi trên.
    df_prices_wide = pd.DataFrame(all_clean_prices).sort_index()

    # --- 1. LƯU LỢI SUẤT NGÀY (CHO CAPM & EDA) ---
    df_daily_returns = df_prices_wide.pct_change().fillna(0)
    daily_output_path = os.path.join(PROCESSED_DATA_DIR, "all_returns_daily.csv")
    df_daily_returns.to_csv(daily_output_path)
    logger.info(f"Đã lưu LỢI SUẤT NGÀY (tổng hợp): {daily_output_path}")

    # --- 2. LƯU LỢI SUẤT THÁNG (CHO ARIMA) ---
    
    # 2a. Lấy giá cuối mỗi tháng
    df_monthly_prices = df_prices_wide.resample('M').last()
    
    # 2b. Loại bỏ tháng hiện tại (chưa hoàn tất)
    today = datetime.now().date()
    # Lấy ngày đầu tiên của tháng hiện tại
    first_day_of_current_month = today.replace(day=1) 
    
    # So sánh index cuối cùng (thường là ngày cuối tháng đó) với ngày đầu tháng hiện tại
    if not df_monthly_prices.empty and df_monthly_prices.index[-1].date() >= first_day_of_current_month:
        logger.warning(f"Phát hiện tháng chưa hoàn tất ({df_monthly_prices.index[-1].strftime('%Y-%m')}). Đang loại bỏ...")
        df_monthly_prices = df_monthly_prices.iloc[:-1] # Bỏ hàng cuối cùng
    
    # 2c. Tính lợi suất trên các tháng đã hoàn tất
    df_monthly_returns = df_monthly_prices.pct_change().fillna(0)
    
    monthly_output_path = os.path.join(PROCESSED_DATA_DIR, "all_returns_monthly.csv")
    df_monthly_returns.to_csv(monthly_output_path)
    logger.info(f"Đã lưu LỢI SUẤT THÁNG (tổng hợp): {monthly_output_path}")

# === HÀM CHẠY CHÍNH (MAIN FUNCTION) ===
def main():
    
    # Bước 1: Dọn dẹp thư mục 'processed'
    clear_processed_directory()
    
    all_raw_files = glob.glob(os.path.join(RAW_DATA_DIR, "*.csv"))
    if not all_raw_files:
        logger.error(f"Không tìm thấy file CSV nào trong {RAW_DATA_DIR}. Vui lòng chạy 01_data_collection.py trước.")
        return

    # Bước 2: Xử lý và lưu từng file, đồng thời gom kết quả vào bộ nhớ
    processed_dfs_dict = process_and_save_files(all_raw_files)

    # Bước 3: Tổng hợp lợi suất từ kết quả trong bộ nhớ
    aggregate_returns(processed_dfs_dict)

    logger.info("--- QUÁ TRÌNH XỬ LÝ HOÀN TẤT ---")

if __name__ == "__main__":
    main()