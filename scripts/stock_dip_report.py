#!/usr/bin/env python3
"""Fetches stocks that have dipped 3%+ in the last 24 hours and emails a report."""

import smtplib
import os
import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import yfinance as yf

RECIPIENT_EMAIL = "jonesben1988@gmail.com"
SENDER_EMAIL = os.environ["GMAIL_SENDER"]
SENDER_PASSWORD = os.environ["GMAIL_APP_PASSWORD"]

# Broad universe: S&P 500 + Nasdaq 100 tickers (sample list; extend as needed)
TICKERS = [
    "AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "GOOG", "TSLA", "BRK-B",
    "UNH", "LLY", "JPM", "V", "XOM", "MA", "JNJ", "PG", "HD", "AVGO", "MRK",
    "CVX", "ABBV", "COST", "PEP", "KO", "ADBE", "WMT", "BAC", "CRM", "MCD",
    "TMO", "CSCO", "ACN", "ABT", "NFLX", "LIN", "DHR", "CMCSA", "DIS", "AMD",
    "IBM", "INTC", "TXN", "QCOM", "INTU", "AMAT", "AMGN", "SBUX", "GE", "CAT",
    "NOW", "ISRG", "SPGI", "GS", "BLK", "AXP", "RTX", "T", "VZ", "NEE",
    "UNP", "DE", "SYK", "PLD", "CI", "ZTS", "MDLZ", "BMY", "GILD", "MMC",
    "ADP", "EOG", "USB", "SO", "MO", "NOC", "D", "DOW", "APD", "ECL",
    "CTSH", "WIT", "INFY", "HCM", "ACN", "WDC", "MU", "LRCX", "KLAC", "MCHP",
    "ON", "SWKS", "QRVO", "MPWR", "ENTG", "WOLF", "SMCI", "ARM", "CRWD", "PANW",
    "ZS", "OKTA", "DDOG", "SNOW", "MDB", "GTLB", "NET", "CFLT", "HUBS", "VEEV",
    "SHOP", "UBER", "LYFT", "ABNB", "DASH", "COIN", "HOOD", "SOFI", "AFRM",
    "PYPL", "SQ", "BLOCK", "ADYEN", "NDAQ", "ICE", "CME", "CBOE",
    "BA", "LMT", "GD", "HII", "LHX", "TDG", "HWM", "SPR",
    "PFE", "MRNA", "BNTX", "REGN", "VRTX", "BIIB", "ILMN", "IQV", "CRL",
    "CVS", "WBA", "MCK", "CAH", "ABC", "ANTM", "HUM", "CNC", "MOH",
    "F", "GM", "STLA", "TM", "HMC", "TSLA",
]

# Deduplicate
TICKERS = list(dict.fromkeys(TICKERS))


def fetch_dips(threshold: float = -3.0):
    dips = []
    data = yf.download(TICKERS, period="2d", interval="1d", progress=False, threads=True)
    closes = data["Close"]

    for ticker in TICKERS:
        try:
            prices = closes[ticker].dropna()
            if len(prices) < 2:
                continue
            prev_close = prices.iloc[-2]
            last_close = prices.iloc[-1]
            pct_change = ((last_close - prev_close) / prev_close) * 100
            if pct_change <= threshold:
                dips.append({
                    "ticker": ticker,
                    "prev_close": round(prev_close, 2),
                    "last_close": round(last_close, 2),
                    "pct_change": round(pct_change, 2),
                })
        except Exception:
            continue

    dips.sort(key=lambda x: x["pct_change"])
    return dips


def build_html(dips, as_of: str) -> str:
    rows = ""
    for d in dips:
        color = "#c0392b" if d["pct_change"] <= -5 else "#e74c3c"
        rows += (
            f"<tr>"
            f"<td style='padding:8px;font-weight:bold'>{d['ticker']}</td>"
            f"<td style='padding:8px;text-align:right'>${d['prev_close']}</td>"
            f"<td style='padding:8px;text-align:right'>${d['last_close']}</td>"
            f"<td style='padding:8px;text-align:right;color:{color};font-weight:bold'>"
            f"{d['pct_change']}%</td>"
            f"</tr>"
        )

    count = len(dips)
    return f"""
<html><body style='font-family:Arial,sans-serif;color:#222'>
<h2 style='color:#2c3e50'>Daily Stock Dip Report</h2>
<p style='color:#555'>As of: <strong>{as_of}</strong></p>
<p>Stocks that have dropped <strong>3% or more</strong> in the last 24 hours: <strong>{count} found</strong></p>
{'<p style="color:#27ae60">No stocks matched the criteria today.</p>' if count == 0 else ''}
{'<table border="0" cellspacing="0" cellpadding="0" style="border-collapse:collapse;width:100%;max-width:600px"><thead><tr style="background:#2c3e50;color:#fff"><th style="padding:10px;text-align:left">Ticker</th><th style="padding:10px;text-align:right">Prev Close</th><th style="padding:10px;text-align:right">Last Close</th><th style="padding:10px;text-align:right">Change</th></tr></thead><tbody>' + rows + '</tbody></table>' if count > 0 else ''}
<br><p style='color:#aaa;font-size:12px'>This report is generated automatically each morning. Data sourced via Yahoo Finance.</p>
</body></html>
"""


def send_email(subject: str, html_body: str):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = SENDER_EMAIL
    msg["To"] = RECIPIENT_EMAIL
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.sendmail(SENDER_EMAIL, RECIPIENT_EMAIL, msg.as_string())


def main():
    as_of = datetime.datetime.utcnow().strftime("%A, %B %d, %Y — %I:%M %p UTC")
    print(f"Fetching dips as of {as_of}...")

    dips = fetch_dips(threshold=-3.0)
    print(f"Found {len(dips)} stocks down 3%+:")
    for d in dips:
        print(f"  {d['ticker']}: {d['pct_change']}%")

    html = build_html(dips, as_of)
    subject = f"📉 Daily Stock Dip Report — {len(dips)} stocks down 3%+ ({datetime.date.today().strftime('%b %d, %Y')})"
    send_email(subject, html)
    print("Email sent successfully.")


if __name__ == "__main__":
    main()
