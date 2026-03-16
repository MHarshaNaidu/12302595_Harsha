
from flask import Flask, render_template
import sqlite3
import os

app = Flask(__name__, template_folder="templates")

DB_NAME = "model_portfolio.db"


def create_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS client_holdings (
            client_id TEXT,
            fund_id TEXT,
            fund_name TEXT,
            current_value REAL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS model_funds (
            fund_id TEXT,
            fund_name TEXT,
            allocation_pct REAL
        )
    """)

    # Only insert data if tables are empty
    cursor.execute("SELECT COUNT(*) FROM client_holdings")
    if cursor.fetchone()[0] == 0:
        cursor.executemany("INSERT INTO client_holdings VALUES (?,?,?,?)", [
            ("C001", "F001", "HDFC Large Cap Fund",  150000),
            ("C001", "F002", "ICICI Midcap Fund",     80000),
            ("C001", "F003", "SBI Small Cap Fund",    50000),
            ("C001", "F004", "Axis Flexi Cap Fund",   70000),
            ("C001", "F005", "Kotak Debt Fund",       50000),
        ])

    cursor.execute("SELECT COUNT(*) FROM model_funds")
    if cursor.fetchone()[0] == 0:
        cursor.executemany("INSERT INTO model_funds VALUES (?,?,?)", [
            ("F001", "HDFC Large Cap Fund",  40.0),
            ("F002", "ICICI Midcap Fund",    20.0),
            ("F003", "SBI Small Cap Fund",   10.0),
            ("F004", "Axis Flexi Cap Fund",  20.0),
            ("F005", "Kotak Debt Fund",      10.0),
        ])

    conn.commit()
    conn.close()


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def calculate_rebalance():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM client_holdings WHERE client_id='C001'")
    holdings = cursor.fetchall()

    cursor.execute("SELECT * FROM model_funds")
    model = cursor.fetchall()

    conn.close()

    total_value = sum([h["current_value"] for h in holdings])
    model_dict = {m["fund_id"]: m["allocation_pct"] for m in model}

    results = []
    total_buy = 0
    total_sell = 0

    for h in holdings:
        fund_id = h["fund_id"]
        value = h["current_value"]
        current_pct = (value / total_value) * 100

        if fund_id in model_dict:
            target_pct = model_dict[fund_id]
            drift = target_pct - current_pct
            amount = drift / 100 * total_value

            if amount > 0:
                action = "BUY"
                total_buy += amount
            else:
                action = "SELL"
                total_sell += abs(amount)
        else:
            action = "REVIEW"
            target_pct = "-"
            amount = value

        results.append({
            "fund": h["fund_name"],
            "current_pct": round(current_pct, 2),
            "target_pct": target_pct,
            "action": action,
            "amount": round(abs(amount), 2)
        })

    fresh_money = total_buy - total_sell

    return results, total_buy, total_sell, fresh_money


@app.route("/")
def dashboard():
    results, buy, sell, fresh = calculate_rebalance()
    return render_template(
        "dashboard.html",
        results=results,
        buy=round(buy, 2),
        sell=round(sell, 2),
        fresh=round(fresh, 2)
    )


if __name__ == "__main__":
    create_db()  # Auto-create DB on startup
    app.run(debug=True)
