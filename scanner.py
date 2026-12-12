import os
import pandas as pd
import yfinance as yf
from datetime import datetime, timezone, timedelta

INPUT_FILE = "Stocks.txt"
OUTPUT_DIR = "docs"
HTML_OUTPUT_FILE = os.path.join(OUTPUT_DIR, "index.html")
CSV_OUTPUT_FILE = os.path.join(OUTPUT_DIR, "weekly_52w_high_results.csv")

def load_stocks(filename=INPUT_FILE):
    if not os.path.exists(filename):
        filename = filename.lower()
    if not os.path.exists(filename):
        return []

    with open(filename, "r", encoding="utf-8") as f:
        raw_content = f.read()

    raw_symbols = [
        line.strip().upper().replace("NSE:", "")
        for line in raw_content.replace(",", "\n").splitlines()
        if line.strip()
    ]

    seen = set()
    stocks = []
    for sym in raw_symbols:
        clean_sym = sym.replace(".NS", "").replace(".BO", "")
        if clean_sym and clean_sym not in seen:
            seen.add(clean_sym)
            formatted = sym if (sym.endswith(".NS") or sym.endswith(".BO")) else f"{sym}.NS"
            stocks.append(formatted)
    return stocks

def get_tradingview_weekly_url(symbol):
    domain = "https://tradingview.com"
    path = "/chart/"
    if symbol.endswith(".BO"):
        clean = symbol.replace(".BO", "")
        return domain + path + "?symbol=BSE%3A" + clean + "&interval=1W"
    clean = symbol.replace(".NS", "")
    return domain + path + "?symbol=NSE%3A" + clean + "&interval=1W"

def generate_html_report(df, update_time):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    rows_html = ""
    if not df.empty:
        for _, row in df.iterrows():
            rows_html += f"""
            <tr>
                <td><a href="{row['TradingView_URL']}" target="_blank" class="stock-link">{row['Stock']}</a></td>
                <td>₹{row['Current Price']}</td>
                <td class="gain">+{row['8-Week Gain (%)']}%</td>
                <td>{row['From High (%)']}%</td>
                <td class="high-val">₹{row['52W High']}</td>
            </tr>
            """

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Weekly 52W High Consolidation Scanner</title>
    <style>
        body {{ font-family: Arial, sans-serif; background-color: #f4f6f9; padding: 15px; margin: 0; }}
        .container {{ max-width: 1000px; margin: auto; }}
        h2 {{ color: #0f172a; margin-bottom: 5px; }}
        .meta {{ color: #64748b; font-size: 13px; margin-bottom: 15px; }}
        .table-wrap {{ overflow-x: auto; background: #fff; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ padding: 12px 14px; text-align: left; border-bottom: 1px solid #e2e8f0; white-space: nowrap; }}
        th {{ background-color: #1e293b; color: #ffffff; }}
        tr:hover {{ background-color: #f1f5f9; }}
        .stock-link {{ color: #2563eb; font-weight: bold; text-decoration: none; }}
        .gain {{ color: #16a34a; font-weight: bold; }}
        .high-val {{ color: #0f172a; font-weight: bold; }}
    </style>
</head>
<body>
    <div class="container">
        <h2>Weekly 52-Week High Consolidation Scanner</h2>
        <div class="meta">Last Updated: {update_time} | Total Matches: {len(df)} | Stock par click karke Weekly Chart dekhein</div>
        <div class="table-wrap">
            <table>
                <thead>
                    <tr>
                        <th>Stock Name</th>
                        <th>Price</th>
                        <th>8W Gain</th>
                        <th>From 52W High</th>
                        <th>52W High</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html if rows_html else '<tr><td colspan="5">Aaj koi stock match nahi hua.</td></tr>'}
                </tbody>
            </table>
        </div>
    </div>
</body>
</html>
"""
    with open(HTML_OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(html_content)

def run_scanner():
    stocks = load_stocks(INPUT_FILE)
    selected_stocks = []

    for symbol in stocks:
        try:
            df = yf.download(symbol, period="1y", interval="1wk", progress=False)
            if df is None or len(df) < 15:
                continue
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            close = df["Close"].squeeze()
            high = df["High"].squeeze()
            low = df["Low"].squeeze()
            volume = df["Volume"].squeeze()

            current_price = float(close.iloc[-1])
            low_8w = float(low.iloc[-8:].min())
            gain_pct = ((current_price - low_8w) / low_8w) * 100

            high_52w = float(high.max())
            dist_from_high = ((high_52w - current_price) / high_52w) * 100

            recent_vol = float(volume.iloc[-4:].mean())
            avg_vol = float(volume.iloc[-12:].mean())

            if gain_pct >= 15 and dist_from_high <= 5 and recent_vol > avg_vol:
                clean_name = symbol.replace(".NS", "").replace(".BO", "")
                selected_stocks.append({
                    "Stock": clean_name,
                    "Current Price": round(current_price, 2),
                    "8-Week Gain (%)": round(gain_pct, 2),
                    "From High (%)": round(dist_from_high, 2),
                    "52W High": round(high_52w, 2),
                    "TradingView_URL": get_tradingview_weekly_url(symbol),
                })
        except Exception:
            pass

    result_df = pd.DataFrame(selected_stocks)
    if not result_df.empty:
        result_df = result_df.sort_values(by="From High (%)", ascending=True)
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        result_df.to_csv(CSV_OUTPUT_FILE, index=False)

    ist = timezone(timedelta(hours=5, minutes=30))
    now_str = datetime.now(ist).strftime("%d %b %Y, %I:%M %p IST")
    generate_html_report(result_df, now_str)

if __name__ == "__main__":
    run_scanner()
