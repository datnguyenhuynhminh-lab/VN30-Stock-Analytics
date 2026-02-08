# -*- coding: utf-8 -*-
"""
File: 02b_eda_report.py
Mục đích:
1. Thực hiện Thống kê mô tả (Descriptive Statistics).
2. Vẽ Heatmap ma trận tương quan (Correlation Heatmap).
3. LƯU tất cả kết quả vào thư mục 'data/reports' (hoặc folder con khác).
"""

import pandas as pd
import numpy as np
import os
import logging
import matplotlib.pyplot as plt
import seaborn as sns

# --- CẤU HÌNH CHUNG ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("eda_report")

# Định vị thư mục project (Giả sử file này nằm trong thư mục 'code')
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

# 💡 ĐIỀU CHỈNH: Thay đổi thư mục đích từ 'processed' thành 'reports'
PROCESSED_DATA_DIR = os.path.join(PROJECT_ROOT, 'data', 'processed')
OUTPUT_REPORT_DIR = os.path.join(PROJECT_ROOT, 'data', 'reports')
# ----------------------------------

def load_daily_returns():
    """Tải dữ liệu lợi suất ngày tổng hợp từ file đã xử lý."""
    file_path = os.path.join(PROCESSED_DATA_DIR, "all_returns_daily.csv")
    
    if not os.path.exists(file_path):
        logger.error(f"❌ Không tìm thấy file lợi suất ngày: {file_path}. Vui lòng chạy 02_data_processing.py.")
        return None
    
    try:
        df_returns = pd.read_csv(file_path, index_col='date', parse_dates=True)
        df_returns = df_returns.iloc[1:].copy()
        logger.info(f"✅ Đã tải thành công lợi suất ngày. Số lượng quan sát: {len(df_returns)} ngày.")
        return df_returns
        
    except Exception as e:
        logger.error(f"❌ Lỗi khi đọc file lợi suất ngày: {e}")
        return None

# ----------------------------------------------------------------------
## 1. Thống Kê Mô Tả (Descriptive Statistics)
# ----------------------------------------------------------------------

def generate_descriptive_stats(df_returns: pd.DataFrame, output_dir: str):
    """Tính toán, hiển thị và lưu bảng thống kê mô tả cơ bản."""
    logger.info("\n--- 1. THỐNG KÊ MÔ TẢ LỢI SUẤT NGÀY ---")
    
    df_stats = df_returns.describe().transpose()
    
    # Tính toán các chỉ số tài chính và thống kê quan trọng
    BUSINESS_DAYS_PER_YEAR = 252 
    df_stats['Skewness'] = df_returns.skew()
    df_stats['Kurtosis'] = df_returns.kurt()
    df_stats['Annualized_Mean'] = df_stats['mean'] * BUSINESS_DAYS_PER_YEAR 
    df_stats['Annualized_Std'] = df_stats['std'] * np.sqrt(BUSINESS_DAYS_PER_YEAR) 

    stats_report = df_stats[['count', 'min', 'max', 'mean', 'std', 
                             'Annualized_Mean', 'Annualized_Std', 'Skewness', 'Kurtosis']].copy()
                             
    for col in ['min', 'max', 'mean', 'std', 'Annualized_Mean', 'Annualized_Std']:
        stats_report[col] = (stats_report[col] * 100).map('{:.2f}%'.format)

    logger.info("Bảng Thống kê Mô tả đã được tạo. Vui lòng tham khảo bảng dưới đây:")
    print("\n" + stats_report.to_string())
    
    # 💾 LƯU BẢNG KẾT QUẢ DẠNG SỐ THÔ
    output_path = os.path.join(output_dir, "eda_descriptive_stats.csv")
    df_stats.to_csv(output_path)
    logger.info(f"✅ Đã lưu bảng thống kê mô tả tại: {output_path}")


# ----------------------------------------------------------------------
## 2. Heatmap Ma Trận Tương Quan (Correlation Heatmap)
# ----------------------------------------------------------------------

def plot_correlation_heatmap(df_returns: pd.DataFrame, output_dir: str):
    """Vẽ và lưu biểu đồ Heatmap của ma trận tương quan lợi suất."""
    logger.info("\n--- 2. VẼ HEATMAP MA TRẬN TƯƠNG QUAN ---")
    
    # 1. Tính toán ma trận tương quan (Correlation Matrix)
    corr_matrix = df_returns.corr()
    
    # 💾 LƯU MA TRẬN TƯƠNG QUAN DẠNG SỐ THÔ
    output_path = os.path.join(output_dir, "eda_correlation_matrix.csv")
    corr_matrix.to_csv(output_path)
    logger.info(f"Đã lưu ma trận tương quan tại: {output_path}")

    # 2. Trực quan hóa bằng Heatmap
    plt.figure(figsize=(16, 14))
    sns.heatmap(
        corr_matrix, 
        annot=False, 
        cmap='coolwarm', 
        fmt=".2f", 
        linewidths=.5, 
        cbar_kws={'label': 'Hệ số Tương quan'}
    )
    plt.title("Heatmap Ma trận Tương quan Lợi suất Ngày (VN30/VNINDEX)", fontsize=18)
    plt.tight_layout()
    
    # 💾 LƯU BIỂU ĐỒ DẠNG HÌNH ẢNH
    fig_path = os.path.join(output_dir, "eda_correlation_heatmap.png")
    plt.savefig(fig_path)
    logger.info(f"✅ Đã lưu Heatmap hình ảnh tại: {fig_path}")
    plt.show()

# ----------------------------------------------------------------------
## Hàm Chính
# ----------------------------------------------------------------------

def main():
    """Hàm chính chạy quy trình EDA."""
    
    # Đảm bảo thư mục đích tồn tại
    os.makedirs(OUTPUT_REPORT_DIR, exist_ok=True)
    logger.info(f"Thư mục lưu báo cáo: {OUTPUT_REPORT_DIR}")

    df_returns = load_daily_returns()
    if df_returns is None:
        return

    # Truyền thư mục lưu báo cáo vào các hàm
    generate_descriptive_stats(df_returns, OUTPUT_REPORT_DIR)
    plot_correlation_heatmap(df_returns, OUTPUT_REPORT_DIR)
    
    logger.info("\n--- QUÁ TRÌNH EDA HOÀN TẤT ---")

if __name__ == "__main__":
    main()