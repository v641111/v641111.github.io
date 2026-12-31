#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Long-running refresher for the /industry/ pages on GitHub Actions.

GitHub's `schedule:` cron is best-effort on this account and can fire hours
late or not at all (the 11:40 UTC run of 2026-12-14 never started), so it
cannot be trusted to catch DRAMeXchange's daily spot print. One job instead
stays alive for up to ~5h45m, refreshes on a fixed Taipei timetable, commits
and pushes each refresh, then re-dispatches the workflow so the chain never
breaks. Cron stays in the workflow only to resurrect the chain if it dies.

Timetable (Asia/Taipei, every day):
  05:45  New York closed at 04:00 or 05:00; its share prices
  18:40  DRAMeXchange posts DRAM spot around 18:10
  23:40  catch-up, in case the board was late or the first fetch failed

Each refresh runs update_memory_spot.py, update_memory_stocks.py, update_industry_ai.py, update_tesla.py
(robotaxi fleet, China/Europe monthly sales, TSLA), update_power.py (power prices, generation, data centres, stocks), update_biotech.py (drug trials, FDA approvals, stocks), update_commodities.py (futures, inventories, crops) and update_spacex.py (SPCX, launches, satellites), update_compute.py (AI chips, capex, GPU rents), update_macro.py (FRED, East Money, World Bank, BIS, Treasury), update_rare_earths.py (stocks, Chinese companies' results), update_tw_revenue.py (Taiwan monthly revenue), update_oncology.py and update_cancer_stats.py (ClinicalTrials.gov
trial status and biotech share prices) and the page generators, and commits only when something changed, so a quiet slot costs
no Pages build.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

sys.stdout.reconfigure(encoding="utf-8")

TPE = ZoneInfo("Asia/Taipei")
MAX_RUNTIME = timedelta(hours=5, minutes=45)
SLOTS = [(5, 45), (18, 40), (23, 40)]
PATHS = ["content/memory_prices.json", "data/memory_spot.json", "data/memory_stocks.json", "data/industry_ai.json", "data/tesla.json", "data/oncology.json", "data/cancer_stats.json", "data/llm_dev.json", "data/tw_revenue.json", "data/power.json", "data/biotech.json", "data/commodities.json", "content/ngas_storage.json", "data/spacex.json", "data/compute.json", "data/macro.json", "data/rare_earths.json", "data/creators.json", "industry", "zh/industry"]


def slots_for(day):
    # Every day: the robotaxi fleet moves on weekends too; memory spot and
    # share prices simply don't change then, so those slots commit nothing.
    return [datetime(day.year, day.month, day.day, h, m, tzinfo=TPE) for h, m in SLOTS]


def next_slot(now, last_done=None):
    d = now.date()
    for i in range(8):
        for s in slots_for(d + timedelta(days=i)):
            if last_done is not None and s <= last_done:
                continue
            if s + timedelta(minutes=6) >= now:
                return s
    return None


def sh(*args):
    print("$ " + " ".join(args), flush=True)
    return subprocess.run(args, check=True)


