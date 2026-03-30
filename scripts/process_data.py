"""
process_data.py
---------------
Queries the latest fact_sales rows and sends a Telegram alert
for every transaction whose net_amount exceeds HIGH_VALUE_THRESHOLD.
"""

import os
import logging

import psycopg2
import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

DB = {
    "host":     os.getenv("POSTGRES_HOST",     "postgres"),
    "port":     int(os.getenv("POSTGRES_PORT", "5432")),
    "dbname":   os.getenv("POSTGRES_DB",       "sales_db"),
    "user":     os.getenv("POSTGRES_USER",     "sales_user"),
    "password": os.getenv("POSTGRES_PASSWORD", "sales_pass"),
}

THRESHOLD     = float(os.getenv("HIGH_VALUE_THRESHOLD", "1000"))
BOT_TOKEN     = os.getenv("TELEGRAM_BOT_TOKEN", "")
CHAT_ID       = os.getenv("TELEGRAM_CHAT_ID",   "")
TELEGRAM_URL  = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

QUERY = """
    SELECT
        fs.order_id,
        fs.transaction_date,
        dc.name            AS customer_name,
        dp.product_name,
        dp.category,
        ds.store_name,
        fs.quantity,
        fs.unit_price,
        fs.discount_pct,
        fs.net_amount,
        fs.payment_method,
        fs.status
    FROM sales.fact_sales fs
    JOIN sales.dim_customers dc ON dc.customer_id = fs.customer_id
    JOIN sales.dim_products  dp ON dp.product_id  = fs.product_id
    JOIN sales.dim_stores    ds ON ds.store_id    = fs.store_id
    WHERE fs.net_amount       >= %(threshold)s
      AND fs.transaction_date >= NOW() - INTERVAL '3 hours'
    ORDER BY fs.net_amount DESC
    LIMIT 50;
"""


def _send(text: str):
    """Fire a Telegram message; log errors but don't raise."""
    if not BOT_TOKEN or not CHAT_ID:
        log.warning("TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID not set — skipping.")
        return
    try:
        r = requests.post(TELEGRAM_URL,
                          json={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"},
                          timeout=10)
        if not r.ok:
            log.error("Telegram %s: %s", r.status_code, r.text)
    except Exception as e:
        log.error("Telegram send failed: %s", e)


def process_high_value_transactions():
    """Fetch high-value rows from the last 3 h and alert via Telegram."""
    conn = psycopg2.connect(**DB)
    cur  = conn.cursor()
    cur.execute(QUERY, {"threshold": THRESHOLD})
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description]
    cur.close()
    conn.close()

    if not rows:
        log.info("No high-value transactions found in the last 3 hours.")
        return 0

    log.info("Found %d high-value transaction(s) ≥ $%.2f", len(rows), THRESHOLD)

    # ── Summary alert ──────────────────────────────────────────────────────
    _send(
        f"🚨 <b>High-Value Sales Alert</b>\n"
        f"Found <b>{len(rows)}</b> transaction(s) ≥ ${THRESHOLD:,.2f} "
        f"in the last 3 hours."
    )

    # ── One alert per transaction ──────────────────────────────────────────
    for row in rows:
        r = dict(zip(cols, row))
        _send(
            f"💰 <b>High-Value Transaction</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"🆔 Order:     <code>{r['order_id']}</code>\n"
            f"📅 Date:      {r['transaction_date'].strftime('%Y-%m-%d %H:%M')}\n"
            f"👤 Customer:  {r['customer_name']}\n"
            f"📦 Product:   {r['product_name']} ({r['category']})\n"
            f"🏪 Store:     {r['store_name']}\n"
            f"🔢 Qty:       {r['quantity']}  ✂️ Disc: {r['discount_pct']}%\n"
            f"💵 Net:       <b>${r['net_amount']:,.2f}</b>\n"
            f"💳 Payment:   {r['payment_method']}\n"
            f"📊 Status:    {r['status']}"
        )

    return len(rows)


if __name__ == "__main__":
    process_high_value_transactions()
