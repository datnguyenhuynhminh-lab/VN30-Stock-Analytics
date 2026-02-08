# -*- coding: utf-8 -*-
"""
File: 05_portfolio_evaluation.py
Mục đích:
1. Xây dựng Danh mục Ổn định (Beta thấp) và Mạo hiểm (Beta cao).
2. Đánh giá hiệu suất: Sharpe Ratio, Max Drawdown (MDD), và Biểu đồ tăng trưởng.
3. Lưu báo cáo tóm tắt (CSV) và biểu đồ (PNG) vào thư mục 'data/reports/portfolio'.
"""

import pandas as pd
import numpy as np
import os
import logging
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

# --- CẤU HÌNH CHUNG ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("portfolio_evaluation")

# Định vị thư mục project
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

PROCESSED_DATA_DIR = os.path.join(PROJECT_ROOT, 'data', 'processed')
CAPM_OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'data', 'capm')
PORTFOLIO_REPORT_DIR = os.path.join(PROJECT_ROOT, 'data', 'reports', 'portfolio')

# --- THAM SỐ VÀ HẰNG SỐ CỘT ---
MARKET_TICKER = 'VNINDEX'
ANNUAL_RISK_FREE_RATE = 0.045
BUSINESS_DAYS_PER_YEAR = 252 
DAILY_RISK_FREE_RATE = ANNUAL_RISK_FREE_RATE / BUSINESS_DAYS_PER_YEAR 
N_STOCKS_PER_PORTFOLIO = 5

# 💡 HẰNG SỐ ĐẢM BẢO NHẤT QUÁN TÊN CỘT
STABLE_NAME = 'Ổn định (Thấp Beta)'
RISKY_NAME = 'Mạo hiểm (Cao Beta)'
# -------------------------

# --- CHỨC NĂNG TẢI DỮ LIỆU ---

def load_daily_returns():
    """Tải dữ liệu lợi suất ngày tổng hợp từ thư mục processed."""
    file_path = os.path.join(PROCESSED_DATA_DIR, "all_returns_daily.csv")
    
    if not os.path.exists(file_path):
        logger.error(f"❌ Không tìm thấy file lợi suất ngày: {file_path}. Vui lòng chạy 02_data_processing.py.")
        return None
    
    try:
        df_returns = pd.read_csv(file_path, index_col='date', parse_dates=True)
        df_returns = df_returns.iloc[1:].copy()
        logger.info(f"✅ Đã tải thành công lợi suất ngày. Dữ liệu: {len(df_returns)} ngày.")
        return df_returns
        
    except Exception as e:
        logger.error(f"❌ Lỗi khi đọc file lợi suất ngày: {e}")
        return None

# --- CHỈ SỐ TÀI CHÍNH ---

def calculate_sharpe_ratio(returns: pd.Series, rf_daily: float) -> float:
    """Tính Sharpe Ratio hàng năm."""
    excess_returns = returns - rf_daily
    return excess_returns.mean() / excess_returns.std() * np.sqrt(BUSINESS_DAYS_PER_YEAR)

def calculate_max_drawdown(returns: pd.Series) -> float:
    """Tính Max Drawdown (MDD) của chuỗi lợi suất."""
    cumulative_returns = (1 + returns).cumprod()
    peak = cumulative_returns.expanding(min_periods=1).max()
    drawdown = (cumulative_returns / peak) - 1
    return drawdown.min()

# --- XÂY DỰNG DANH MỤC ---