def refresh_and_push():
    py = sys.executable
    # The job lives for hours; start from the latest main so hand edits to
    # content/memory_prices.json made meanwhile are built on, not overwritten.
    subprocess.run(["git", "pull", "-q", "--rebase"])
    subprocess.run([py, "scripts/update_memory_spot.py"])
    subprocess.run([py, "scripts/update_memory_stocks.py"])
    if subprocess.run([py, "scripts/update_industry_ai.py"]).returncode != 0:
        print("industry_ai update failed; keeping last data", flush=True)
    subprocess.run([py, "scripts/update_tesla.py"])
    subprocess.run([py, "scripts/update_power.py"])          # BLS prices via FRED, Ember generation, Epoch AI sites, power stocks
    subprocess.run([py, "scripts/update_biotech.py"])        # ClinicalTrials.gov, FDA approvals, drug stocks
    subprocess.run([py, "scripts/update_commodities.py"])    # futures, World Bank history, FRED, CFTC, gas storage, USDA crops
    subprocess.run([py, "scripts/update_spacex.py"])         # SPCX, launch log, Starlink count, upcoming launches
    subprocess.run([py, "scripts/update_compute.py"])        # SEC filings, Epoch AI chips, Azure/Oracle GPU prices, Chinese chip makers, stocks
    subprocess.run([py, "scripts/update_macro.py"])          # M2, rates, inflation, GDP, debt, jobs, China; World Bank and BIS every five days
    subprocess.run([py, "scripts/update_rare_earths.py"])    # stocks along the chain, quarterly results from Eastmoney
    subprocess.run([py, "scripts/update_creators.py"])       # subscribers, views and followers from Wikipedia and Wikidata; once a day
    subprocess.run([py, "scripts/update_oncology.py"])
    subprocess.run([py, "scripts/update_llm_dev.py"])        # Epoch AI models/chips/benchmarks, OpenRouter prices; once a day
    subprocess.run([py, "scripts/update_cancer_stats.py"])   # GLOBOCAN/SEER/WHO mortality; refetches only when a week old
    subprocess.run([py, "scripts/update_tw_revenue.py"])     # TWSE monthly revenue; new companies appear until the 10th
    for gen in ("scripts/gen_industry.py", "scripts/gen_industry_ai.py", "scripts/gen_industry_tesla.py", "scripts/gen_industry_power.py", "scripts/gen_industry_biotech.py", "scripts/gen_industry_onco.py", "scripts/gen_industry_llm.py", "scripts/gen_tw_revenue.py"):
        if subprocess.run([py, gen]).returncode != 0:
            print(f"{gen} failed, skipping commit", flush=True)
            subprocess.run(["git", "checkout", "--", *PATHS])
            return
    for gen in ("scripts/gen_industry_commodities.py", "scripts/gen_industry_spacex.py", "scripts/gen_industry_compute.py", "scripts/gen_industry_macro.py", "scripts/gen_industry_rare_earths.py", "scripts/gen_industry_creators.py"):      # a failure here keeps their old pages and holds up nothing else
        if subprocess.run([py, gen]).returncode != 0:
            print(f"{gen} failed, its pages stay as they were", flush=True)
            d = "industry/" + gen.rsplit("_", 1)[1][:-3].replace("compute", "ai").replace("earths", "rare-earths")
            subprocess.run(["git", "checkout", "--", d, "zh/" + d])
    sh("git", "add", "--", *PATHS)
    if subprocess.run(["git", "diff", "--quiet", "--staged"]).returncode == 0:
        print("no changes", flush=True)
        return
    sh("git", "commit", "-q", "-m", f"data: industry research ({datetime.now(TPE):%Y-%m-%d %H:%M} Taipei)")
    for attempt in range(4):
        if subprocess.run(["git", "pull", "-q", "--rebase", "-X", "theirs"]).returncode != 0:
            subprocess.run(["git", "rebase", "--abort"])
        if subprocess.run(["git", "push", "-q"]).returncode == 0:
            return
        time.sleep(5 * (attempt + 1))
    print("push failed after retries", flush=True)


def spot_date():
    try:
        with open("content/memory_prices.json", encoding="utf-8") as fh:
            return json.load(fh)["spot_now"]["date"]
    except (OSError, KeyError, ValueError):
        return ""


def main():
    started = datetime.now(TPE)
    deadline = started + MAX_RUNTIME
    print(f"loop start {started:%Y-%m-%d %H:%M} Taipei, deadline {deadline:%H:%M}", flush=True)

    # A chain that (re)starts after today's first slot refreshes at once if
    # today's print is not in yet. force_refresh on a manual dispatch does the
    # same at any hour.
    forced = os.environ.get("FORCE_REFRESH", "").lower() in ("1", "true", "yes")
    todays = slots_for(started.date())
    behind = bool(todays) and started >= todays[1] and spot_date() < started.date().isoformat()
    if forced or behind:
        print("forced refresh" if forced else "today's print missing, refreshing now", flush=True)
        refresh_and_push()

    last_done = datetime.now(TPE)
    while True:
        now = datetime.now(TPE)
        slot = next_slot(now, last_done)
        if slot is None or slot > deadline:
            wait = (deadline - now).total_seconds()
            print(f"next slot {slot} is past the deadline; idling {wait / 60:.0f} min then handing off", flush=True)
            if wait > 0:
                time.sleep(wait)
            break
        wait = (slot - now).total_seconds()
        if wait > 0:
            print(f"sleep {wait / 60:.1f} min until {slot:%m-%d %H:%M} Taipei", flush=True)
            time.sleep(wait)
        refresh_and_push()
        last_done = slot
    print("loop end", flush=True)


if __name__ == "__main__":
    main()
