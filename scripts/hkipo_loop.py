#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Long-running refresher for /hk/ipo/ (港股打新) on GitHub Actions.

Books open and close all week, and GitHub's cron fires
hours late on this repo, so one job stays alive for ~5h45m, works a fixed
Hong Kong timetable, and re-dispatches the workflow before it times out (the
same chain as valuation_loop.py). Cron only resurrects the chain.

Timetable (Asia/Hong_Kong, every day): every 30 minutes, 09:00-23:30.
  each slot     scripts/update_hkipo_margin.py   (one page, vbkr.com; if that is
                                                   not readable, zhitongcaijing.com)
                scripts/update_hkipo_prospectus.py (new prospectuses only,
                                                   once each, hkexnews.hk)
                private/update_hkipo_odds.py   (allotment results of new
                                                   listings, hkexnews.hk; then the
                                                   forecast behind /hk/ipo-odds/)
                -- the odds model lives in the private repository zx-private, checked
                   out as private/. Without it the odds stay as they are and the
                   rest carries on.
                scripts/hk_grey.py             (grey-market reports, only on the
                                                   evening before a listing; first
                                                   days; zhitongcaijing.com, Yahoo)
                scripts/hk_market.py           (indexes, sectors and shares for
                                                   /hk/; works only after the close
                                                   and at 20:00 for Southbound)
                scripts/market_board.py a      (the mainland market page, after its close)
                scripts/leaders_cn.py --due    (sector leaders of both markets, after
                                                   each close; market.yml runs only the
                                                   next morning)
                scripts/gen_hk_stocks.py       (a page per Hong Kong share, once, from
                                                   16:40 on)
                scripts/index_futures.py, gen_futures.py
                                                  (index futures, from 15:30 on, once
                                                   the exchange has published the day)
                scripts/gen_a_stocks.py, gen_cb.py, gen_cb_bonds.py
                                                  (A-share, screen and convertible
                                                   pages, from 16:30 on, as soon as
                                                   Eastmoney has the day's figures)
  every 2 hours scripts/update_hkipo.py          (three pages, aastocks.com)
                -- runs before the margin script, which takes the list of
                   open books, dates and public tranche from its output

Pages are rebuilt and pushed only when the data actually changed, ignoring
the fetch timestamp, so a quiet evening makes no commits and no Pages builds.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

sys.stdout.reconfigure(encoding="utf-8")

HK = ZoneInfo("Asia/Hong_Kong")
MAX_RUNTIME = timedelta(hours=5, minutes=45)
IPO = "data/hkipo.json"
MARGIN = "data/hkipo_margin.json"
PROSP = "data/hkipo_prospectus.json"
ODDS = "data/hkipo_odds.json"
PAGES = ["hk/ipo", "zh/hk/ipo"]
ONE = "data/hkipo_pages.json"          # one page per IPO, gen_ipo_pages.py
ODDS_PAGES = ["hk/ipo-odds", "zh/hk/ipo-odds"]
GREY = "data/hk_grey.json"             # hk_grey.py, gen_hk_grey.py
GREY_PAGES = ["hk/ipo-grey", "zh/hk/ipo-grey"]
MARKET = ["data/hk_market.json", "data/hk_lines.json", "hk/index.html", "zh/hk/index.html"]   # hk_market.py, gen_hk.py
BOARD = ["data/a_market.json", "data/a_lines.json", "a-share/index.html", "zh/a-share/index.html"]           # market_board.py, gen_home.py --hub
LEADERS = {"a": ["data/leaders_a.json", "zh/a-share/leaders"], "hk": ["data/leaders_hk.json", "hk/leaders", "zh/hk/leaders"]}   # leaders_cn.py
STOCKS = ["data/a_stocks.json", "data/a_screen.json", "data/a_picks.json", "zh/a-share/stock"]      # gen_a_stocks.py
HK_STOCKS = ["data/hk_stocks.json", "data/hk_south.json", "hk/stock", "zh/hk/stock"]                # gen_hk_stocks.py
FUTURES = ["data/ixf", "zh/a-share/futures"]                                                       # index_futures.py, gen_futures.py
BONDS = ["data/cb.json", "cb", "zh/cb"]                                                             # gen_cb.py, gen_cb_bonds.py
MODEL = next((d for d in ("private", "scripts") if os.path.exists(f"{d}/update_hkipo_odds.py")), None)


def slots_for(day):
    return [datetime(day.year, day.month, day.day, h, m, tzinfo=HK)
            for h in range(9, 24) for m in (0, 30)]


def next_slot(now, last_done=None):
    for i in range(3):
        for s in slots_for((now + timedelta(days=i)).date()):
            if last_done is not None and s <= last_done:
                continue
            if s + timedelta(minutes=6) >= now:
                return s
    return None


def run(*args):
    print("$ " + " ".join(args), flush=True)
    return subprocess.run(args).returncode


def content(path):
    """The JSON minus its fetch stamps, for an honest 'did it change'."""
    try:
        d = json.load(open(path, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None
    for k in ("fetched_utc", "asof"):
        d.pop(k, None)
    return d


def model_changed():
    """New allotment results are kept in the private repository only."""
    return MODEL == "private" and bool(subprocess.run(["git", "-C", "private", "status", "--porcelain"], capture_output=True, text=True).stdout.strip())


def undo_odds():
    run("git", "checkout", "--", ODDS, *ODDS_PAGES)
    if MODEL == "private":
        run("git", "-C", "private", "checkout", "--", ".")


def push_model(slot):
    if not model_changed():
        return
    run("git", "-C", "private", "commit", "-aqm", f"data: allotment results ({slot:%Y-%m-%d %H:%M} HKT)")
    if run("git", "-C", "private", "pull", "-q", "--rebase", "-X", "theirs") != 0:
        run("git", "-C", "private", "rebase", "--abort")
    if run("git", "-C", "private", "push", "-q") != 0:
        print("::warning::private repository not pushed; the next run reads the results again", flush=True)


def refresh(slot, full):
    before_ipo, before_m, before_p, before_o = content(IPO), content(MARGIN), content(PROSP), content(ODDS)
    if full:
        if run(sys.executable, "scripts/update_hkipo.py") != 0:
            run("git", "checkout", "--", IPO)
    run(sys.executable, "scripts/update_hkipo_margin.py")
    # scheme / 18C / share count, read once per new prospectus
    run(sys.executable, "scripts/update_hkipo_prospectus.py")
    # allotment results of new listings, then the odds forecast for open books
    if not MODEL:
        print("::warning::no odds model here (private checkout failed); odds not refreshed", flush=True)
    elif run(sys.executable, f"{MODEL}/update_hkipo_odds.py") != 0:
        undo_odds()
    new_odds = content(ODDS) != before_o or model_changed()
    if content(IPO) == before_ipo:
        # only the fetch stamp moved: keep the committed file
        run("git", "checkout", "--", IPO)
    if (content(IPO) == before_ipo and content(MARGIN) == before_m
            and content(PROSP) == before_p and not new_odds):
        # listed prices still move once a day
        if one_page() and subprocess.run(["git", "diff", "--quiet", "--", ONE]).returncode:
            commit(slot, "data: HK IPO prices")
        else:
            run("git", "checkout", "--", ONE, *PAGES, "sitemap.xml")
        return
    one_page()
    if run(sys.executable, "scripts/gen_sections.py", "--hk-only") != 0:
        print("page build failed; discarding", flush=True)
        run("git", "checkout", "--", IPO, MARGIN, PROSP, ONE, *PAGES, "sitemap.xml")
        return
    if new_odds and run(sys.executable, f"{MODEL}/gen_ipo_odds.py") != 0:
        print("odds page build failed; keeping the old one", flush=True)
        undo_odds()
    push_model(slot)
    commit(slot, "data: HK IPO margin")


def one_page():
    if run(sys.executable, "scripts/gen_ipo_pages.py") == 0:
        return True
    print("::warning::IPO pages not refreshed", flush=True)
    run("git", "checkout", "--", ONE, *PAGES, "sitemap.xml")
    return False


def grey(slot):
    """Prices from the evening before a listing, and the first day; on its own so nothing else waits for it."""
    if run(sys.executable, "scripts/hk_grey.py") == 0 and content(GREY) is not None and subprocess.run(["git", "diff", "--quiet", "--", GREY]).returncode:
        if run(sys.executable, "scripts/gen_hk_grey.py") == 0 and one_page():
            commit(slot, "data: HK IPO grey market")
            return
    print("grey market: nothing new", flush=True)
    run("git", "checkout", "--", GREY, *GREY_PAGES, ONE, *PAGES, "sitemap.xml")


def market(slot):
    """The market page, twice a trading day; hk_market.py leaves its files alone when nothing is due."""
    if run(sys.executable, "scripts/hk_market.py") == 0 and subprocess.run(["git", "diff", "--quiet", "--", MARKET[0]]).returncode:
        if run(sys.executable, "scripts/gen_hk.py") == 0:
            commit(slot, "data: Hong Kong market")
            return
        print("::warning::Hong Kong market page not refreshed", flush=True)
    run("git", "checkout", "--", *MARKET)


def after_close(slot):
    """The mainland market page and both markets' sector leaders, once each after the close; the scripts know when nothing is due."""
    changed = lambda f: subprocess.run(["git", "diff", "--quiet", "--", f]).returncode  # noqa: E731
    if run(sys.executable, "scripts/market_board.py", "a") == 0 and changed(BOARD[0]) and run(sys.executable, "scripts/gen_home.py", "--hub", "ashare") == 0:
        commit(slot, "data: mainland market", BOARD)
    run("git", "checkout", "--", *BOARD)
    for m, files in LEADERS.items():
        if run(sys.executable, "scripts/leaders_cn.py", m, "--due") == 0 and changed(files[0]):
            commit(slot, f"data: sector leaders {m}", files)
        run("git", "checkout", "--", *files)


def day(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)["asof"][:10]


def hk_stocks(slot):
    """The Hong Kong share pages, once after the close; market.yml catches up the next morning if this fails."""
    today = f"{slot:%Y-%m-%d}"
    if (slot.hour, slot.minute) < (16, 40) or day(MARKET[0]) != today or day(HK_STOCKS[0]) >= today:
        return
    run("git", "config", "pack.usePathWalk", "true")
    if run(sys.executable, "scripts/gen_hk_stocks.py") == 0 and day(HK_STOCKS[0]) == today:
        commit(slot, "data: Hong Kong stock pages", HK_STOCKS)
    run("git", "checkout", "--", *HK_STOCKS, "sitemap.xml")


def futures(slot):
    """Index futures, once the exchange has published the day's file."""
    if (slot.hour, slot.minute) < (15, 30) or not day("data/ixf/meta.json") < day(BOARD[0]) == f"{slot:%Y-%m-%d}":
        return
    if run(sys.executable, "scripts/index_futures.py") == 0 and day("data/ixf/meta.json") == f"{slot:%Y-%m-%d}" and run(sys.executable, "scripts/gen_futures.py") == 0:
        commit(slot, "data: index futures", FUTURES)
    run("git", "checkout", "--", *FUTURES)


def evening(slot):
    """The A-share pages, once Eastmoney has published the day (an evening rather than the next morning). market.yml then
    finds them fresh and leaves them, so they are still written once a session."""
    if (slot.hour, slot.minute) < (16, 30) or day(BOARD[0]) != f"{slot:%Y-%m-%d}":
        return                                   # no session today, or not over
    py = sys.executable
    run("git", "config", "pack.usePathWalk", "true")
    was = day(STOCKS[0])
    if was < f"{slot:%Y-%m-%d}":
        if run(py, "scripts/gen_a_stocks.py") == 0 and day(STOCKS[0]) > was:
            hub = run(py, "scripts/gen_home.py", "--hub", "ashare") == 0
            commit(slot, "data: A-share pages", STOCKS + (BOARD if hub else []))
        run("git", "checkout", "--", *STOCKS, *BOARD, "sitemap.xml")
    with open(BONDS[0], encoding="utf-8") as f:
        done = json.load(f)["fetched_cn"] >= f"{slot:%Y-%m-%d} 16:00"
    if not done:
        if run(py, "scripts/gen_cb.py", "--closed") == 0 and run(py, "scripts/gen_cb_bonds.py") == 0:
            commit(slot, "data: convertible bonds", BONDS)
        run("git", "checkout", "--", *BONDS, "sitemap.xml")


def commit(slot, what, files=None):
    run("git", "add", "--", *(files or [IPO, MARGIN, PROSP, ODDS, ONE, GREY, *PAGES, *ODDS_PAGES, *GREY_PAGES, *MARKET, "sitemap.xml"]))
    if subprocess.run(["git", "diff", "--quiet", "--staged"]).returncode == 0:
        print("nothing staged", flush=True)
        return
    run("git", "commit", "-q", "-m", f"{what} ({slot:%Y-%m-%d %H:%M} HKT)")
    for attempt in range(4):
        if subprocess.run(["git", "pull", "-q", "--rebase", "-X", "theirs"]).returncode != 0:
            subprocess.run(["git", "rebase", "--abort"])
        if subprocess.run(["git", "push", "-q"]).returncode == 0:
            return
        time.sleep(5 * (attempt + 1))
    print("push failed after retries", flush=True)


def main():
    started = datetime.now(HK)
    deadline = started + MAX_RUNTIME
    print(f"loop start {started:%Y-%m-%d %H:%M %Z}, deadline {deadline:%H:%M}", flush=True)

    # a restart mid-day may find the data hours old: refresh straight away
    now = datetime.now(HK)
    if os.environ.get("FORCE_REFRESH", "").lower() in ("1", "true", "yes") or 9 <= now.hour:
        refresh(now, full=True)
        grey(now)
        market(now)
        after_close(now)
        hk_stocks(now)
        futures(now)
        evening(now)
    last_full = datetime.now(HK)
    last_done = datetime.now(HK)
    while True:
        now = datetime.now(HK)
        slot = next_slot(now, last_done)
        if slot is None or slot > deadline:
            wait = (deadline - now).total_seconds()
            print(f"next slot {slot} is past the deadline; idling {wait / 60:.0f} min", flush=True)
            if wait > 0:
                time.sleep(wait)
            break
        wait = (slot - now).total_seconds()
        if wait > 0:
            print(f"sleep {wait / 60:.1f} min until {slot:%m-%d %H:%M}", flush=True)
            time.sleep(wait)
        full = slot - last_full >= timedelta(hours=2) - timedelta(minutes=1)
        refresh(slot, full)
        grey(slot)
        market(slot)
        after_close(slot)
        hk_stocks(slot)
        futures(slot)
        evening(slot)
        if full:
            last_full = slot
        last_done = slot
    print("loop end", flush=True)


if __name__ == "__main__":
    main()
