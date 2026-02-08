# -*- coding: utf-8 -*-
"""
File: 04_capm_beta_estimation.py
Mục đích:
1. Ước lượng hệ số Beta (β), Alpha (α), và R-squared cho TẤT CẢ cổ phiếu (CAPM).
2. Lưu kết quả vào thư mục MỚI: data/capm/
"""

import pandas as pd
import numpy as np
import os
import logging
import statsmodels.api as sm
import warnings

# --- CẤU HÌNH LOGGING & THƯ MỤC ---
warnings.filterwarnings('ignore')
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("capm_beta_estimation")

# Định vị thư mục project
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR) 

PROCESSED_DATA_DIR = os.path.join(PROJECT_ROOT, 'data', 'processed')

# 💡 THƯ MỤC ĐẦU RA MỚI CHO KẾT QUẢ CAPM
CAPM_OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'data', 'capm')

# --- THAM SỐ TÀI CHÍNH ---
MARKET_TICKER = 'VNINDEX'
BUSINESS_DAYS_PER_YEAR = 252
ANNUAL_RISK_FREE_RATE = 0.045
DAILY_RISK_FREE_RATE = ANNUAL_RISK_FREE_RATE / BUSINESS_DAYS_PER_YEAR 
# -------------------------

def load_daily_returns():
    """Tải dữ liệu lợi suất ngày tổng hợp từ thư mục processed."""
    file_path = os.path.join(PROCESSED_DATA_DIR, "all_returns_daily.csv")
    
    if not os.path.exists(file_path):
        logger.error(f"❌ Không tìm thấy file lợi suất ngày: {file_path}. Vui lòng chạy 02_data_processing.py.")
        return None
    
    try:
        df_returns = pd.read_csv(file_path, index_col='date', parse_dates=True)
        
        if MARKET_TICKER not in df_returns.columns:
            logger.error(f"❌ Không tìm thấy chỉ số thị trường '{MARKET_TICKER}' trong dữ liệu.")
            return None
            
        df_returns = df_returns.iloc[1:].copy()
        logger.info(f"✅ Đã tải thành công lợi suất ngày. Dữ liệu: {len(df_returns)} ngày.")
        return df_returns
        
    except Exception as e:
        logger.error(f"❌ Lỗi khi đọc file lợi suất ngày: {e}")
        return None

def run_capm_regression(df_returns: pd.DataFrame):
    """Thực hiện hồi quy OLS (CAPM) để ước lượng Beta và lưu kết quả vào thư mục 'capm'."""
    
    logger.info(f"\n--- BẮT ĐẦU ƯỚC LƯỢNG HỆ SỐ BETA (CAPM) ---")
    
    # 1. Tính Lợi suất Vượt trội của Thị trường (Rm - Rf)
    market_return = df_returns[MARKET_TICKER]
    market_excess_return = market_return - DAILY_RISK_FREE_RATE
    X = sm.add_constant(market_excess_return)
    
    stock_tickers = [col for col in df_returns.columns if col != MARKET_TICKER]
    results_list = []
    
    for ticker in stock_tickers:
        stock_return = df_returns[ticker]
        stock_excess_return = stock_return - DAILY_RISK_FREE_RATE
        
        # 3. Hồi quy OLS
        try:
            model = sm.OLS(stock_excess_return, X, missing='drop').fit()
            
            results_list.append({
                'Ticker': ticker,
                'Beta': model.params[MARKET_TICKER],
                'Alpha_Annualized': model.params['const'] * BUSINESS_DAYS_PER_YEAR, 
                'R_squared': model.rsquared,
                'Beta_P_Value': model.pvalues[MARKET_TICKER],
                'Alpha_P_Value': model.pvalues['const']
            })
            logger.info(f"[{ticker}] Beta = {model.params[MARKET_TICKER]:.4f}, R-squared = {model.rsquared:.4f}")
            
        except Exception as e:
            logger.error(f"[{ticker}] Lỗi khi hồi quy CAPM: {e}")
            results_list.append({'Ticker': ticker, 'Beta': np.nan, 'R_squared': np.nan, 'Alpha_Annualized': np.nan, 'Beta_P_Value': np.nan, 'Alpha_P_Value': np.nan})

    # 4. Tổng hợp và Lưu kết quả
    df_results = pd.DataFrame(results_list)
    
    # 💡 ĐẢM BẢO THƯ MỤC MỚI TỒN TẠI
    os.makedirs(CAPM_OUTPUT_DIR, exist_ok=True) 
    
    output_path = os.path.join(CAPM_OUTPUT_DIR, "capm_beta_results.csv")
    df_results.to_csv(output_path, index=False)
    logger.info(f"\n--- HOÀN TẤT. Đã lưu kết quả Beta vào thư mục CAPM: {output_path} ---")
    
    return df_results

def main():
    """Hàm chính chạy quy trình ước lượng Beta."""
    
    df_returns = load_daily_returns()
    if df_returns is None:
        return

    logger.info(f"Giả định Risk-Free Rate (Rf) hàng năm: {ANNUAL_RISK_FREE_RATE*100:.2f}%")
    
    run_capm_regression(df_returns)

if __name__ == "__main__":
    main()