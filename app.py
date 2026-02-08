# -*- coding: utf-8 -*-
"""
File: app.py
Mục đích: Dashboard tổng hợp cho Đồ án cuối kỳ.
Phiên bản: FINAL COMPLETE (Tích hợp Bollinger Bands cho phần Bonus)
"""

import dash
from dash import dcc, html, Input, Output, State
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import os
import logging

# --- CẤU HÌNH ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Dashboard")

# Định vị thư mục tự động (Dựa trên vị trí file app.py)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
PROCESSED_DIR = os.path.join(DATA_DIR, 'processed')
CAPM_DIR = os.path.join(DATA_DIR, 'capm')
FORECAST_DIR = os.path.join(DATA_DIR, 'reports', 'forecasts', 'csv')

# --- KHỞI TẠO APP ---
app = dash.Dash(
    __name__, 
    external_stylesheets=[dbc.themes.FLATLY, "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css"],
    title="Financial Analysis Dashboard",
    suppress_callback_exceptions=True
)

server = app.server

# --- HÀM TẢI DỮ LIỆU ---

def get_available_tickers():
    """Quét thư mục data/processed để lấy danh sách mã."""
    try:
        if not os.path.exists(PROCESSED_DIR): return []
        files = [f.replace('-processed.csv', '') for f in os.listdir(PROCESSED_DIR) if f.endswith('-processed.csv')]
        if 'VNINDEX' in files: files.remove('VNINDEX')
        return sorted(files)
    except Exception: return []

def load_stock_data(ticker):
    path = os.path.join(PROCESSED_DIR, f"{ticker}-processed.csv")
    if os.path.exists(path):
        return pd.read_csv(path, parse_dates=['date'])
    return None

def load_returns_data(freq='daily'):
    fname = "all_returns_daily.csv" if freq == 'daily' else "all_returns_monthly.csv"
    path = os.path.join(PROCESSED_DIR, fname)
    if os.path.exists(path):
        return pd.read_csv(path, parse_dates=['date'], index_col='date')
    return None

def load_capm_results():
    path = os.path.join(CAPM_DIR, "capm_beta_results.csv")
    if os.path.exists(path):
        return pd.read_csv(path)
    return pd.DataFrame()

def load_forecast_result(ticker):
    path = os.path.join(FORECAST_DIR, f"forecast_{ticker}.csv")
    if os.path.exists(path):
        return pd.read_csv(path)
    return None

# --- LAYOUT GIAO DIỆN ---

AVAILABLE_TICKERS = get_available_tickers()

sidebar = html.Div(
    [
        html.H3("Finance Dash", className="display-6"),
        html.Hr(),
        html.P("Menu Điều khiển", className="lead"),
        
        dbc.Label("Chọn Mã Cổ Phiếu:", className="fw-bold"),
        dcc.Dropdown(
            id="ticker-dropdown",
            options=[{'label': t, 'value': t} for t in AVAILABLE_TICKERS],
            value=AVAILABLE_TICKERS[0] if AVAILABLE_TICKERS else None,
            clearable=False,
            className="mb-3"
        ),
        
        dbc.Nav(
            [
                dbc.NavLink([html.I(className="fas fa-chart-bar me-2"), "Tổng quan Thị trường"], href="/", active="exact"),
                dbc.NavLink([html.I(className="fas fa-chart-line me-2"), "Dự báo ARIMA"], href="/arima", active="exact"),
                dbc.NavLink([html.I(className="fas fa-balance-scale me-2"), "Mô hình CAPM"], href="/capm", active="exact"),
                dbc.NavLink([html.I(className="fas fa-briefcase me-2"), "Quản trị Danh mục"], href="/portfolio", active="exact"),
            ],
            vertical=True,
            pills=True,
        ),
        html.Hr(),
        html.Div([
            html.Small("Data Source: Processed CSV"),
            html.Br(),
            html.Small("© 2025 Finance Project")
        ], className="text-muted")
    ],
    style={
        "position": "fixed", "top": 0, "left": 0, "bottom": 0, "width": "18rem",
        "padding": "2rem 1rem", "background-color": "#f8f9fa", "border-right": "1px solid #dee2e6"
    },
)

