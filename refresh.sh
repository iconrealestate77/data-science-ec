#!/bin/bash
# Refreshes the Ecuador data. Cron calls this every day at 06:00,
# but it only does the work if the last refresh was 60+ hours ago (every 3 days).
# Run "./refresh.sh force" to refresh right now.
cd /root/data-science-ec || exit 1
export HF_HUB_DISABLE_PROGRESS_BARS=1
STAMP=/root/.ec_last_refresh
if [ "$1" != "force" ] && [ -f "$STAMP" ]; then
  NOW=$(date +%s)
  LAST=$(cat "$STAMP")
  if [ $((NOW - LAST)) -lt 216000 ]; then
    echo "$(date '+%Y-%m-%d %H:%M') skipped: last refresh was less than 3 days ago"
    exit 0
  fi
fi
echo "$(date '+%Y-%m-%d %H:%M') refresh started"
source venv/bin/activate || exit 1
python collectors/news.py || { echo "news collector failed"; exit 1; }
python -c "import json,sys; sys.exit(0 if json.load(open('data/news.json'))['count'] >= 50 else 1)" || { echo "too few news items, stopping so good data is not overwritten"; exit 1; }
python collectors/sentiment.py || { echo "sentiment step failed"; exit 1; }
python collectors/history.py || { echo "history step failed"; exit 1; }
python -m agents.run_team || echo "briefing step failed - continuing with the data update"
cp data/sentiment.json dashboard/sentiment.json
mkdir -p briefings
git add data dashboard briefings
if git diff --cached --quiet; then
  echo "no changes to commit"
else
  git commit -m "Auto refresh $(date -u +%Y-%m-%d)" || exit 1
  git pull --rebase origin main || exit 1
  git push origin main || exit 1
fi
date +%s > "$STAMP"
echo "$(date '+%Y-%m-%d %H:%M') refresh finished"
