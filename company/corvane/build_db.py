"""Build Corvane's internal SQLite database (synthetic data, deterministic seed).

Tables: plans, merchants, payouts, incidents.
Used by the agentic RAG (project 02) for questions that need structured data,
e.g. "Why is Peakline Fitness's last payout late?" or "How many SEV1 incidents in 2025?"
"""
from __future__ import annotations

import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "corvane.db"

PLANS = [
    # name, card_pct, card_fixed_cents, uptime_sla, urgent_response, live_rps
    ("Standard", 2.9, 30, 99.9, "24 hours", 100),
    ("Growth", 2.7, 30, 99.95, "4 hours", 100),
    ("Enterprise", None, None, 99.99, "15 minutes", 500),
]

MERCHANTS = [
    # id, name, industry, country, plan, account_type, api_version, payout_schedule, kyc_status, created
    ("acct_1PkF7Peak", "Peakline Fitness", "Gym management SaaS", "US", "Growth", "direct", "2026-01-20", "daily", "verified", "2022-03-14"),
    ("acct_1HbV2Harb", "Harbor Veterinary Group", "Veterinary clinics", "US", "Enterprise", "direct", "2025-03-15", "daily", "verified", "2021-08-02"),
    ("acct_1FsT9Fiel", "FieldStack", "Field services SaaS", "CA", "Growth", "direct", "2026-01-20", "weekly", "verified", "2023-01-20"),
    ("acct_1LmN4Lumn", "Lumen Tutoring", "Online education", "GB", "Standard", "direct", "2024-06-01", "daily", "verified", "2023-06-11"),
    ("acct_1QrS8Quil", "Quill & Co Stationery", "E-commerce", "US", "Standard", "connect_express", "2026-01-20", "daily", "past_due", "2026-04-29"),
    ("acct_1TdW3Tide", "Tidewater Charters", "Travel (restricted, approved)", "AU", "Standard", "direct", "2025-03-15", "weekly", "verified", "2024-02-07"),
    ("acct_1NvC6Nova", "NovaCare Telehealth", "Telemedicine (restricted, approved)", "US", "Enterprise", "direct", "2026-01-20", "daily", "verified", "2022-11-30"),
    ("acct_1BrK1Bric", "Brickyard Builders Supply", "B2B supplies", "US", "Growth", "direct", "2025-03-15", "manual", "verified", "2021-05-19"),
    ("acct_1OkL5Oakl", "Oakleaf Salon Software", "Salon booking SaaS platform", "US", "Enterprise", "platform", "2026-01-20", "daily", "verified", "2020-09-01"),
    ("acct_1MpX7Mapl", "Maple Street Bakery", "Restaurant", "CA", "Standard", "connect_custom", "2026-01-20", "daily", "verified", "2025-12-03"),
    ("acct_1SkY2Skye", "Skyward Events", "Event ticketing", "IE", "Growth", "direct", "2025-03-15", "daily", "under_review", "2023-09-22"),
    ("acct_1GrN9Gree", "Greenline Courier", "Logistics", "DE", "Standard", "direct", "2026-01-20", "monthly", "verified", "2024-07-15"),
]

INCIDENTS = [
    # id, start (UTC), duration_min, severity, service, customer_impact, status_page
    ("INC-2025-0311", "2025-03-11 16:20", 24, "SEV2", "Dashboard", "Dashboard login slow in US region; API unaffected", 1),
    ("INC-2025-0612", "2025-06-12 02:45", 38, "SEV2", "Payouts", "Payout creation delayed for EU accounts", 1),
    ("INC-2025-0904", "2025-09-04 13:02", 11, "SEV3", "Search API", "Search results lagged up to 9 minutes", 0),
    ("INC-2025-1118", "2025-11-18 09:14", 52, "SEV1", "ACH", "All new ACH payments failed with api_error (expired partner certificate)", 1),
    ("INC-2026-0127", "2026-01-27 20:31", 17, "SEV2", "API", "Elevated 5xx (2.1%) on POST /v2/payments in us-east", 1),
    ("INC-2026-0312", "2026-03-12 14:05", 167, "SEV2", "Webhooks", "18% of webhook events delayed up to 41 minutes", 1),
    ("INC-2026-0415", "2026-04-15 08:10", 9, "SEV3", "Corvane CLI", "corvane listen disconnecting every few minutes", 0),
    ("INC-2026-0521", "2026-05-21 11:48", 31, "SEV1", "API", "Payment failure rate 7% in EU region (database failover)", 1),
]

FAILURE_CODES = ["account_closed", "no_account", "invalid_account_number"]