content = html.Div(id="page-content", style={"margin-left": "19rem", "padding": "2rem"})

app.layout = html.Div([dcc.Location(id="url"), sidebar, content])

# --- CALLBACKS: ĐIỀU HƯỚNG ---

@app.callback(Output("page-content", "children"), [Input("url", "pathname")])
def render_page_content(pathname):
    if pathname == "/" or pathname == "/overview":
        return render_overview()
    elif pathname == "/arima":
        return render_arima()
    elif pathname == "/capm":
        return render_capm()
    elif pathname == "/portfolio":
        return render_portfolio()
    # Mặc định về trang overview
    return render_overview()

# --- LOGIC CHI TIẾT TỪNG TRANG ---

# 1. OVERVIEW (CẬP NHẬT TÍNH NĂNG BOLLINGER BANDS)
def render_overview():
    return html.Div([
        html.H2("Tổng quan Giá & Phân tích Kỹ thuật", className="text-primary mb-3"),
        html.P("Biểu đồ nến tích hợp Dải Bollinger (Bollinger Bands) để nhận diện xu hướng và biến động.", className="text-muted"),
        dbc.Card(dbc.CardBody(dcc.Loading(dcc.Graph(id="overview-chart", style={"height": "70vh"}))), className="shadow-sm")
    ])

@app.callback(Output("overview-chart", "figure"), Input("ticker-dropdown", "value"))
def update_overview_chart(ticker):
    if not ticker: return go.Figure()
    df = load_stock_data(ticker)
    if df is None: return go.Figure()
    
    # Sắp xếp dữ liệu
    df = df.sort_values('date')

    # --- TÍNH TOÁN CHỈ BÁO KỸ THUẬT (BONUS FEATURE) ---
    # Tính Bollinger Bands (SMA 20, std 2)
    df['SMA_20'] = df['close'].rolling(window=20).mean()
    df['std_dev'] = df['close'].rolling(window=20).std()
    df['BB_Upper'] = df['SMA_20'] + 2 * df['std_dev']
    df['BB_Lower'] = df['SMA_20'] - 2 * df['std_dev']

    fig = go.Figure()
    
    # 1. Vẽ biểu đồ nến
    fig.add_trace(go.Candlestick(
        x=df['date'], 
        open=df['open'], high=df['high'], low=df['low'], close=df['close'], 
        name='Giá (OHLC)'
    ))

    # 2. Vẽ Bollinger Bands
    fig.add_trace(go.Scatter(
        x=df['date'], y=df['BB_Upper'],
        line=dict(color='rgba(173, 216, 230, 0.5)', width=1),
        name='Bollinger Upper', hoverinfo='skip'
    ))
    fig.add_trace(go.Scatter(
        x=df['date'], y=df['BB_Lower'],
        line=dict(color='rgba(173, 216, 230, 0.5)', width=1),
        fill='tonexty', # Tô màu vùng giữa Upper và Lower
        fillcolor='rgba(173, 216, 230, 0.1)',
        name='Bollinger Lower', hoverinfo='skip'
    ))
    fig.add_trace(go.Scatter(
        x=df['date'], y=df['SMA_20'],
        line=dict(color='orange', width=1.5, dash='dot'),
        name='SMA 20 (Xu hướng)'
    ))
    
    # --- XỬ LÝ RANGEBREAKS (Ẩn ngày nghỉ) ---
    dt_all = pd.date_range(start=df['date'].iloc[0], end=df['date'].iloc[-1])
    missing_dates = dt_all.difference(df['date'])
    dt_breaks = missing_dates.strftime("%Y-%m-%d").tolist()

    fig.update_layout(
        title=f"Diễn biến giá {ticker} (với Bollinger Bands)",
        xaxis_rangeslider_visible=False,
        template="plotly_white",
        yaxis_title="VND",
        legend=dict(orientation="h", y=1.02, x=0.5, xanchor="center"),
        xaxis={
            'type': 'date',
            'rangebreaks': [dict(values=dt_breaks)]
        }
    )
    return fig

