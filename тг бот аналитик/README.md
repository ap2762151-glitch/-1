# Channel Analytics Bot (Phase 1+2+3)

## Setup
1. Create and fill `.env` based on `.env.example`.
   - Required: `BOT_TOKEN`
   - Telethon (optional real parsing): `USE_TELETHON=true`, `API_ID`, `API_HASH`
   - Payments (Phase 2): `YUKASSA_SHOP_ID`, `YUKASSA_SECRET_KEY`
2. Install deps:
```bash
python -m venv .venv
. .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
```

## Run
```bash
python -m tg_analytics_bot.app
```

## Features
- Free short report: `/analyze` → send @username or t.me link
  - Shows subscribers, ER (or “-” с пояснением), views, best times, top posts
  - Uses real data via Telethon (if enabled) or demo data otherwise
  - Caching: repeats within ~10 minutes use cached result
- Paid PDF report:
  - After /analyze press “Скачать PDF (спишется 1 отчет)”
  - Requires 1 credit (buy via `/buy` or use test grant button)
- Payments (YooKassa): `/buy` → select a package; “Проверить оплату” after paying

## Notes
- Telethon asks for a phone/code on first run if `USE_TELETHON=true`.
- Growth for 30 days is shown as “-” with a note until history is collected.
- ER shows “-” with a note if posts/views/subscribers are insufficient.
