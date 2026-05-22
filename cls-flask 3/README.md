# CLS CashFlow CRM
### Stop Chasing Payments — Built for Sri Lankan SMEs

---

## Deploy to Netlify (Step-by-Step)

### Step 1 — Push to GitHub
1. Create a free account at **github.com**
2. Create a new repository (call it `cls-cashflow`)
3. Upload all these project files into it

### Step 2 — Connect to Netlify
1. Go to **netlify.com** → Sign up free → **Add new site**
2. Choose **Import from Git** → Select your GitHub repository
3. Netlify auto-detects settings from `netlify.toml`
4. Click **Deploy site** — done. Every push to GitHub re-deploys automatically.

---

## Set Up the Database (Supabase — Free, 5 mins)

Netlify is serverless — each request is independent, so you need a real database.

### Step 1 — Create Supabase project
1. Go to **supabase.com** → Sign up → **New Project**
2. Choose a name (e.g. `cls-cashflow`) and a strong password
3. Wait ~2 minutes for the project to start

### Step 2 — Create the database table
1. In Supabase → **SQL Editor** → **New Query**
2. Open `supabase_schema.sql` from this project
3. Copy the contents → paste into Supabase → click **Run**

### Step 3 — Get your API keys
Supabase → **Settings** → **API**:
- **Project URL** → your `SUPABASE_URL`
- **service_role** key → your `SUPABASE_SERVICE_KEY`

---

## Set Up Stripe (Payments — Free Account)

### Step 1 — Create Stripe account
Go to **stripe.com** → Sign up

### Step 2 — Get your secret key
Dashboard → **Developers** → **API Keys** → copy the **Secret key** (`sk_live_...`)

### Step 3 — Create 3 subscription products
Dashboard → **Products** → **Add Product** (do this 3 times):

| Product         | Price   | Currency | Billing  |
|-----------------|---------|----------|----------|
| CLS Starter     | 5,500   | LKR      | Monthly  |
| CLS Growth      | 12,500  | LKR      | Monthly  |
| CLS Enterprise  | 15,500  | LKR      | Monthly  |

For each product, copy the **Price ID** (starts with `price_...`)

### Step 4 — Set up Stripe Webhook
Dashboard → **Developers** → **Webhooks** → **Add Endpoint**

- URL: `https://your-site.netlify.app/.netlify/functions/app/stripe/webhook`
- Listen for: `customer.subscription.created`, `customer.subscription.deleted`, `invoice.payment_succeeded`

Copy the **Signing secret** (`whsec_...`)

---

## Add Environment Variables to Netlify

Netlify Dashboard → **Site Settings** → **Environment Variables** → **Add variable**

| Variable                  | Where to get it                              |
|---------------------------|----------------------------------------------|
| `SECRET_KEY`              | Any random 32+ character string              |
| `SUPABASE_URL`            | Supabase → Settings → API → Project URL      |
| `SUPABASE_SERVICE_KEY`    | Supabase → Settings → API → service_role key |
| `STRIPE_SECRET_KEY`       | Stripe → Developers → API Keys               |
| `STRIPE_WEBHOOK_SECRET`   | Stripe → Developers → Webhooks               |
| `STRIPE_PRICE_STARTER`    | Stripe → Products → Starter price ID         |
| `STRIPE_PRICE_GROWTH`     | Stripe → Products → Growth price ID          |
| `STRIPE_PRICE_ENTERPRISE` | Stripe → Products → Enterprise price ID      |

After adding all variables → **Trigger a new deploy** (Deploys tab → Trigger deploy)

---

## Running Locally

```bash
pip install -r requirements.txt
cp .env.example .env        # then fill in your keys
python app.py               # → http://localhost:5000
```

Without Supabase keys, the app runs with in-memory storage (fine for quick testing — users reset on restart).

---

## How Trial & Payment Works

```
Register → 14-day free trial
    ↓ (day 12+)
Warning banner: "X days left — Choose a plan"
    ↓ (day 15)
Redirected to /subscribe — pick Starter, Growth, or Enterprise
    ↓
Click "Pay & Activate" — sent to Stripe's secure hosted checkout page
    ↓
Enter card details on Stripe (card data never touches your server)
    ↓
Payment success → Stripe sends webhook → account activated in Supabase
    ↓
Full access restored
```

---

## Project Files

```
cls-cashflow/
├── netlify.toml              ← Netlify config (do not edit)
├── runtime.txt               ← Python 3.11 for Netlify
├── app.py                    ← Flask app (routes, Stripe, Supabase)
├── requirements.txt          ← Python packages
├── .env.example              ← Environment variable template
├── supabase_schema.sql       ← Run once in Supabase SQL Editor
├── public/index.html         ← Required by Netlify (do not delete)
├── netlify/functions/app.py  ← Serverless wrapper (do not edit)
└── templates/                ← HTML pages (6 files)
```

---

*CLS CashFlow — © 2026 Ceylon Leads System*