# 2. ARIMA (Dự báo)
def render_arima():
    return html.Div([
        html.H2("Dự báo Xu hướng (ARIMA)", className="text-primary mb-3"),
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("Dự báo Tháng Kế tiếp", className="fw-bold"),
                    dbc.CardBody(id="arima-stats", className="text-center")
                ], color="light", className="h-100 shadow-sm")
            ], width=3),
            dbc.Col([dbc.Card(dbc.CardBody(dcc.Graph(id="arima-chart")), className="shadow-sm")], width=9)
        ])
    ])

@app.callback(
    [Output("arima-chart", "figure"), Output("arima-stats", "children")],
    Input("ticker-dropdown", "value")
)
def update_arima_tab(ticker):
    if not ticker: return go.Figure(), "Chưa chọn mã."
    df_monthly = load_returns_data('monthly')
    df_forecast = load_forecast_result(ticker)
    
    if df_monthly is None or ticker not in df_monthly.columns or df_forecast is None:
        return go.Figure(), html.Div("Chưa có dữ liệu dự báo. Vui lòng chạy 03_arima_forecasting.py trước.", className="text-danger")
    
    hist_data = df_monthly[ticker].tail(24)
    pred_val = df_forecast['Forecast_Return'].iloc[0]
    conf_lower = df_forecast['Conf_Lower'].iloc[0]
    conf_upper = df_forecast['Conf_Upper'].iloc[0]
    pred_date = df_forecast['Date'].iloc[0]
    model_order = df_forecast['Model_Order'].iloc[0]

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hist_data.index, y=hist_data.values, mode='lines+markers', name='Lịch sử', line=dict(color='#3498db')))
    fig.add_trace(go.Scatter(x=[hist_data.index[-1], pd.to_datetime(pred_date)], y=[hist_data.values[-1], pred_val], mode='lines+markers', name='Dự báo', line=dict(color='#e74c3c', dash='dot')))
    fig.add_trace(go.Scatter(x=[pd.to_datetime(pred_date), pd.to_datetime(pred_date)], y=[conf_lower, conf_upper], mode='lines', name='Khoảng tin cậy (95%)', line=dict(color='gray', width=3), hoverinfo='y'))
    fig.update_layout(title=f"Mô hình Time-Series: {model_order}", template="plotly_white", yaxis_title="Lợi suất Tháng")
    
    color_class = "text-success" if pred_val > 0 else "text-danger"
    stats_content = [
        html.H3(f"{pred_val*100:.2f}%", className=f"display-5 {color_class}"),
        html.P(f"Kỳ dự báo: {pred_date}", className="text-muted"),
        html.Hr(),
        html.Div([html.Span("Biên độ: ", className="fw-bold"), f"{conf_lower*100:.2f}% ~ {conf_upper*100:.2f}%"])
    ]
    return fig, stats_content

# 3. CAPM (Bar Chart)
def render_capm():
    df_capm = load_capm_results()
    table = dbc.Table.from_dataframe(df_capm, striped=True, bordered=True, hover=True, size='sm', className="text-center") if not df_capm.empty else "No Data"

    return html.Div([
        html.H2("Mô hình CAPM & Phân tích Beta", className="text-primary mb-3"),
        dbc.Row([
            dbc.Col([dbc.Card(dbc.CardBody(dcc.Graph(id="capm-chart")), className="shadow-sm mb-3")], width=7),
            dbc.Col([dbc.Card([dbc.CardHeader("Bảng chỉ số Beta (Độ nhạy)", className="bg-info text-white"), dbc.CardBody(html.Div(table, style={"maxHeight": "500px", "overflowY": "scroll"}))], className="shadow-sm")], width=5)
        ])
    ])

@app.callback(Output("capm-chart", "figure"), Input("ticker-dropdown", "value"))
def update_capm_chart(ticker):
    if not ticker: return go.Figure()
    df_monthly = load_returns_data('monthly')
    if df_monthly is None or ticker not in df_monthly.columns: return go.Figure()
    
    df_vis = df_monthly[['VNINDEX', ticker]].tail(12).copy() * 100
    
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df_vis.index, y=df_vis['VNINDEX'], name='VNINDEX', marker_color='rgba(189, 195, 199, 0.7)'))
    fig.add_trace(go.Bar(x=df_vis.index, y=df_vis[ticker], name=ticker, marker_color='#2c3e50'))
    
    fig.update_layout(
        title=f"So sánh biến động 12 tháng: {ticker} vs VNINDEX", 
        yaxis_title="Lợi suất (%)", 
        barmode='group', 
        template="plotly_white", 
        legend=dict(orientation="h", y=1.02, x=1)
    )
    return fig

