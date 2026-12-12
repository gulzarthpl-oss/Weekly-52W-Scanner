import os
import webbrowser
import pandas as pd
import yfinance as yf

# ==============================================================================
# Scanner Name: weekly_52w_high_consolidation.py
# Purpose: Weekly Timeframe par 8-Week Momentum + 52-Week High ke paas 
#          Tight Consolidation wale stocks ko dhoondhna (TradingView Link ke saath)
# ==============================================================================

INPUT_FILE = "Stocks.txt"
CSV_OUTPUT_FILE = "weekly_52w_high_results.csv"
HTML_OUTPUT_FILE = "Weekly_52W_High_Consolidation.html"


def load_stocks(filename=INPUT_FILE):
    """Same folder mein rakhi Stocks.txt (ya stocks.txt) se symbols load karta hai."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(script_dir, filename)

    # Agar capital 'Stocks.txt' na mile toh lowercase 'stocks.txt' check karein
    if not os.path.exists(file_path):
        alt_path = os.path.join(script_dir, filename.lower())
        if os.path.exists(alt_path):
            file_path = alt_path
        else:
            print(f"Error: '{filename}' file nahi mili! Kripya pehle file banayein.")
            return []

    with open(file_path, "r", encoding="utf-8") as f:
        raw_content = f.read()

    raw_symbols = [
        line.strip().upper().replace("NSE:", "")
        for line in raw_content.replace(",", "\n").splitlines()
        if line.strip()
    ]

    # Duplicate hatayein aur '.NS' lagayein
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
    """NSE/BSE stock ke liye direct Weekly TradingView Chart URL banata hai."""
    if symbol.endswith(".BO"):
        clean = symbol.replace(".BO", "")
        return f"https://www.tradingview.com/chart/?symbol=BSE%3A{clean}&interval=1W"
    clean = symbol.replace(".NS", "")
    return f"https://www.tradingview.com/chart/?symbol=NSE%3A{clean}&interval=1W"


def generate_html_report(df, filename=HTML_OUTPUT_FILE):
    """Clickable HTML report banata hai jismein Stock Name par click karke Weekly chart khulta hai."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    report_path = os.path.join(script_dir, filename)

    rows_html = ""
    for _, row in df.iterrows():
        rows_html += f"""
        <tr>
            <td><a href="{row['TradingView_URL']}" target="_blank" class="stock-link">{row['Stock']}</a></td>
            <td>{row['Current Price']}</td>
            <td class="gain">+{row['8-Week Gain (%)']}%</td>
            <td>{row['From High (%)']}%</td>
            <td class="high-val">{row['52W High']}</td>
        </tr>
        """

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Weekly 52W High Consolidation Scanner</title>
    <style>
        body {{ font-family: Arial, sans-serif; background-color: #f4f6f9; padding: 20px; }}
        h2 {{ color: #0f172a; margin-bottom: 5px; }}
        p {{ color: #475569; margin-top: 0; }}
        table {{ width: 100%; border-collapse: collapse; background: #fff; box-shadow: 0 2px 8px rgba(0,0,0,0.08); border-radius: 8px; overflow: hidden; }}
        th, td {{ padding: 12px 15px; text-align: left; border-bottom: 1px solid #e2e8f0; }}
        th {{ background-color: #1e293b; color: #ffffff; }}
        tr:hover {{ background-color: #f1f5f9; }}
        .stock-link {{ color: #2563eb; font-weight: bold; text-decoration: none; font-size: 15px; }}
        .stock-link:hover {{ text-decoration: underline; color: #1d4ed8; }}
        .gain {{ color: #16a34a; font-weight: bold; }}
        .high-val {{ color: #0f172a; font-weight: bold; }}
    </style>
</head>
<body>
    <h2>Weekly 52-Week High Consolidation Scanner</h2>
    <p>Kisi bhi <b>Stock Name</b> par click karein uska direct <b>Weekly TradingView Chart</b> kholne ke liye:</p>
    <table>
        <thead>
            <tr>
                <th>Stock Name (Click for Weekly Chart)</th>
                <th>Current Price</th>
                <th>8-Week Gain (%)</th>
                <th>Distance from 52W High</th>
                <th>52-Week High (Breakout Level)</th>
            </tr>
        </thead>
        <tbody>
            {rows_html}
        </tbody>
    </table>
</body>
</html>
"""
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    return report_path


def run_scanner():
    stocks = load_stocks(INPUT_FILE)
    if not stocks:
        return

    print(f"Kul {len(stocks)} stocks load kiye gaye hain. Weekly scanning shuru ho rahi hai...\n")
    selected_stocks = []

    for symbol in stocks:
        try:
            # Pichhle 1 saal ka Weekly data download karein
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

            # 1. Pichhle 8 hafton ke nichle star se kam se kam 15% ki tezi
            low_8w = float(low.iloc[-8:].min())
            gain_pct = ((current_price - low_8w) / low_8w) * 100

            # 2. Apne 52-Week High se 5% ke andar consolidation
            high_52w = float(high.max())
            dist_from_high = ((high_52w - current_price) / high_52w) * 100

            # 3. Volume check (haal ke 4 hafton ka volume > pichhle 12 hafton ka ausat volume)
            recent_vol = float(volume.iloc[-4:].mean())
            avg_vol = float(volume.iloc[-12:].mean())

            if gain_pct >= 15 and dist_from_high <= 5 and recent_vol > avg_vol:
                clean_name = symbol.replace(".NS", "").replace(".BO", "")
                tv_url = get_tradingview_weekly_url(symbol)
                selected_stocks.append({
                    "Stock": clean_name,
                    "Current Price": round(current_price, 2),
                    "8-Week Gain (%)": round(gain_pct, 2),
                    "From High (%)": round(dist_from_high, 2),
                    "52W High": round(high_52w, 2),
                    "TradingView_URL": tv_url,
                })
                print(f"[MATCH] {clean_name} mil gaya! -> {tv_url}")

        except Exception:
            pass

    print("\n" + "=" * 60)
    if selected_stocks:
        result_df = pd.DataFrame(selected_stocks)
        print("=== Weekly 52W High Consolidation Wale Mazboot Stocks ===")
        display_cols = ["Stock", "Current Price", "8-Week Gain (%)", "From High (%)", "52W High", "TradingView_URL"]
        print(result_df[display_cols].to_string(index=False))

        # Result ko CSV file mein save karein
        script_dir = os.path.dirname(os.path.abspath(__file__))
        csv_path = os.path.join(script_dir, CSV_OUTPUT_FILE)
        result_df.to_csv(csv_path, index=False)
        print(f"\nCSV save ho gayi: {CSV_OUTPUT_FILE}")

        # Clickable HTML report banayein aur browser mein kholein
        html_path = generate_html_report(result_df, HTML_OUTPUT_FILE)
        print(f"Clickable Weekly Chart report ban gayi hai: {HTML_OUTPUT_FILE}")
        webbrowser.open(f"file://{html_path}")
    else:
        print("Is condition par aaj koi stock nahi mila.")


if __name__ == "__main__":
    run_scanner()
