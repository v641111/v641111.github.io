#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Long-running refresher for the /valuation/ dashboard on GitHub Actions.

GitHub's `schedule:` cron is best-effort and on this account routinely fires
8-9 hours late, so it cannot drive intraday refreshes. One job instead stays
alive for up to ~5h45m, refreshes on a fixed US-Eastern timetable, commits and
pushes each refresh, then re-dispatches the workflow so the chain never breaks.
Cron stays in the workflow only to resurrect the chain if it dies.

Timetable (America/New_York, Mon-Fri):
  09:35, then hourly through 15:35, plus 16:15 after the close.

Valuation metrics don't need minute-level freshness: the fundamentals move
quarterly and only price (and therefore PE/PB) moves intraday. Hourly also
keeps us well under the GitHub Pages soft limit of ~10 builds per hour, since
every data commit triggers a Pages build of the whole site.
"""
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

sys.stdout.reconfigure(encoding="utf-8")

ET = ZoneInfo("America/New_York")
MAX_RUNTIME = timedelta(hours=5, minutes=45)
DATA = "valuation/data.json"
DAILY = (17, 20)      # market.yml is started here: its own cron fires three to four hours late


def slots_for(day):
    """Refresh slots (aware datetimes) for a given date, empty on weekends."""
    if day.weekday() >= 5:
        return []
    out = []
    for h in range(9, 16):                       # 09:35 .. 15:35
        out.append(datetime(day.year, day.month, day.day, h, 35, tzinfo=ET))
    out.append(datetime(day.year, day.month, day.day, 16, 15, tzinfo=ET))
    out.append(datetime(day.year, day.month, day.day, *DAILY, tzinfo=ET))
    return out


def next_slot(now, last_done=None):
    d = now.date()
    for i in range(8):
        for s in slots_for(d + timedelta(days=i)):
            if last_done is not None and s <= last_done:
                continue
            # a slot is still worth running up to 6 min late (job start jitter)
            if s + timedelta(minutes=6) >= now:
                return s
    return None


def sh(*args, check=True):
    print("$ " + " ".join(args), flush=True)
    return subprocess.run(args, check=check)


def refresh_and_push():
    r = subprocess.run([sys.executable, "scripts/update_valuation.py"])
    if r.returncode != 0:
        print("refresh failed, skipping commit", flush=True)
        return
    sh("git", "add", DATA)
    if subprocess.run(["git", "diff", "--quiet", "--staged"]).returncode == 0:
        print("no changes", flush=True)
        return
    stamp = datetime.now(ET).strftime("%Y-%m-%dT%H:%M%z")
    sh("git", "commit", "-q", "-m", f"data: refresh valuation ({stamp})")
    for attempt in range(4):
        if subprocess.run(["git", "pull", "-q", "--rebase", "-X", "theirs"]).returncode != 0:
            subprocess.run(["git", "rebase", "--abort"])
        if subprocess.run(["git", "push", "-q"]).returncode == 0:
            return
        time.sleep(5 * (attempt + 1))
    print("push failed after retries", flush=True)


def main():
    started = datetime.now(ET)
    deadline = started + MAX_RUNTIME
    print(f"loop start {started:%Y-%m-%d %H:%M %Z}, deadline {deadline:%H:%M}", flush=True)

    # If the chain restarts mid-session the data may be hours stale, so take
    # one refresh immediately instead of waiting for the next scheduled slot.
    # force_refresh on a manual dispatch does the same at any hour, which is
    # also how the commit-and-push path gets exercised outside market hours.
    forced = os.environ.get("FORCE_REFRESH", "").lower() in ("1", "true", "yes")
    now = datetime.now(ET)
    todays = slots_for(now.date())
    mid = bool(todays) and todays[0] <= now <= todays[-1] + timedelta(minutes=30)
    if forced or mid:
        print("forced refresh" if forced else "mid-session start, refreshing now", flush=True)
        refresh_and_push()

    last_done = datetime.now(ET)
    while True:
        now = datetime.now(ET)
        slot = next_slot(now, last_done)
        if slot is None or slot > deadline:
            wait = (deadline - now).total_seconds()
            print(f"next slot {slot} is past the deadline; idling "
                  f"{wait / 60:.0f} min then handing off", flush=True)
            if wait > 0:
                time.sleep(wait)
            break
        wait = (slot - now).total_seconds()
        if wait > 0:
            print(f"sleep {wait / 60:.1f} min until {slot:%m-%d %H:%M}", flush=True)
            time.sleep(wait)
        if (slot.hour, slot.minute) == DAILY:
            sh("gh", "workflow", "run", "market.yml", "--ref", "main", check=False)
        else:
            refresh_and_push()
        last_done = slot
    print("loop end", flush=True)


if __name__ == "__main__":
    main()