# 4. PORTFOLIO (Details + Chart)
def render_portfolio():
    return html.Div([
        html.H2("Hiệu quả Danh mục Đầu tư", className="text-primary mb-3"),
        html.P("So sánh nhóm Cổ phiếu Ổn định (Low Beta) và Mạo hiểm (High Beta).", className="text-muted"),
        
        dcc.Loading(html.Div(id="portfolio-details", className="mb-4")),
        
        dbc.Card(dbc.CardBody(dcc.Loading(dcc.Graph(id="portfolio-chart"))), className="shadow-sm")
    ])

@app.callback(
    [Output("portfolio-chart", "figure"), Output("portfolio-details", "children")],
    Input("url", "pathname")
)
def update_portfolio_chart(pathname):
    if pathname != "/portfolio": return go.Figure(), html.Div()
    
    df_daily = load_returns_data('daily')
    df_capm = load_capm_results()
    
    if df_daily is None or df_capm.empty: return go.Figure(), html.Div("Thiếu dữ liệu.")
    
    try:
        df_sorted = df_capm.sort_values(by='Beta')
        valid_tickers = df_daily.columns.tolist()
        
        stable_group = df_sorted[df_sorted['Ticker'].isin(valid_tickers)].head(5)
        risky_group = df_sorted[df_sorted['Ticker'].isin(valid_tickers)].tail(5)
        
        stable_tickers = stable_group['Ticker'].tolist()
        risky_tickers = risky_group['Ticker'].tolist()

        if not stable_tickers or not risky_tickers: return go.Figure(), html.Div("Không đủ mã để tạo danh mục.")

        details_ui = dbc.Row([
            dbc.Col([dbc.Card([
                dbc.CardHeader("🟦 Nhóm An toàn (Low Beta)", className="bg-primary text-white small"),
                dbc.CardBody([html.Div([dbc.Badge(f"{r['Ticker']} ({r['Beta']:.2f})", color="primary", className="me-2 mb-2 p-2") for _, r in stable_group.iterrows()])])
            ], className="h-100 shadow-sm")], width=6),
            dbc.Col([dbc.Card([
                dbc.CardHeader("🟥 Nhóm Mạo hiểm (High Beta)", className="bg-danger text-white small"),
                dbc.CardBody([html.Div([dbc.Badge(f"{r['Ticker']} ({r['Beta']:.2f})", color="danger", className="me-2 mb-2 p-2") for _, r in risky_group.iterrows()])])
            ], className="h-100 shadow-sm")], width=6),
        ])

        df_cum = pd.DataFrame({
            'Nhóm An toàn (Low Beta)': (1 + df_daily[stable_tickers].mean(axis=1)).cumprod() * 100,
            'Nhóm Mạo hiểm (High Beta)': (1 + df_daily[risky_tickers].mean(axis=1)).cumprod() * 100,
            'VNINDEX': (1 + df_daily['VNINDEX']).cumprod() * 100
        })
        
        fig = px.line(df_cum, x=df_cum.index, y=df_cum.columns, title="Giả lập Tăng trưởng Tài sản (Vốn gốc: 100)", labels={'value': 'Giá trị Tài sản', 'variable': 'Danh mục'})
        
        color_map = {'Nhóm An toàn (Low Beta)': '#0d6efd', 'Nhóm Mạo hiểm (High Beta)': '#dc3545', 'VNINDEX': '#198754'}
        for trace in fig.data:
            if trace.name in color_map: trace.line.color = color_map[trace.name]
            
        fig.update_layout(template="plotly_white", hovermode="x unified")
        return fig, details_ui

    except Exception as e:
        logger.error(f"Lỗi Portfolio: {e}")
        return go.Figure(), html.Div(f"Lỗi xử lý: {e}")

# --- CHẠY APP ---
if __name__ == "__main__":
    app.run(debug=True, port=8050)