def build() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    DB_PATH.unlink(missing_ok=True)
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.executescript(
        """
        CREATE TABLE plans (
            name TEXT PRIMARY KEY,
            card_pct REAL,               -- percent fee on domestic cards (NULL = custom pricing)
            card_fixed_cents INTEGER,    -- fixed fee per card payment in cents
            uptime_sla_pct REAL,         -- monthly API uptime commitment
            urgent_first_response TEXT,  -- support first response for urgent issues
            live_rps_limit INTEGER       -- max live-mode requests/second (Enterprise: up to)
        );
        CREATE TABLE merchants (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            industry TEXT,
            country TEXT,                -- ISO country code
            plan TEXT REFERENCES plans(name),
            account_type TEXT,           -- direct | platform | connect_express | connect_custom
            api_version TEXT,            -- account default Corvane-Version
            payout_schedule TEXT,        -- daily | weekly | monthly | manual
            kyc_status TEXT,             -- verified | past_due | under_review
            created_date TEXT
        );
        CREATE TABLE payouts (
            id TEXT PRIMARY KEY,
            merchant_id TEXT REFERENCES merchants(id),
            amount_cents INTEGER,
            currency TEXT,
            method TEXT,                 -- standard | instant
            status TEXT,                 -- paid | in_transit | pending | failed | canceled
            failure_code TEXT,
            created_date TEXT,
            arrival_date TEXT
        );
        CREATE TABLE incidents (
            id TEXT PRIMARY KEY,
            started_at_utc TEXT,
            duration_minutes INTEGER,
            severity TEXT,               -- SEV1..SEV4
            service TEXT,
            customer_impact TEXT,
            on_status_page INTEGER       -- 1 = shown on public status page
        );
        """
    )
    cur.executemany("INSERT INTO plans VALUES (?,?,?,?,?,?)", PLANS)
    cur.executemany("INSERT INTO merchants VALUES (?,?,?,?,?,?,?,?,?,?)", MERCHANTS)
    cur.executemany("INSERT INTO incidents VALUES (?,?,?,?,?,?,?)", INCIDENTS)

    rng = random.Random(42)
    currency = {"US": "usd", "CA": "cad", "GB": "gbp", "IE": "eur", "DE": "eur", "AU": "aud"}
    today = date(2026, 6, 1)
    # Scenario merchants: automatic payouts stop when the scenario starts (failed payout pauses
    # payouts, risk review and past-due KYC hold them), matching the payouts docs.
    paused_from = {
        "acct_1PkF7Peak": date(2026, 5, 29),
        "acct_1SkY2Skye": date(2026, 5, 26),
        "acct_1QrS8Quil": date(2026, 5, 30),
    }
    n = 0
    for m in MERCHANTS:
        mid, name, country, schedule, kyc, created = m[0], m[1], m[3], m[7], m[8], date.fromisoformat(m[9])
        step = {"daily": 1, "weekly": 7, "monthly": 30, "manual": 10}[schedule]
        d = max(created + timedelta(days=7), today - timedelta(days=45))
        last = paused_from.get(mid, today + timedelta(days=1)) - timedelta(days=1)
        while d <= last:
            n += 1
            amt = rng.randint(80_000, 4_500_000)
            status, failure, arrival = "paid", None, d + timedelta(days=2)
            if (today - d).days <= 2:
                status = "in_transit"
            pid = f"po_{n:05d}{mid[-4:]}"
            cur.execute(
                "INSERT INTO payouts VALUES (?,?,?,?,?,?,?,?,?)",
                (pid, mid, amt, currency[country], "standard", status, failure, d.isoformat(), arrival.isoformat()),
            )
            d += timedelta(days=step)

    # Hand-placed scenarios that the agent must explain by combining DB + docs
    scenarios = [
        # Peakline: failed payout because the bank account was closed
        ("po_90001Peak", "acct_1PkF7Peak", 1_284_500, "usd", "standard", "failed", "account_closed", "2026-05-29", None),
        # Skyward: payouts pending while account is under risk review
        ("po_90002Skye", "acct_1SkY2Skye", 2_310_000, "eur", "standard", "pending", None, "2026-05-26", None),
        # Quill & Co: new Connect Express account, KYC past due -> payouts paused
        ("po_90003Quil", "acct_1QrS8Quil", 64_200, "usd", "standard", "pending", None, "2026-05-30", None),
        # NovaCare: instant payout at the $10,000 max
        ("po_90004Nova", "acct_1NvC6Nova", 1_000_000, "usd", "instant", "paid", None, "2026-05-31", "2026-05-31"),
    ]
    cur.executemany("INSERT INTO payouts VALUES (?,?,?,?,?,?,?,?,?)", scenarios)
    con.commit()
    counts = {t: cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("plans", "merchants", "payouts", "incidents")}
    con.close()
    print(f"Built {DB_PATH} {counts}")


if __name__ == "__main__":
    build()