def construct_portfolios(df_beta: pd.DataFrame):
    """Phân loại và chọn các mã cho Danh mục Ổn định và Mạo hiểm."""
    
    df_beta_sorted = df_beta.dropna(subset=['Beta']).sort_values(by='Beta')
    
    df_stable = df_beta_sorted.head(N_STOCKS_PER_PORTFOLIO).copy()
    df_risky = df_beta_sorted.tail(N_STOCKS_PER_PORTFOLIO).copy()
    
    df_stable['Portfolio Type'] = STABLE_NAME
    df_risky['Portfolio Type'] = RISKY_NAME
    
    df_portfolio_details = pd.concat([df_stable, df_risky])
    
    logger.info(f"\nDanh mục Ổn định (Top {N_STOCKS_PER_PORTFOLIO} Beta Thấp): {df_stable['Ticker'].tolist()}")
    logger.info(f"Danh mục Mạo hiểm (Top {N_STOCKS_PER_PORTFOLIO} Beta Cao): {df_risky['Ticker'].tolist()}")
    
    return {
        'Stable': df_stable['Ticker'].tolist(),
        'Risky': df_risky['Ticker'].tolist()
    }, df_portfolio_details

def evaluate_portfolios(df_returns: pd.DataFrame, portfolio_tickers: dict):
    """Tính lợi suất, Sharpe và Drawdown cho từng danh mục."""
    
    summary_data = []
    
    stable_returns = df_returns[portfolio_tickers['Stable']].mean(axis=1) 
    risky_returns = df_returns[portfolio_tickers['Risky']].mean(axis=1)
    market_returns = df_returns[MARKET_TICKER]
    
    # Tính toán và tổng hợp
    summary_data.append({
        'Portfolio': STABLE_NAME, 
        'Sharpe Ratio': calculate_sharpe_ratio(stable_returns, DAILY_RISK_FREE_RATE), 
        'Max Drawdown (MDD)': calculate_max_drawdown(stable_returns),
        'Annualized Return': stable_returns.mean() * BUSINESS_DAYS_PER_YEAR
    })
    summary_data.append({
        'Portfolio': RISKY_NAME, 
        'Sharpe Ratio': calculate_sharpe_ratio(risky_returns, DAILY_RISK_FREE_RATE), 
        'Max Drawdown (MDD)': calculate_max_drawdown(risky_returns),
        'Annualized Return': risky_returns.mean() * BUSINESS_DAYS_PER_YEAR
    })
    summary_data.append({
        'Portfolio': MARKET_TICKER + ' (Benchmark)', 
        'Sharpe Ratio': calculate_sharpe_ratio(market_returns, DAILY_RISK_FREE_RATE), 
        'Max Drawdown (MDD)': calculate_max_drawdown(market_returns),
        'Annualized Return': market_returns.mean() * BUSINESS_DAYS_PER_YEAR
    })
    
    df_summary = pd.DataFrame(summary_data)
    
    # Tạo DataFrame lợi suất lũy kế cho biểu đồ
    df_cumulative = pd.DataFrame({
        STABLE_NAME: (1 + stable_returns).cumprod(), # Dùng Hằng số
        RISKY_NAME: (1 + risky_returns).cumprod(),   # Dùng Hằng số
        MARKET_TICKER: (1 + market_returns).cumprod()
    })
    # Chuẩn hóa tất cả về mức khởi điểm 100
    df_cumulative = df_cumulative / df_cumulative.iloc[0] * 100

    return df_summary, df_cumulative

# --- VẼ BIỂU ĐỒ VÀ LƯU KẾT QUẢ ---

def plot_cumulative_returns(df_cumulative: pd.DataFrame):
    """Vẽ biểu đồ tăng trưởng lũy kế và lưu kết quả."""
    
    logger.info("\n--- BẮT ĐẦU VẼ BIỂU ĐỒ TĂNG TRƯỞNG LŨY KẾ ---")
    
    plt.figure(figsize=(14, 8))
    
    # Truy cập cột bằng HẰNG SỐ đã định nghĩa
    plt.plot(df_cumulative.index, df_cumulative[STABLE_NAME], label='Danh mục Ổn định (Low $\\beta$)', linewidth=2)
    plt.plot(df_cumulative.index, df_cumulative[RISKY_NAME], label='Danh mục Mạo hiểm (High $\\beta$)', linewidth=2)
    plt.plot(df_cumulative.index, df_cumulative[MARKET_TICKER], label=MARKET_TICKER + ' (Thị trường)', linestyle='--', color='gray', linewidth=1.5)
    
    plt.title(f'So sánh Tăng trưởng Lũy kế (Khởi điểm 100) vs {MARKET_TICKER}', fontsize=16)
    plt.xlabel('Thời gian')
    plt.ylabel('Giá trị Lũy kế (Vốn khởi điểm 100)')
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    
    # Lưu biểu đồ
    fig_path = os.path.join(PORTFOLIO_REPORT_DIR, "portfolio_cumulative_returns.png")
    plt.savefig(fig_path)
    logger.info(f"✅ Đã lưu biểu đồ tăng trưởng tại: {fig_path}")
    plt.show()

