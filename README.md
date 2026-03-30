# 🛒 Sales Data Pipeline

> An end-to-end data pipeline that auto-generates synthetic sales data, stores it in PostgreSQL, and fires real-time **Telegram alerts** for high-value transactions — all orchestrated by Apache Airflow and running fully in Docker.
---

## 📌 What This Project Does

This pipeline simulates a retail sales backend that runs automatically every **3 hours**:

1. **Generates** realistic sales data — customers, products, stores, and transactions
2. **Stores** everything in a structured PostgreSQL database (dimension + fact tables)
3. **Detects** high-value transactions (≥ $1,000) from the latest batch
4. **Alerts** your Telegram instantly with full transaction details

It's a practical demonstration of a lightweight **ELT pipeline** using modern data engineering tools.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│                  Apache Airflow                     │
│                                                     │
│   [generate_data]  ──────►  [process_data]          │
│   Every 3 hours             High-value alert        │
└────────┬─────────────────────────┬──────────────────┘
         │                         │
         ▼                         ▼
  ┌─────────────┐          ┌──────────────┐
  │  PostgreSQL │          │   Telegram   │
  │             │          │     Bot      │
  │ dim_customers│         └──────────────┘
  │ dim_products │
  │ dim_stores   │
  │ fact_sales   │
  └─────────────┘
```

---

## 📁 Project Structure

```
sales_pipeline/
│
├── docker-compose.yml        # Spins up PostgreSQL + Airflow
├── init.sql                  # Initialises sales_db and sales_user
├── .env.example              # Environment variable template
│
├── dags/
│   └── sales_dag.py          # Airflow DAG — runs every 3 hours
│
└── scripts/
    ├── generate_data.py      # Builds dimension tables + fact table
    └── process_data.py       # Detects and alerts high-value transactions
```

---

## 🔧 Tech Stack

| Tool | Role |
|---|---|
| **Python** | Data generation & processing logic |
| **PostgreSQL** | Data warehouse (dims + fact tables) |
| **Apache Airflow** | Pipeline orchestration & scheduling |
| **Docker Compose** | Container management |
| **Telegram Bot API** | Real-time transaction alerts |
| **Faker** | Synthetic data generation |

---

## 🚀 Getting Started

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running

### 1. Clone the repo

```bash
git clone https://github.com/your-username/sales-pipeline.git
cd sales-pipeline
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in your Telegram credentials:

```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
HIGH_VALUE_THRESHOLD=1000
```

### 3. Start the stack

```bash
# One-time initialisation
docker compose up airflow-init

# Start all services
docker compose up -d
```

### 4. Open the Airflow UI

```
URL:      http://localhost:8080
```

Enable the **`sales_pipeline`** DAG and trigger it manually for the first run. After that, it runs automatically every 3 hours.

---

## 📊 Database Schema

```
sales.dim_customers     sales.dim_products      sales.dim_stores
─────────────────       ──────────────────      ────────────────
customer_id (PK)        product_id (PK)         store_id (PK)
name                    product_name            store_name
email                   category                region
city                    unit_price              store_type
segment

                    sales.fact_sales
                    ────────────────
                    transaction_id (PK)
                    order_id (UNIQUE)
                    transaction_date
                    customer_id (FK)
                    product_id  (FK)
                    store_id    (FK)
                    quantity
                    unit_price
                    discount_pct
                    net_amount
                    payment_method
                    status
```

---

## 📬 Telegram Alert Example

When a transaction exceeds the threshold, you'll receive:

```
🚨 High-Value Sales Alert
Found 3 transaction(s) ≥ $1,000 in the last 3 hours.

💰 High-Value Transaction
━━━━━━━━━━━━━━━━━━━━
🆔 Order:     ORD-A3F92C1B04
📅 Date:      2024-06-15 09:42
👤 Customer:  Sarah Mitchell
📦 Product:   TechCo Laptops Item (Electronics)
🏪 Store:     North Store #3
🔢 Qty: 2     ✂️ Disc: 10%
💵 Net:       $2,880.00
💳 Payment:   Credit Card
📊 Status:    Completed
```

---

## ⚙️ Configuration

| Variable | Description |
|---|---|---|
| `POSTGRES_HOST` | Database host |
| `POSTGRES_DB` | Database name |
| `POSTGRES_USER` | Database user |
| `POSTGRES_PASSWORD` | Database password |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token *(required)* |
| `TELEGRAM_CHAT_ID` | Telegram chat or group ID *(required)* |
| `HIGH_VALUE_THRESHOLD` | Alert threshold in USD |

---


