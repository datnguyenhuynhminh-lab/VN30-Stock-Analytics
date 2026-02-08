# -*- coding: utf-8 -*-
"""
File: 01_data_collection.py
Mục đích: Tải VÀ CẬP NHẬT dữ liệu lịch sử (5 năm) cho rổ VN30 và VNINDEX.
Lưu dữ liệu thô vào thư mục data/raw/
(Sử dụng vnstock v1.x: Quote, Listing)
"""

import pandas as pd
from vnstock import Quote, Listing
from datetime import datetime, timedelta
import os
import time
import logging
import warnings

# --- CẤU HÌNH LOGGING (Để thông báo tình trạng) ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("data_collection")
warnings.filterwarnings('ignore') # Tắt các cảnh báo không cần thiết

# --- CẤU HÌNH CHO ĐỒ ÁN (MSSV CHẴN) ---
TICKER_GROUP = 'VN30'    # Lấy rổ VN30
INDEX_TICKER = 'VNINDEX'   # Lấy chỉ số VNINDEX
FULL_START_DATE = '2020-01-01' # Lấy 5 năm dữ liệu
END_DATE = datetime.now().strftime('%Y-%m-%d')
DATA_SOURCE = 'VCI'        # Nguồn dữ liệu (VCI hoặc TCBS)

# Tự động xác định cấu trúc thư mục
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
RAW_DATA_DIR = os.path.join(PROJECT_ROOT, 'data', 'raw')
# --------------------------------------

def get_ticker_list(source: str) -> list:
    """
    Sử dụng vnstock.Listing để lấy danh sách mã cổ phiếu từ rổ (VN30/HNX30).
    """
    try:
        listing = Listing(source=DATA_SOURCE)
        ticker_series = listing.symbols_by_group(source)
        tickers = ticker_series.tolist()
        logger.info(f"Tải thành công danh sách {len(tickers)} mã từ rổ {source}.")
        return tickers
    except Exception as e:
        logger.error(f"Không thể tải danh sách mã {source}: {e}")
        return []

def get_smart_start_date(output_path: str, ticker: str) -> str | None:
    """
    Kiểm tra file CSV và quyết định ngày bắt đầu tải (Start Date) thông minh.
    Đây là nơi kiểm tra "thiếu file", "cần bổ sung", "đã tải đầy đủ".
    """
    today = datetime.now().date()
    
    if not os.path.exists(output_path):
        # 1. "Thiếu file"
        logger.info(f"[{ticker}] TÌNH TRẠNG: Thiếu file. Sẽ tải đầy đủ 5 năm.")
        return FULL_START_DATE
    
    try:
        df_existing = pd.read_csv(output_path, parse_dates=['date'])
        
        if df_existing.empty:
             logger.warning(f"[{ticker}] TÌNH TRẠNG: File bị rỗng. Sẽ tải lại đầy đủ 5 năm.")
             return FULL_START_DATE
             
        last_date_in_file = df_existing['date'].max().date()
        
        # 2. "Đã tải đầy đủ" (Kiểm tra nếu ngày cuối >= hôm nay, hoặc >= thứ Sáu tuần trước)
        if last_date_in_file >= today or (today - last_date_in_file).days < 4:
            logger.info(f"[{ticker}] TÌNH TRẠNG: Đã tải đầy đủ. Bỏ qua.")
            return None 

        # 3. "Cần bổ sung"
        smart_start_date = (last_date_in_file + timedelta(days=1)).strftime('%Y-%m-%d')
        logger.info(f"[{ticker}] TÌNH TRẠNG: Cần bổ sung. Sẽ cập nhật từ {smart_start_date}.")
        return smart_start_date

    except Exception as e:
        logger.error(f"[{ticker}] Lỗi đọc file: {e}. Sẽ tải lại đầy đủ 5 năm.")
        return FULL_START_DATE

def download_stock_data(ticker: str, data_dir: str):
    """
    Tải và lưu/nối dữ liệu lịch sử cho 1 mã cổ phiếu (dùng Quote.history).
    """
    output_path = os.path.join(data_dir, f"{ticker}.csv")
    
    # Quyết định ngày bắt đầu tải
    start_date = get_smart_start_date(output_path, ticker)
    
    # Nếu start_date là None, nghĩa là dữ liệu đã đầy đủ, không cần làm gì
    if start_date is None:
        return

    is_full_download = (start_date == FULL_START_DATE)
    
    try:
        logger.info(f"Đang tải {ticker} (Từ {start_date} đến {END_DATE})")
        
        quote = Quote(symbol=ticker, source=DATA_SOURCE)
        df_new = quote.history(start=start_date, end=END_DATE, interval='1D')
        
        if df_new is None or df_new.empty:
            logger.warning(f"Không có dữ liệu mới cho {ticker}.")
            return

        if 'time' in df_new.columns:
            df_new = df_new.rename(columns={'time': 'date'})
        df_new['ticker'] = ticker
        
        if is_full_download:
            # Tải đầy đủ -> Ghi đè (Overwrite)
            df_new.to_csv(output_path, index=False)
            logger.info(f"[{ticker}] Đã LƯU MỚI: {len(df_new)} hàng.")
        else:
            # Tải cập nhật -> Nối (Append)
            df_new.to_csv(output_path, mode='a', header=False, index=False)
            logger.info(f"[{ticker}] Đã CẬP NHẬT: {len(df_new)} hàng mới.")
        
        time.sleep(1) # Nghỉ 1 giây để tránh vượt giới hạn API

    except Exception as e:
        logger.error(f"Lỗi khi tải {ticker}: {e}")
        time.sleep(1)

def main():
    """Hàm chính chạy toàn bộ quy trình tải dữ liệu."""
    
    os.makedirs(RAW_DATA_DIR, exist_ok=True)
    logger.info(f"Thư mục lưu dữ liệu thô: {RAW_DATA_DIR}")
    
    # 1. Tự động lấy danh sách 30 mã VN30
    tickers = get_ticker_list(TICKER_GROUP)
    
    # 2. Tải/Cập nhật dữ liệu cho 30 mã
    if tickers:
        logger.info(f"--- BẮT ĐẦU TẢI/CẬP NHẬT {len(tickers)} MÃ CỔ PHIẾU ({TICKER_GROUP}) ---")
        for ticker in tickers:
            download_stock_data(ticker, RAW_DATA_DIR)
    
    # 3. Tải/Cập nhật dữ liệu cho Chỉ số Thị trường
    logger.info(f"--- BẮT ĐẦU TẢI/CẬP NHẬT CHỈ SỐ {INDEX_TICKER} ---")
    download_stock_data(INDEX_TICKER, RAW_DATA_DIR)

    logger.info("--- QUÁ TRÌNH TẢI DỮ LIỆU HOÀN TẤT ---")

if __name__ == "__main__":
    main()