def save_and_display_summary(df_summary: pd.DataFrame):
    """Lưu và hiển thị bảng tóm tắt hiệu suất."""
    
    output_summary_path = os.path.join(PORTFOLIO_REPORT_DIR, "portfolio_performance_summary.csv")
    
    # Định dạng % cho báo cáo
    df_summary_formatted = df_summary.copy()
    df_summary_formatted['Sharpe Ratio'] = df_summary_formatted['Sharpe Ratio'].map('{:.2f}'.format)
    df_summary_formatted['Max Drawdown (MDD)'] = (df_summary_formatted['Max Drawdown (MDD)'] * 100).map('{:.2f}%'.format)
    df_summary_formatted['Annualized Return'] = (df_summary_formatted['Annualized Return'] * 100).map('{:.2f}%'.format)
    
    df_summary_formatted.to_csv(output_summary_path, index=False)
    
    logger.info("\n--- BẢNG TÓM TẮT HIỆU SUẤT (KẾT LUẬN QUẢN TRỊ DANH MỤC) ---")
    print(df_summary_formatted.to_string(index=False))
    logger.info(f"✅ Bảng tóm tắt đã lưu tại: {output_summary_path}")


# --- HÀM CHÍNH ---

def main():
    """Hàm chính chạy toàn bộ quy trình xây dựng và đánh giá danh mục."""
    
    # 1. BƯỚC SỬA LỖI OSERROR: Đảm bảo thư mục đích tồn tại
    os.makedirs(PORTFOLIO_REPORT_DIR, exist_ok=True)
    logger.info(f"Đã tạo/kiểm tra thư mục báo cáo: {PORTFOLIO_REPORT_DIR}") 
    
    # 2. Tải dữ liệu cần thiết
    df_returns = load_daily_returns()
    if df_returns is None:
        return
    
    beta_path = os.path.join(CAPM_OUTPUT_DIR, "capm_beta_results.csv")
    
    if not os.path.exists(beta_path):
        logger.error(f"❌ Không tìm thấy kết quả Beta tại: {beta_path}. Vui lòng chạy 04_capm_beta_estimation.py.")
        return
        
    df_beta = pd.read_csv(beta_path)

    # 3. Xây dựng Danh mục và LƯU CHI TIẾT MÃ
    portfolio_tickers, df_portfolio_details = construct_portfolios(df_beta)
    
    # Lưu Bảng Chi tiết Mã (portfolio_stock_details.csv)
    detail_path = os.path.join(PORTFOLIO_REPORT_DIR, "portfolio_stock_details.csv")
    df_detail_report = df_portfolio_details[['Portfolio Type', 'Ticker', 'Beta', 'Alpha_Annualized']].copy()
    df_detail_report.to_csv(detail_path, index=False)
    logger.info(f"✅ Đã lưu chi tiết cổ phiếu được chọn tại: {detail_path}")

    # 4. Đánh giá Hiệu suất
    df_summary, df_cumulative = evaluate_portfolios(df_returns, portfolio_tickers)

    # 5. Lưu Bảng Tóm tắt và Vẽ biểu đồ
    save_and_display_summary(df_summary)
    plot_cumulative_returns(df_cumulative)
    
    logger.info("\n--- QUÁ TRÌNH ĐÁNH GIÁ DANH MỤC HOÀN TẤT ---")

if __name__ == "__main__":
    main()