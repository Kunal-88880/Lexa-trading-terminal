
import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
import json
from pathlib import Path
from datetime import datetime

st.set_page_config(
    page_title="Lexa Trading Terminal",
    page_icon="📈",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: linear-gradient(
        135deg, #252930, #454b55
    );
    color: white;
}
[data-testid="stSidebar"] {
    background: #292e36;
}
h1, h2, h3, p, label {
    color: white !important;
}
[data-testid="stMetricValue"] {
    color: #3498ff;
}
button[kind="primary"] {
    background: #1265d8;
    color: white;
}
button[kind="secondary"] {
    background: #c62828;
    color: white;
}
</style>
""", unsafe_allow_html=True)

DATA_FILE = Path(__file__).resolve().parent / "trading_data.json"

SYMBOLS = {
    "RELIANCE": "RELIANCE.NS",
    "TCS": "TCS.NS",
    "INFY": "INFY.NS",
    "HDFCBANK": "HDFCBANK.NS",
    "SBIN": "SBIN.NS"
}

def new_account():
    return {
        "balance": 100000.0,
        "portfolio": {},
        "history": [],
        "realized": 0.0,
        "prices": {
            "RELIANCE": 1450.0,
            "TCS": 3500.0,
            "INFY": 1650.0,
            "HDFCBANK": 950.0,
            "SBIN": 850.0
        }
    }

def load_data():
    if DATA_FILE.exists():
        try:
            with DATA_FILE.open("r") as file:
                return json.load(file)
        except (OSError, ValueError):
            st.error("Unable to read saved trading data.")
            st.stop()
    return new_account()

def save_data(data):
    temp_file = DATA_FILE.with_suffix(".tmp")
    try:
        with temp_file.open("w") as file:
            json.dump(data, file, indent=4)
        temp_file.replace(DATA_FILE)
        return True
    except OSError:
        st.error("Unable to save trading data.")
        return False

@st.cache_data(ttl=60, show_spinner=False)
def get_market_data(symbol, period, interval):
    try:
        ticker = yf.Ticker(symbol)
        data = ticker.history(
            period=period,
            interval=interval,
            auto_adjust=False,
            timeout=15
        )
        return data.dropna(
            subset=["Open", "High", "Low", "Close"]
        )
    except Exception:
        return pd.DataFrame()

account = load_data()

st.title("LEXA TRADING TERMINAL")
st.caption("Version 1.3 | Market Data & Paper Trading")

st.info(
    "PAPER TRADING ONLY | Yahoo Finance data "
    "may be delayed | No real orders"
)

st.sidebar.header("MARKET WATCH")

stock = st.sidebar.selectbox(
    "Select Stock",
    list(SYMBOLS.keys())
)

timeframe = st.sidebar.selectbox(
    "Chart Timeframe",
    ["5 Minutes", "15 Minutes", "1 Hour", "1 Day"]
)

settings = {
    "5 Minutes": ("5d", "5m"),
    "15 Minutes": ("5d", "15m"),
    "1 Hour": ("1mo", "60m"),
    "1 Day": ("6mo", "1d")
}

period, interval = settings[timeframe]

if st.sidebar.button("REFRESH MARKET DATA"):
    get_market_data.clear()

with st.spinner("Fetching market data..."):
    data = get_market_data(
        SYMBOLS[stock], period, interval
    )

    quotes = {}

    for name in set(account["portfolio"]) | {stock}:
        quote_data = get_market_data(
            SYMBOLS[name], "5d", "5m"
        )

        if not quote_data.empty:
            quotes[name] = {
                "price": float(
                    quote_data["Close"].iloc[-1]
                ),
                "time": str(quote_data.index[-1])
            }

quote = quotes.get(stock)
price = quote["price"] if quote else None

st.subheader(stock + " | NSE")

if price is not None:
    st.metric(
        "Latest Available Market Price",
        f"₹{price:,.2f}"
    )

    st.caption(
        "Quote timestamp: " + quote["time"]
    )
else:
    st.warning(
        "Market price unavailable. "
        "Paper orders are disabled."
    )

if not data.empty:
    fig = go.Figure(
        data=[
            go.Candlestick(
                x=data.index,
                open=data["Open"],
                high=data["High"],
                low=data["Low"],
                close=data["Close"],
                increasing_line_color="#00c853",
                decreasing_line_color="#ff1744",
                name=stock
            )
        ]
    )

    fig.update_layout(
        template="plotly_dark",
        height=500,
        paper_bgcolor="#292e36",
        plot_bgcolor="#292e36",
        xaxis_rangeslider_visible=False,
        margin=dict(l=10, r=10, t=20, b=10),
        yaxis_title="Price (INR)"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )
else:
    st.warning("Chart data unavailable.")

st.divider()
st.subheader("MANUAL ORDER PANEL")

qty = st.number_input(
    "Quantity",
    min_value=1,
    value=1,
    step=1
)

cost = round(qty * price, 2) if price is not None else 0

if price is not None:
    st.write(f"Paper Order Value: ₹{cost:,.2f}")

    st.caption(
        "Simulated execution at the displayed quote. "
        "Actual market execution may differ."
    )

def add_order(order_type, profit=0):
    account["history"].append({
        "Date & Time": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "Stock": stock,
        "Order": order_type,
        "Quantity": qty,
        "Price": price,
        "Value": cost,
        "Realized P/L": round(profit, 2),
        "Quote Time": quote["time"],
        "Source": "Yahoo Finance Paper Trade"
    })

buy, sell = st.columns(2)

with buy:
    if st.button(
        "BUY",
        type="primary",
        use_container_width=True,
        disabled=price is None
    ):
        if cost <= account["balance"]:
            old = account["portfolio"].get(
                stock, {"qty": 0, "avg": 0}
            )

            new_qty = old["qty"] + qty

            new_avg = (
                old["qty"] * old["avg"] + cost
            ) / new_qty

            account["portfolio"][stock] = {
                "qty": new_qty,
                "avg": new_avg
            }

            account["balance"] = round(
                account["balance"] - cost, 2
            )

            account["prices"][stock] = price

            add_order("BUY")

            if save_data(account):
                st.success("Paper buy successful")
            else:
                account = load_data()
        else:
            st.error("Insufficient virtual balance")

with sell:
    if st.button(
        "SELL",
        use_container_width=True,
        disabled=price is None
    ):
        holding = account["portfolio"].get(stock)

        if holding and holding["qty"] >= qty:
            profit = (
                price - holding["avg"]
            ) * qty

            account["balance"] = round(
                account["balance"] + cost, 2
            )

            account["realized"] += profit
            account["prices"][stock] = price

            holding["qty"] -= qty

            if holding["qty"] == 0:
                del account["portfolio"][stock]

            add_order("SELL", profit)

            if save_data(account):
                st.success(
                    f"Paper sell successful. "
                    f"P/L: ₹{profit:,.2f}"
                )
            else:
                account = load_data()
        else:
            st.error("Insufficient shares")

market_value = 0
unrealized = 0
rows = []
missing_quotes = False

for name, holding in account["portfolio"].items():
    item = quotes.get(name)

    if item is None:
        missing_quotes = True

        rows.append({
            "Stock": name,
            "Quantity": holding["qty"],
            "Average Price": round(holding["avg"], 2),
            "Current Price": None,
            "Market Value": None,
            "Profit/Loss": None,
            "Quote Status": "Unavailable"
        })
        continue

    current = item["price"]

    value = current * holding["qty"]

    pnl = (
        current - holding["avg"]
    ) * holding["qty"]

    market_value += value
    unrealized += pnl

    rows.append({
        "Stock": name,
        "Quantity": holding["qty"],
        "Average Price": round(holding["avg"], 2),
        "Current Price": current,
        "Market Value": round(value, 2),
        "Profit/Loss": round(pnl, 2),
        "Quote Status": item["time"]
    })

st.divider()
st.subheader("ACCOUNT DASHBOARD")

c1, c2, c3 = st.columns(3)

c1.metric(
    "Virtual Balance",
    f"₹{account['balance']:,.2f}"
)

c2.metric(
    "Portfolio Value",
    "Unavailable" if missing_quotes
    else f"₹{market_value:,.2f}"
)

c3.metric(
    "Total Profit / Loss",
    "Unavailable" if missing_quotes
    else f"₹{account['realized'] + unrealized:,.2f}"
)

c4, c5, c6 = st.columns(3)

c4.metric(
    "Realized P/L",
    f"₹{account['realized']:,.2f}"
)

c5.metric(
    "Unrealized P/L",
    "Unavailable" if missing_quotes
    else f"₹{unrealized:,.2f}"
)

c6.metric(
    "Total Account Value",
    "Unavailable" if missing_quotes
    else f"₹{account['balance'] + market_value:,.2f}"
)

st.divider()
st.subheader("MY PORTFOLIO")

if rows:
    st.dataframe(
        pd.DataFrame(rows),
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No open positions")

st.subheader("ORDER HISTORY")

if account["history"]:
    history = pd.DataFrame(account["history"])

    st.dataframe(
        history.iloc[::-1],
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download Order History",
        data=history.to_csv(index=False),
        file_name="lexa_order_history.csv",
        mime="text/csv"
    )
else:
    st.info("No orders yet")

st.divider()
st.caption(
    "LEXA | Personal Trading System | "
    "Yahoo Finance | Paper Trading"
)

