-- CLS CashFlow — Supabase Database Schema
-- Run this once in your Supabase project:
-- Dashboard → SQL Editor → New Query → paste this → Run

CREATE TABLE IF NOT EXISTS users (
  id                  UUID        DEFAULT gen_random_uuid() PRIMARY KEY,
  email               TEXT        UNIQUE NOT NULL,
  name                TEXT,
  biz                 TEXT,
  phone               TEXT,
  password_hash       TEXT,
  trial_start         TIMESTAMPTZ DEFAULT NOW(),
  subscribed          BOOLEAN     DEFAULT FALSE,
  plan                TEXT,
  stripe_customer_id  TEXT,
  stripe_sub_id       TEXT,
  created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- Index for fast email lookups (login, webhook matching)
CREATE INDEX IF NOT EXISTS users_email_idx ON users(email);
CREATE INDEX IF NOT EXISTS users_stripe_customer_idx ON users(stripe_customer_id);

-- Done! Your database is ready.
