#!/usr/bin/env python3
"""
Tier 1 Trauma — Automated Weekly Dispatch Generator
Fetches live league data from the public Sleeper API for Tier 1 Dynasty
and builds data/league-data.json with unbiased, league-wide, holiday-themed
weekly dispatches, ruthless league-chat roasts, and next-week previews.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import statistics
import sys
import urllib.request
from pathlib import Path
from typing import Any

LEAGUE_ID = os.environ.get("SLEEPER_LEAGUE_ID", "1398719645564796928")
SITE_URL = "https://blakehenderson45-svg.github.io/tier1-trauma/"
SLEEPER_BASE = "https://api.sleeper.app/v1"
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
PLAYERS_CACHE = DATA_DIR / "players-cache.json"
OUTPUT_FILE = DATA_DIR / "league-data.json"


# Holiday & Seasonal Theme Mixups keyed by NFL regular/postseason week number.
WEEK_THEMES: dict[int, dict[str, Any]] = {
    1: {
        "id": "labor-day",
        "motif": "briefcase",
        "holiday": "Labor Day",
        "edition": "Labor Day Intake",
        "accent": "#3B82F6",
        "accent_soft": "rgba(59, 130, 246, 0.16)",
        "tagline": "No days off in the Tier 1 Trauma ward — Opening Week vitals are in, and several rosters already need FMLA.",
        "awards": {
            "high": ("Employee of the Week", "Clocked the heaviest shift of Opening Week."),
            "low": ("No-Call, No-Show", "Flatlined on the very first shift of the season."),
            "close": ("Overtime Robbery", "Narrowest escape of the opener."),
            "upset": ("Union Walkout", "Biggest opening-week ambush."),
            "bench": ("Left on Smoke Break", "Highest-scoring star left rotting on the bench."),
        },
        "verbs": ("clocked out", "steamrolled", "robbed"),
    },
    2: {
        "id": "harvest-moon",
        "motif": "moon",
        "holiday": "Harvest Moon",
        "edition": "Harvest Moon Triage",
        "accent": "#D97706",
        "accent_soft": "rgba(217, 119, 6, 0.16)",
        "tagline": "Full moon over the trauma ward — fraudulent Week 1 hype just collided with reality.",
        "awards": {
            "high": ("Apex Howler", "Lit up the Week 2 scoreboard under the Harvest Moon."),
            "low": ("Total Eclipse", "Completely vanished under the stadium lights."),
            "close": ("Silver Bullet Escape", "Survived the tightest finish of the week."),
            "upset": ("Full Moon Madness", "Biggest shockwave of Week 2."),
            "bench": ("Left in the Dark", "Biggest point explosion stranded on the pine."),
        },
        "verbs": ("eclipsed", "torched", "outlasted"),
    },
    3: {
        "id": "equinox",
        "motif": "leaf",
        "holiday": "Autumn Equinox",
        "edition": "Equinox Flatline",
        "accent": "#C26D2D",
        "accent_soft": "rgba(194, 109, 45, 0.16)",
        "tagline": "Equal day, equal night — violently unequal fantasy rosters.",
        "awards": {
            "high": ("Peak Harvest", "Hottest lineup as fall officially arrived."),
            "low": ("Early Frostbite", "Lineup went stone-cold dead on day one of autumn."),
            "close": ("Razor Balance", "Decided by the slimmest margin of the equinox."),
            "upset": ("Seasonal Ambush", "Flipped the early standings upside down."),
            "bench": ("Raked to the Curb", "Left a pile of points decomposing on the bench."),
        },
        "verbs": ("froze out", "flattened", "edged"),
    },
    4: {
        "id": "oktoberfest",
        "motif": "stein",
        "holiday": "Oktoberfest",
        "edition": "Oktoberfest Trauma Ward",
        "accent": "#CA8A04",
        "accent_soft": "rgba(202, 138, 4, 0.16)",
        "tagline": "Steins raised, frauds exposed, and half the league waking up with a lineup hangover.",
        "awards": {
            "high": ("King of the Beer Hall", "Poured the heaviest point total of Week 4."),
            "low": ("Warm Flat Keg", "Nothing left on tap in Week 4."),
            "close": ("Last Call Robbery", "Stumbled out with a W right before closing time."),
            "upset": ("Bavarian Ambush", "Spilled a contender's stein in broad daylight."),
            "bench": ("Locked in the Cellar", "Best performer left sitting untouched on the bench."),
        },
        "verbs": ("toasted", "crushed", "outlasted"),
    },
    5: {
        "id": "indigenous-peoples",
        "motif": "compass",
        "holiday": "October Long Weekend",
        "edition": "October Triage Expedition",
        "accent": "#B45309",
        "accent_soft": "rgba(180, 83, 9, 0.16)",
        "tagline": "Bye weeks have arrived — and so have the first shameless roster excuses.",
        "awards": {
            "high": ("Trailblazer", "Charted the highest score of Week 5."),
            "low": ("Lost at Sea", "Drifted miles below the league pulse."),
            "close": ("Photo Finish", "Tightest survival of the long weekend."),
            "upset": ("Mutiny on Deck", "Biggest standings shaker of Week 5."),
            "bench": ("Stranded Cargo", "Biggest star left behind on the bench."),
        },
        "verbs": ("charted past", "sank", "outmaneuvered"),
    },
    6: {
        "id": "midseason-checkup",
        "motif": "heart",
        "holiday": "Sweetest Day & Midseason",
        "edition": "Midseason Autopsy",
        "accent": "#E11D48",
        "accent_soft": "rgba(225, 29, 72, 0.16)",
        "tagline": "Six weeks in: time to stop calling it 'bad luck' and admit the roster is on life support.",
        "awards": {
            "high": ("Sweetest Execution", "Delivered the cleanest clinical beatdown of Week 6."),
            "low": ("Bitter Cyanide", "Hardest Week 6 box score to look at in public."),
            "close": ("Heartbeat Away", "Barely kept a pulse to steal the W."),
            "upset": ("Cold-Blooded Heartbreaker", "Pulled off the cruelest upset of Week 6."),
            "bench": ("Left Unopened", "Sweetest stat line wasted on the bench."),
        },
        "verbs": ("dissected", "overwhelmed", "survived"),
    },
    7: {
        "id": "haunted-ward",
        "motif": "skull",
        "holiday": "Spooky Season",
        "edition": "Haunted Ward Intake",
        "accent": "#EA580C",
        "accent_soft": "rgba(234, 88, 12, 0.16)",
        "tagline": "Ghostly projections, zombie benches, and nightmare matchups creeping into Halloween.",
        "awards": {
            "high": ("Apex Slasher", "Terrorized the league scoreboard in Week 7."),
            "low": ("Ghost Town", "Lineup pulled a full disappearing act."),
            "close": ("Final Girl Survival", "Escaped Week 7 by the skin of their teeth."),
            "upset": ("Jump Scare", "Ambushed a higher seed out of nowhere."),
            "bench": ("Buried Alive", "Monster performance entombed on the bench."),
        },
        "verbs": ("haunted", "shredded", "escaped"),
    },
    8: {
        "id": "halloween",
        "motif": "pumpkin",
        "holiday": "Halloween",
        "edition": "Halloween Bloodbath",
        "accent": "#F97316",
        "accent_soft": "rgba(249, 115, 22, 0.16)",
        "tagline": "All tricks, zero mercy — a full Code Red horror show across the Tier 1 ward.",
        "awards": {
            "high": ("Full-Size Candy Bar", "Handed out the scariest point total of Halloween week."),
            "low": ("Bag of Rocks", "Pure nightmare fuel at the bottom of the scoreboard."),
            "close": ("Midnight Escape", "Survived the closest thriller of the night."),
            "upset": ("Poltergeist Upset", "Knocked off a contender in pitch darkness."),
            "bench": ("Skeleton on the Bench", "Left a monster stat line locked in the closet."),
        },
        "verbs": ("slashed through", "terrified", "survived"),
    },
    9: {
        "id": "daylight-saving",
        "motif": "clock",
        "holiday": "Daylight Saving & Election Week",
        "edition": "Fall Back Flatline",
        "accent": "#0EA5E9",
        "accent_soft": "rgba(14, 165, 233, 0.16)",
        "tagline": "Clocks fell back an hour, and several pretenders fell right out of the playoff picture.",
        "awards": {
            "high": ("Landslide Victory", "Ran away with the Week 9 popular vote."),
            "low": ("Recount Required", "Lineup forgot to show up to the polls."),
            "close": ("Too Close to Call", "Needed every decimal point to survive."),
            "upset": ("Polling Disaster", "Defied the standings to snatch a massive W."),
            "bench": ("Unclaimed Ballot", "Game-changing points left sitting on the bench."),
        },
        "verbs": ("swept", "outvoted", "edged"),
    },
    10: {
        "id": "veterans-day",
        "motif": "star",
        "holiday": "Veterans Day Week",
        "edition": "Week 10 Bloodbath",
        "accent": "#DC2626",
        "accent_soft": "rgba(220, 38, 38, 0.16)",
        "tagline": "Heavy artillery at the top of the table as the playoff stretch turns ruthless.",
        "awards": {
            "high": ("Top Trauma Unit", "Unleashed the heaviest barrage of Week 10."),
            "low": ("DOA Watch", "Lowest vital signs across the entire ward."),
            "close": ("Trench Survival", "Ground out the tightest margin of the week."),
            "upset": ("Ambush of the Week", "Stunned a higher-seeded heavyweight."),
            "bench": ("Reserve Artillery", "Left maximum firepower unused on the bench."),
        },
        "verbs": ("obliterated", "blasted", "ground past"),
    },
    11: {
        "id": "thanksgiving",
        "motif": "wheat",
        "holiday": "Thanksgiving",
        "edition": "Thanksgiving Carving",
        "accent": "#D9822B",
        "accent_soft": "rgba(217, 130, 43, 0.16)",
        "tagline": "Carving knives out before the turkey even thaws — contenders eat, pretenders get relegated to the kids' table.",
        "awards": {
            "high": ("Head of the Table", "Carved up the league for the biggest feast of Week 11."),
            "low": ("Cold Leftovers", "Dry, unseasoned scoring at the bottom of the ward."),
            "close": ("Turkey Steal", "Snatched the narrowest escape right off the platter."),
            "upset": ("Kids' Table Ambush", "Crashed the grown-ups' table for a shameless upset."),
            "bench": ("Burned in the Oven", "Cooked up huge points — and forgot to serve them."),
        },
        "verbs": ("carved up", "stuffed", "snatched a win from"),
    },
    12: {
        "id": "post-thanksgiving-recovery",
        "motif": "pulse",
        "holiday": "Post-Thanksgiving Recovery",
        "edition": "Post-Thanksgiving Recovery",
        "accent": "#D9822B",
        "accent_soft": "rgba(217, 130, 43, 0.16)",
        "tagline": "IV drips, cold leftovers, and brutal wake-up calls — the Tier 1 ward shakes off the tryptophan with two weeks left before playoffs.",
        "awards": {
            "high": ("Post-Feast IV Surge", "Woke up from the turkey coma and torched the entire ward."),
            "low": ("Tryptophan Coma", "Never woke up from Thursday's couch nap."),
            "close": ("Leftovers Survival", "Escaped the tightest post-Thanksgiving grind of Week 12."),
            "upset": ("Heartburn Ambush", "Gave a top seed severe post-holiday indigestion."),
            "bench": ("Forgot to Reheat", "Left a piping-hot stat line sitting cold on the bench."),
        },
        "verbs": ("torched", "carved past", "outlasted"),
    },
    13: {
        "id": "december-kickoff",
        "motif": "snowflake",
        "holiday": "Giving Tuesday & December Freeze",
        "edition": "December Code Blue",
        "accent": "#38BDF8",
        "accent_soft": "rgba(56, 189, 248, 0.16)",
        "tagline": "Winter hits Tier 1 — penultimate regular-season triage where frauds finally freeze over.",
        "awards": {
            "high": ("Blizzard Warning", "Buried the competition under a mountain of points."),
            "low": ("Hypothermia Watch", "Vital signs plummeted in the December cold."),
            "close": ("Thin Ice Survival", "Skated away with the week's narrowest win."),
            "upset": ("Cold-Blooded Upset", "Put a contender's seed on ice."),
            "bench": ("Frozen on the Bench", "Left a red-hot scorer out in the snow."),
        },
        "verbs": ("buried", "froze out", "slipped past"),
    },
    14: {
        "id": "playoffs-edition",
        "motif": "trophy",
        "holiday": "Playoffs Edition",
        "edition": "Playoffs Edition",
        "accent": "#EAB308",
        "accent_soft": "rgba(234, 179, 8, 0.16)",
        "tagline": "14 weeks of carnage are in the books — final standings are sealed, six lottery picks are carved in stone, and the Week 15 bracket is LIVE.",
        "awards": {
            "high": ("Finale Juggernaut", "Closed the regular season with the loudest Week 14 detonation."),
            "low": ("DOA at the Buzzer", "Limped across the regular-season finish line on a stretcher."),
            "close": ("Buzzer-Beater Pulse", "Survived the tightest Week 14 finale margin."),
            "upset": ("Spoiler Alert", "Played ruthless spoiler on Finale Sunday."),
            "bench": ("Finale Malpractice", "Biggest Week 14 explosion left rotting on the bench."),
        },
        "verbs": ("dispatched", "eliminated", "edged"),
    },
    15: {
        "id": "holiday-playoffs",
        "motif": "flame",
        "holiday": "Hanukkah & Playoff Opening",
        "edition": "Holiday Playoff Intake",
        "accent": "#3B82F6",
        "accent_soft": "rgba(59, 130, 246, 0.16)",
        "tagline": "Win or go to the morgue — Tier 1 postseason triage is officially live.",
        "awards": {
            "high": ("Festival of Points", "Lit up Round 1 with the brightest scoreboard."),
            "low": ("First-Round Flatline", "Postseason pulse died on arrival."),
            "close": ("Miracle Survival", "Escaped elimination by the tightest margin."),
            "upset": ("Bracket Buster", "Shook up the playoff tree in Round 1."),
            "bench": ("Unlit Candle", "Massive stat line left on the sideline."),
        },
        "verbs": ("torched", "bounced", "survived"),
    },
    16: {
        "id": "christmas",
        "motif": "tree",
        "holiday": "Christmas",
        "edition": "Christmas Trauma Ward",
        "accent": "#22C55E",
        "accent_soft": "rgba(34, 197, 94, 0.16)",
        "tagline": "Semifinal carnage under the mistletoe — nice-list blowouts and coal-filled stockings.",
        "awards": {
            "high": ("Top of the Nice List", "Delivered a gift-wrapped semifinal execution."),
            "low": ("Stocking Full of Coal", "Nothing but coal in the Week 16 box score."),
            "close": ("Miracle on Trauma Street", "Pulled off a holiday-miracle finish."),
            "upset": ("Grinch Steal", "Stole a championship ticket right out of the sleigh."),
            "bench": ("Unwrapped Gift", "Best player left sitting under the tree."),
        },
        "verbs": ("gift-wrapped", "sledged", "stole a win from"),
    },
    17: {
        "id": "new-years",
        "motif": "spark",
        "holiday": "New Year's",
        "edition": "New Year's Championship Flatline",
        "accent": "#EAB308",
        "accent_soft": "rgba(234, 179, 8, 0.16)",
        "tagline": "Pop the champagne or call time of death — a Tier 1 Dynasty champion is crowned.",
        "awards": {
            "high": ("Champagne Toast", "Capped the season with the loudest Week 17 score."),
            "low": ("Midnight Hangover", "Brutal way to ring in the offseason."),
            "close": ("Ball-Drop Finish", "Decided at the stroke of midnight."),
            "upset": ("New Year's Shock", "Closed the year with an unforgettable stunner."),
            "bench": ("Left in Last Year", "Huge performance left behind on the bench."),
        },
        "verbs": ("crowned themselves over", "closed out", "outlasted"),
    },
}


def fetch_json(url: str, timeout: int = 25) -> Any:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Tier1Trauma-DispatchBot/1.1 (+https://github.com/blakehenderson45-svg/tier1-trauma)"
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_or_fetch_players(needed_ids: set[str]) -> dict[str, dict[str, str]]:
    cached: dict[str, dict[str, str]] = {}
    if PLAYERS_CACHE.exists():
        try:
            cached = json.loads(PLAYERS_CACHE.read_text(encoding="utf-8"))
        except Exception:
            cached = {}

    missing = [pid for pid in needed_ids if pid not in cached and not pid.isalpha()]
    if not missing and cached:
        return cached

    print(f"Fetching Sleeper NFL player directory ({len(missing)} uncached IDs)...", file=sys.stderr)
    all_players = fetch_json(f"{SLEEPER_BASE}/players/nfl", timeout=45)
    for pid in needed_ids:
        if pid.isalpha():
            cached[pid] = {"name": f"{pid} D/ST", "pos": "DEF", "team": pid}
            continue
        p = all_players.get(pid)
        if p:
            full = p.get("full_name") or f"{p.get('first_name', '')} {p.get('last_name', '')}".strip() or pid
            cached[pid] = {
                "name": full,
                "pos": p.get("position") or "FLEX",
                "team": p.get("team") or "FA",
            }
        else:
            cached[pid] = {"name": f"Player {pid}", "pos": "FLEX", "team": "FA"}

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PLAYERS_CACHE.write_text(json.dumps(cached, indent=2, sort_keys=True), encoding="utf-8")
    return cached


def round2(val: float) -> float:
    return round(float(val), 2)


def pick(pool: list[str], seed: int) -> str:
    return pool[seed % len(pool)]


def get_theme(week: int) -> dict[str, Any]:
    if week in WEEK_THEMES:
        return WEEK_THEMES[week]
    return {
        "id": f"week-{week}",
        "motif": "pulse",
        "holiday": f"Week {week}",
        "edition": f"Week {week} Triage",
        "accent": "#E53935",
        "accent_soft": "rgba(229, 57, 53, 0.16)",
        "tagline": "Weekly vitals from the Tier 1 Trauma ward.",
        "awards": {
            "high": ("Top Trauma Unit", "Highest score of the week."),
            "low": ("Flatline Watch", "Lowest score of the week."),
            "close": ("Narrowest Escape", "Tightest victory of the week."),
            "upset": ("Upset of the Week", "Biggest standings stunner."),
            "bench": ("Bench Malpractice", "Highest-scoring player left on the bench."),
        },
        "verbs": ("handled", "routed", "edged"),
    }


def dispatch_date_for_week(season: int, week: int) -> str:
    sept1 = dt.date(season, 9, 1)
    days_to_monday = (0 - sept1.weekday()) % 7
    labor_day = sept1 + dt.timedelta(days=days_to_monday)
    week1_tuesday = labor_day + dt.timedelta(days=8)
    target = week1_tuesday + dt.timedelta(days=7 * (week - 1))
    return target.strftime("%b %d, %Y")


def next_tuesday_iso() -> str:
    now = dt.datetime.now(dt.timezone.utc)
    days_ahead = (1 - now.weekday()) % 7
    candidate = now.replace(hour=14, minute=30, second=0, microsecond=0) + dt.timedelta(days=days_ahead)
    if candidate <= now:
        candidate += dt.timedelta(days=7)
    return candidate.isoformat().replace("+00:00", "Z")


def format_streak(streak_type: str, count: int) -> str:
    if not streak_type or count <= 0:
        return "-"
    return f"{streak_type}{count}"


def build_roast_note(
    week: int,
    mid: int,
    theme: dict[str, Any],
    w_name: str,
    l_name: str,
    win_pts: float,
    lose_pts: float,
    margin: float,
    combined: float,
    mean_score: float,
    w_mvp: dict[str, Any] | None,
    l_mvp: dict[str, Any] | None,
    l_top_bench: dict[str, Any] | None,
    w_wins: int,
    w_losses: int,
    l_wins: int,
    l_losses: int,
) -> str:
    """Generate ruthless, unbiased, holiday-aware league-chat roast for a matchup."""
    seed = week * 17 + mid * 7
    verb_big, verb_mid, verb_close = theme["verbs"]
    w_mvp_txt = f"{w_mvp['name']} ({w_mvp['points']:.1f})" if w_mvp else "the starting lineup"
    l_mvp_txt = f"{l_mvp['name']} ({l_mvp['points']:.1f})" if l_mvp else "their top starter"

    if margin >= 60:
        return pick([
            f"Call the coroner: {w_name} {verb_big} {l_name} by {margin:.2f} pts. {w_mvp_txt} alone looked like a varsity squad scrimmaging a JV bench.",
            f"Mercy-rule massacre (+{margin:.2f}): {w_name} dropped {win_pts:.2f} behind {w_mvp_txt} and sent {l_name} straight to the morgue.",
            f"Public execution by {margin:.2f} pts: {l_name} posted {lose_pts:.2f} and had to sit there while {w_mvp_txt} ran up the score for {w_name}.",
        ], seed)

    if lose_pts < 75.0 and win_pts < mean_score:
        return pick([
            f"Cripple fight of the week: {w_name} won with a hideous {win_pts:.2f} only because {l_name} flatlined at {lose_pts:.2f}. Nobody deserved a W here.",
            f"Medical malpractice on both sidelines: {w_name} staggered to {win_pts:.2f} while {l_name} couldn't even crack 75 ({lose_pts:.2f}).",
        ], seed)

    if lose_pts < 75.0:
        bench_jab = (
            f" Worse yet, {l_top_bench['name']} ({l_top_bench['points']:.1f}) watched the whole collapse from the bench."
            if l_top_bench and l_top_bench["points"] >= 15.0 else ""
        )
        return pick([
            f"DOA alert: {l_name} posted a crime-scene {lose_pts:.2f} as {w_name} cruised by {margin:.2f} behind {w_mvp_txt}.{bench_jab}",
            f"Zero vital signs from {l_name} ({lose_pts:.2f}). {w_name} didn't even have to break a sweat to win by {margin:.2f}.{bench_jab}",
        ], seed)

    if combined >= mean_score * 2.42:
        return pick([
            f"Absolute firefight ({combined:.2f} combined): {w_name} outgunned {l_name} by {margin:.2f} — {l_name} scored {lose_pts:.2f} and STILL ate an L.",
            f"Shootout carnage ({combined:.2f} total): {w_mvp_txt} lifted {w_name} past {l_mvp_txt} by {margin:.2f}. Brutal beat for {l_name}.",
        ], seed)

    if l_top_bench and l_top_bench["points"] >= 18.0 and l_top_bench["points"] >= margin * 0.75:
        return pick([
            f"Fire the coaching staff: {l_name} left {l_top_bench['name']} ({l_top_bench['points']:.1f} pts) rotting on the bench and lost to {w_name} by {margin:.2f}.",
            f"Peak bench malpractice: {l_name} benched {l_top_bench['name']} ({l_top_bench['points']:.1f}) and handed {w_name} a {margin:.2f}-point gift.",
        ], seed)

    if margin <= 7.5:
        return pick([
            f"Daylight robbery by {margin:.2f} pts: {w_name} {verb_close} {l_name} behind {w_mvp_txt}, leaving {l_name} staring at the stat-correction page.",
            f"Heartbreak in the trauma ward: {w_name} stole this one by {margin:.2f} pts — {l_name} is going to lose sleep over every single start/sit.",
        ], seed)

    if win_pts < mean_score - 8.0:
        return pick([
            f"Shameless schedule luck: {w_name} scored {round2(mean_score - win_pts):.2f} BELOW league average and still stole a {margin:.2f}-point W from {l_name}.",
            f"Fraud-watch victory: {w_name} limped to {win_pts:.2f} and got bailed out by {l_name}'s {lose_pts:.2f} no-show.",
        ], seed)

    if w_wins < w_losses and l_wins < l_losses and week >= 5:
        return pick([
            f"Cellar-bowl chaos: {w_name} took the basement brawl by {margin:.2f} behind {w_mvp_txt}, while {l_name} kept their eyes firmly on the 1.01.",
            f"Kids' table tussle: {w_name} ({w_wins}-{w_losses}) knocked off {l_name} ({l_wins}-{l_losses}) by {margin:.2f} — pure anti-tanking theater.",
        ], seed)

    return pick([
        f"{w_mvp_txt} paced {w_name} past {l_name} by {margin:.2f} pts"
        + (f", completely wasting {l_mvp_txt} for {l_name}." if l_mvp and l_mvp["points"] >= 22 else " with zero drama."),
        f"Clinical beatdown: {w_name} {verb_mid} {l_name} by {margin:.2f} pts behind {w_mvp_txt}.",
    ], seed)


def build_upcoming_preview(
    next_week: int,
    teams_by_roster: dict[int, dict[str, Any]],
    latest_standings: list[dict[str, Any]],
    cum: dict[int, dict[str, Any]],
    playoff_teams: int,
) -> dict[str, Any] | None:
    """Fetch next week's Sleeper schedule and build ruthless preview cards."""
    if next_week > 17:
        return None
    try:
        raw_next = fetch_json(f"{SLEEPER_BASE}/league/{LEAGUE_ID}/matchups/{next_week}")
    except Exception:
        return None
    if not raw_next:
        return None

    by_mid: dict[int, list[dict[str, Any]]] = {}
    for entry in raw_next:
        mid = entry.get("matchup_id")
        if mid is None:
            continue
        by_mid.setdefault(int(mid), []).append(entry)

    rank_map = {r["roster_id"]: r for r in latest_standings}
    next_theme = get_theme(next_week)
    previews: list[dict[str, Any]] = []

    for mid, pair in by_mid.items():
        if len(pair) != 2:
            continue
        rid_a = int(pair[0]["roster_id"])
        rid_b = int(pair[1]["roster_id"])
        ra, rb = rank_map[rid_a], rank_map[rid_b]
        # Order higher-ranked team first
        if rb["rank"] < ra["rank"]:
            rid_a, rid_b = rid_b, rid_a
            ra, rb = rb, ra

        scores_a = [x["points"] for x in cum[rid_a]["weekly_scores"]]
        scores_b = [x["points"] for x in cum[rid_b]["weekly_scores"]]
        avg_a = round2(statistics.mean(scores_a)) if scores_a else 0.0
        avg_b = round2(statistics.mean(scores_b)) if scores_b else 0.0
        rec3_a = round2(statistics.mean(scores_a[-3:])) if scores_a else 0.0
        rec3_b = round2(statistics.mean(scores_b[-3:])) if scores_b else 0.0

        power_a = avg_a * 0.65 + rec3_a * 0.35
        power_b = avg_b * 0.65 + rec3_b * 0.35
        fav_name = ra["team_name"] if power_a >= power_b else rb["team_name"]
        dog_name = rb["team_name"] if power_a >= power_b else ra["team_name"]
        edge = round2(abs(power_a - power_b))

        a_in = ra["rank"] <= playoff_teams
        b_in = rb["rank"] <= playoff_teams
        seed = next_week * 31 + mid * 13

        if a_in and b_in:
            stake = "Playoff Seeding Clash"
            priority = 1
            blurb = pick([
                f"Heavyweight collision for {next_theme['holiday']}: #{ra['rank']} {ra['team_name']} vs #{rb['rank']} {rb['team_name']}. Loser drops valuable bye/seeding leverage.",
                f"Contender check-in: {ra['team_name']} ({ra['record']}) and {rb['team_name']} ({rb['record']}) collide with playoff seeding on the line. Expect zero mercy.",
            ], seed)
        elif a_in and rb["rank"] <= playoff_teams + 2:
            stake = "Bubble Survival"
            priority = 2
            blurb = pick([
                f"Must-win triage for #{rb['rank']} {rb['team_name']} ({rb['record']}). Drop this to {ra['team_name']} and the playoff door slams shut.",
                f"Life-support week for {rb['team_name']}: beating #{ra['rank']} {ra['team_name']} keeps the dream alive — losing sends them straight to Max PF math.",
            ], seed)
        elif a_in and rb["rank"] >= 10:
            stake = "Trap Game / Massacre Watch"
            priority = 3
            blurb = pick([
                f"Classic trap alert: #{ra['rank']} {ra['team_name']} should handle #{rb['rank']} {rb['team_name']} ({rb['record']}), which means an upset would break the group chat.",
                f"David vs. Goliath on {next_theme['holiday']} week: {ra['team_name']} is hunting a routine W, while {rb['team_name']} is either playing spoiler or protecting 1.01.",
            ], seed)
        elif not a_in and not b_in and ra["rank"] >= 9 and rb["rank"] >= 9:
            stake = "Cellar Bowl"
            priority = 5
            blurb = pick([
                f"Basement derby: {ra['team_name']} ({ra['record']}) vs {rb['team_name']} ({rb['record']}). Pride is on the line, though both managers are secretly eyeing draft capital.",
                f"Kids' table main event: {ra['team_name']} and {rb['team_name']} square off in a matchup only the Max PF tracker truly loves.",
            ], seed)
        else:
            stake = "Spoiler Alert"
            priority = 4
            blurb = pick([
                f"#{ra['rank']} {ra['team_name']} ({ra['record']}) can't afford a slip-up against #{rb['rank']} {rb['team_name']} ({rb['record']}) heading into {next_theme['edition']}.",
                f"No-excuses spot for {ra['team_name']} against {rb['team_name']}. {fav_name} enters with a +{edge:.1f} form edge over {dog_name}.",
            ], seed)

        previews.append({
            "matchup_id": mid,
            "priority": priority,
            "stake": stake,
            "favorite": fav_name,
            "edge": edge,
            "blurb": blurb,
            "team_a": {
                "roster_id": rid_a,
                "rank": ra["rank"],
                "team_name": ra["team_name"],
                "manager": ra["manager"],
                "avatar": ra["avatar"],
                "record": ra["record"],
                "streak": ra["streak"],
                "avg": avg_a,
            },
            "team_b": {
                "roster_id": rid_b,
                "rank": rb["rank"],
                "team_name": rb["team_name"],
                "manager": rb["manager"],
                "avatar": rb["avatar"],
                "record": rb["record"],
                "streak": rb["streak"],
                "avg": avg_b,
            },
        })

    previews.sort(key=lambda x: (x["priority"], x["team_a"]["rank"]))
    return {
        "week": next_week,
        "theme": {
            "id": next_theme["id"],
            "motif": next_theme["motif"],
            "holiday": next_theme["holiday"],
            "edition": next_theme["edition"],
            "accent": next_theme["accent"],
        },
        "matchups": previews,
    }


def build_clinching_scenarios(
    next_week: int,
    playoff_week_start: int,
    playoff_teams: int,
    latest_standings: list[dict[str, Any]],
    upcoming: dict[str, Any] | None,
) -> dict[str, Any] | None:
    """Compute exact First-Round Bye & Playoff clinching scenarios for the regular-season finale."""
    if next_week != playoff_week_start - 1 or not latest_standings or len(latest_standings) < playoff_teams + 1:
        return None

    opp_by_roster: dict[int, dict[str, Any]] = {}
    if upcoming and upcoming.get("matchups"):
        for m in upcoming["matchups"]:
            ta, tb = m["team_a"], m["team_b"]
            opp_by_roster[ta["roster_id"]] = tb
            opp_by_roster[tb["roster_id"]] = ta

    seed6 = latest_standings[playoff_teams - 1]
    seed7 = latest_standings[playoff_teams]
    field_locked = (seed6["wins"] - seed7["wins"]) >= 2

    top6 = latest_standings[:playoff_teams]
    s1, s2, s3 = top6[0], top6[1], top6[2]

    def pf_diff(a: dict[str, Any], b: dict[str, Any]) -> float:
        return round2(a["pf"] - b["pf"])

    def need_outscore(a: dict[str, Any], b: dict[str, Any]) -> float:
        return round2(b["pf"] - a["pf"] + 0.01)

    scenarios: list[dict[str, Any]] = []
    for team in top6:
        rid = team["roster_id"]
        opp = opp_by_roster.get(rid)
        opp_name = opp["team_name"] if opp else "TBD"
        opp_rec = opp["record"] if opp else ""
        w = team["wins"]
        paths: list[str] = []
        tier = "Contender"
        tier_cls = "neutral"
        take = ""

        # Compute exact paths to finish Top 2 (First-Round Bye; tiebreaker = Total PF)
        if team["rank"] == 1 and w > s2["wins"]:
            # 1-game lead over #2 and #3
            paths = [
                f"Win vs {opp_name}",
                f"{s2['team_name']} loss",
                f"{s3['team_name']} loss",
                f"Stay ahead of {s3['team_name']} in total PF (lead: {pf_diff(team, s3):.2f})",
                f"Stay ahead of {s2['team_name']} in total PF (lead: {pf_diff(team, s2):.2f})",
            ]
            tier = "Virtual Lock"
            tier_cls = "lock"
            take = (
                f"Clinched playoffs and practically glued to a bye — would need a loss AND wins by both "
                f"{s2['team_name']} and {s3['team_name']} plus massive PF swings to fall out of the Top 2."
            )
        elif team["rank"] == 2 and w == s3["wins"] and w == s1["wins"] - 1:
            lead_s3 = pf_diff(team, s3)
            need_s1 = need_outscore(team, s1)
            paths = [
                f"Win vs {opp_name} + {s3['team_name']} loss",
                (
                    f"Win + Stay ahead of {s3['team_name']} in total PF (lead: {lead_s3:.2f})"
                    if lead_s3 >= 0
                    else f"Win + Outscore {s3['team_name']} by {need_outscore(team, s3):.2f}+ in Week {next_week}"
                ),
                f"Win + {s1['team_name']} loss + Outscore {s1['team_name']} by {need_s1:.2f}+ in Week {next_week}",
            ]
            tier = "Controls Destiny"
            tier_cls = "control"
            take = (
                f"Simple assignment: beat {opp_name} and protect a {lead_s3:.2f}-point PF cushion over {s3['team_name']} "
                f"to lock in the #2 bye — or steal #1 if {s1['team_name']} stumbles."
            )
        elif team["rank"] == 3 and w == s2["wins"] and w == s1["wins"] - 1:
            need_s2 = need_outscore(team, s2)
            need_s1 = need_outscore(team, s1)
            paths = [
                f"Win vs {opp_name} + {s2['team_name']} loss",
                f"Win + Outscore {s2['team_name']} by {need_s2:.2f}+ in Week {next_week}",
                f"Win + {s1['team_name']} loss + Outscore {s1['team_name']} by {need_s1:.2f}+ in Week {next_week}",
            ]
            tier = "Needs Help"
            tier_cls = "help"
            take = (
                f"Handle business against {opp_name} and root hard for a {s2['team_name']} slip-up — "
                f"otherwise it takes a {need_s2:.2f}-point explosion to jump into the bye."
            )
        elif w == s2["wins"] - 1:
            # 1 game behind #2 and #3: must win + both #2 and #3 lose + win PF tiebreaker over all 9-5 teams
            rivals = [r for r in top6 if r["roster_id"] != rid and r["rank"] >= 2]
            parts = [f"Win vs {opp_name}", f"{s2['team_name']} loss", f"{s3['team_name']} loss"]
            needs_count = 0
            for rv in rivals:
                # If this rival plays team directly, team winning already guarantees rival has <= w wins (8-6)
                if opp and rv["roster_id"] == opp["roster_id"]:
                    continue
                diff = pf_diff(team, rv)
                if diff >= 0:
                    parts.append(f"Stay ahead of {rv['team_name']} in PF (lead: {diff:.2f})")
                else:
                    needs_count += 1
                    parts.append(f"Outscore {rv['team_name']} by {need_outscore(team, rv):.2f}+ in Week {next_week}")
            paths = [" + ".join(parts)]
            if needs_count <= 1 and need_outscore(team, s2) < 15:
                tier = "Live Chaos Path"
                tier_cls = "chaos"
                take = (
                    f"Only {need_outscore(team, s2):.2f} PF behind {s2['team_name']}! Beat {opp_name} and get "
                    f"losses from both 9-4 squads to crash the bye party."
                )
            elif needs_count <= 2:
                tier = "Longshot Chaos"
                tier_cls = "chaos"
                take = (
                    f"Needs a win over {opp_name}, losses from both {s2['team_name']} and {s3['team_name']}, "
                    f"and a massive {need_outscore(team, s2):.2f}+ point surge over {s2['team_name']}."
                )
            else:
                tier = "Miracle Parlay"
                tier_cls = "miracle"
                take = (
                    f"Mathematically alive on a ventilator: needs a win over {opp_name}, double upsets above, "
                    f"and a historic 130+ point Week {next_week} PF swing."
                )
        else:
            paths = [f"Win vs {opp_name} and win tiebreakers for Top 2 seed"]

        scenarios.append({
            "seed": team["rank"],
            "roster_id": rid,
            "team_name": team["team_name"],
            "manager": team["manager"],
            "avatar": team["avatar"],
            "record": team["record"],
            "streak": team["streak"],
            "pf": team["pf"],
            "opponent": opp_name,
            "opponent_record": opp_rec,
            "tier": tier,
            "tier_cls": tier_cls,
            "goal": "Clinches First-Round Bye with:",
            "paths": paths,
            "take": take,
        })

    # Find highest-PF eliminated team for maximum league-chat banter
    elim = latest_standings[playoff_teams:]
    unluckiest_elim = max(elim, key=lambda r: r["pf"]) if elim else None
    banner_sub = (
        f"All 6 playoff spots are locked heading into Week {next_week} — and all 6 contenders are still mathematically alive for a First-Round Bye (Seeds 1 & 2)."
        if field_locked
        else f"Regular-season finale stakes for Week {next_week}: every path to a First-Round Bye and playoff lock."
    )
    if field_locked and unluckiest_elim:
        pf_rank = sorted(latest_standings, key=lambda r: r["pf"], reverse=True).index(unluckiest_elim) + 1
        banner_sub += (
            f" Pour one out for #{unluckiest_elim['rank']} {unluckiest_elim['team_name']} ({unluckiest_elim['record']}), "
            f"eliminated despite ranking #{pf_rank} in total PF ({unluckiest_elim['pf']:,.2f})."
        )

    return {
        "week": next_week,
        "field_locked": field_locked,
        "headline": f"Week {next_week} Playoff & Bye Clinching Scenarios",
        "banner": banner_sub,
        "scenarios": scenarios,
    }


def build_playoff_stage(
    reg_season_weeks: int,
    playoff_week_start: int,
    playoff_teams: int,
    reg_standings: list[dict[str, Any]],
    teams_by_roster: dict[int, dict[str, Any]],
) -> dict[str, Any] | None:
    """Build Playoffs & Championship stage 100% from Sleeper winners_bracket, losers_bracket, and matchups/15..17."""
    if reg_season_weeks < playoff_week_start - 1 or not reg_standings:
        return None
    try:
        wb = fetch_json(f"{SLEEPER_BASE}/league/{LEAGUE_ID}/winners_bracket")
        lb = fetch_json(f"{SLEEPER_BASE}/league/{LEAGUE_ID}/losers_bracket")
        m15 = fetch_json(f"{SLEEPER_BASE}/league/{LEAGUE_ID}/matchups/{playoff_week_start}")
        m16 = fetch_json(f"{SLEEPER_BASE}/league/{LEAGUE_ID}/matchups/{playoff_week_start + 1}")
        m17 = fetch_json(f"{SLEEPER_BASE}/league/{LEAGUE_ID}/matchups/{playoff_week_start + 2}")
    except Exception:
        return None
    if not wb:
        return None

    pts15 = {int(e["roster_id"]): round2(float(e.get("points") or 0.0)) for e in (m15 or [])}
    pts16 = {int(e["roster_id"]): round2(float(e.get("points") or 0.0)) for e in (m16 or [])}
    pts17 = {int(e["roster_id"]): round2(float(e.get("points") or 0.0)) for e in (m17 or [])}

    w15_done = sum(pts15.values()) > 0
    w16_done = sum(pts16.values()) > 0
    w17_done = sum(pts17.values()) > 0
    if not (w15_done and w16_done):
        return None

    by_rid = {r["roster_id"]: r for r in reg_standings}

    def card(rid: int, extra: dict[str, Any] | None = None) -> dict[str, Any]:
        r = by_rid[rid]
        out: dict[str, Any] = {
            "roster_id": rid,
            "seed": r["rank"],
            "team_name": r["team_name"],
            "manager": r["manager"],
            "avatar": r["avatar"],
            "reg_record": r["record"],
            "streak": r["streak"],
            "pf": r["pf"],
            "max_pf": teams_by_roster[rid]["max_pf"],
        }
        if extra:
            out.update(extra)
        return out

    def resolve_pair(t1: int, t2: int, pts_map: dict[int, float]) -> tuple[int, int, float, float, float]:
        p1, p2 = pts_map.get(t1, 0.0), pts_map.get(t2, 0.0)
        if p1 >= p2:
            return t1, t2, p1, p2, round2(p1 - p2)
        return t2, t1, p2, p1, round2(p2 - p1)

    # Round 1 (Week 15) — Winners Bracket
    round1: list[dict[str, Any]] = []
    byes: list[dict[str, Any]] = []
    semifinals: list[dict[str, Any]] = []
    fifth_place: dict[str, Any] | None = None

    for node in wb:
        r_num = node.get("r")
        p_num = node.get("p")
        t1, t2 = node.get("t1"), node.get("t2")

        if r_num == 1 and t1 and t2:
            wid, lid, wp, lp, margin = resolve_pair(int(t1), int(t2), pts15)
            round1.append({
                "m": node.get("m"),
                "label": f"Round 1 · Week {playoff_week_start} Final (#{by_rid[wid]['rank']} over #{by_rid[lid]['rank']})",
                "margin": margin,
                "winner": card(wid, {"points": wp}),
                "loser": card(lid, {"points": lp}),
                "note": f"{by_rid[wid]['team_name']} defeated {by_rid[lid]['team_name']} {wp:.2f}–{lp:.2f} (+{margin:.2f}) to advance to the Semifinals.",
            })

        if r_num == 2 and not p_num and t1 and t2:
            t1, t2 = int(t1), int(t2)
            # t1 in r==2 is the bye seed (#1 or #2)
            byes.append(card(t1, {
                "note": (
                    f"Earned #{by_rid[t1]['rank']} Seed First-Round Bye in Week {playoff_week_start}."
                )
            }))
            wid, lid, wp, lp, margin = resolve_pair(t1, t2, pts16)
            semifinals.append({
                "m": node.get("m"),
                "label": f"Semifinal · Week {playoff_week_start + 1} Final",
                "margin": margin,
                "winner": card(wid, {"points": wp}),
                "loser": card(lid, {"points": lp}),
                "note": f"{by_rid[wid]['team_name']} beat {by_rid[lid]['team_name']} {wp:.2f}–{lp:.2f} (+{margin:.2f}) to advance to the Week {playoff_week_start + 2} Championship.",
            })

        if r_num == 2 and p_num == 5 and t1 and t2:
            wid, lid, wp, lp, margin = resolve_pair(int(t1), int(t2), pts16)
            fifth_place = {
                "label": f"5th Place Game · Week {playoff_week_start + 1} Final",
                "margin": margin,
                "winner": card(wid, {"points": wp}),
                "loser": card(lid, {"points": lp}),
                "note": f"{by_rid[wid]['team_name']} defeated {by_rid[lid]['team_name']} {wp:.2f}–{lp:.2f} (+{margin:.2f}) for 5th place.",
            }

    round1.sort(key=lambda x: x["m"])
    semifinals.sort(key=lambda x: x["m"])
    byes.sort(key=lambda x: x["seed"])

    # Championship (Week 17) & 3rd Place Matchup (derived strictly from Semifinal winners/losers)
    champ_a_id = semifinals[0]["winner"]["roster_id"]
    champ_b_id = semifinals[1]["winner"]["roster_id"]
    third_a_id = semifinals[0]["loser"]["roster_id"]
    third_b_id = semifinals[1]["loser"]["roster_id"]
    if by_rid[champ_b_id]["rank"] < by_rid[champ_a_id]["rank"]:
        champ_a_id, champ_b_id = champ_b_id, champ_a_id
    if by_rid[third_b_id]["rank"] < by_rid[third_a_id]["rank"]:
        third_a_id, third_b_id = third_b_id, third_a_id

    champ_node = next((n for n in wb if n.get("p") == 1), {})
    champion_declared = bool(w17_done and champ_node.get("w"))

    # Losers / Toilet Bowl Bracket (Weeks 15 & 16 from Sleeper /losers_bracket + /matchups)
    consolation_games: list[dict[str, Any]] = []
    toilet_bowl_final: dict[str, Any] | None = None
    tb_losers: list[int] = []
    for node in (lb or []):
        r_num = node.get("r")
        p_num = node.get("p")
        t1, t2 = node.get("t1"), node.get("t2")
        if r_num == 2 and t1 and t2:
            wid, lid, wp, lp, margin = resolve_pair(int(t1), int(t2), pts16)
            if p_num == 5:
                consolation_games.append({
                    "label": f"7th/8th Consolation · Week {playoff_week_start + 1} Final",
                    "margin": margin,
                    "winner": card(wid, {"points": wp}),
                    "loser": card(lid, {"points": lp}),
                    "note": f"{by_rid[wid]['team_name']} edged {by_rid[lid]['team_name']} {wp:.2f}–{lp:.2f} (+{margin:.2f}) in the 7th/8th consolation game.",
                })
            else:
                tb_losers.append(lid)
                consolation_games.append({
                    "label": f"Toilet Bowl Semifinal · Week {playoff_week_start + 1} Final",
                    "margin": margin,
                    "winner": card(wid, {"points": wp}),
                    "loser": card(lid, {"points": lp}),
                    "note": f"{by_rid[wid]['team_name']} beat {by_rid[lid]['team_name']} {wp:.2f}–{lp:.2f} (+{margin:.2f}) to escape the Toilet Bowl; {by_rid[lid]['team_name']} advances to the Week {playoff_week_start + 2} Toilet Bowl Final.",
                })
    if len(tb_losers) == 2:
        toilet_bowl_final = {
            "label": f"Week {playoff_week_start + 2} · Toilet Bowl Final",
            "status_badge": "Upcoming · Loser Takes Toilet Bowl",
            "team_a": card(tb_losers[0]),
            "team_b": card(tb_losers[1]),
        }

    # Regular Season Scoring Champion (strictly Weeks 1-14 PF)
    scoring_champ = max(reg_standings, key=lambda r: r["pf"])
    semi_high = max(semifinals, key=lambda m: m["winner"]["points"])
    r1_high = max(round1, key=lambda m: m["winner"]["points"])

    champ_a = by_rid[champ_a_id]
    champ_b = by_rid[champ_b_id]

    def semi_summary(rid: int) -> str:
        s = next(m for m in semifinals if m["winner"]["roster_id"] == rid)
        r1 = next((m for m in round1 if m["winner"]["roster_id"] == rid), None)
        if r1:
            return f"Round 1: {r1['winner']['points']:.2f} def. {r1['loser']['team_name']} ({r1['loser']['points']:.2f}) → Semis: {s['winner']['points']:.2f} def. {s['loser']['team_name']} ({s['loser']['points']:.2f})"
        return f"Round 1 Bye → Semis: {s['winner']['points']:.2f} def. {s['loser']['team_name']} ({s['loser']['points']:.2f})"

    def semi_loss_summary(rid: int) -> str:
        s = next(m for m in semifinals if m["loser"]["roster_id"] == rid)
        r1 = next((m for m in round1 if m["winner"]["roster_id"] == rid), None)
        if r1:
            return f"Round 1: {r1['winner']['points']:.2f} def. {r1['loser']['team_name']} ({r1['loser']['points']:.2f}) → Lost Semis {s['loser']['points']:.2f}–{s['winner']['points']:.2f}"
        return f"Round 1 Bye → Lost Semis {s['loser']['points']:.2f}–{s['winner']['points']:.2f} to {s['winner']['team_name']}"

    return {
        "mode": "championship_week",
        "dispatch_date": dt.datetime.now(dt.timezone.utc).strftime("%b %d, %Y"),
        "championship_week": playoff_week_start + 2,
        "champion_declared": champion_declared,
        "theme": {
            "id": "new-years-championship",
            "motif": "trophy",
            "holiday": "New Year's Championship Week",
            "edition": f"Championship Week {playoff_week_start + 2}",
            "accent": "#EAB308",
            "accent_soft": "rgba(234, 179, 8, 0.16)",
            "tagline": f"Two rounds of playoff carnage are in the books — #{champ_a['rank']} {champ_a['team_name']} vs #{champ_b['rank']} {champ_b['team_name']} for the 2026 title in Week {playoff_week_start + 2}. No champion yet.",
        },
        "hero": {
            "headline": "Tier 1 Trauma: Championship Week",
            "deck": (
                f"#{champ_a['rank']} {champ_a['team_name']} ({semifinals[0]['winner']['points']:.2f}) and "
                f"#{champ_b['rank']} {champ_b['team_name']} ({semifinals[1]['winner']['points']:.2f}) survived the Week {playoff_week_start + 1} Semifinals "
                f"to set up the Week {playoff_week_start + 2} Championship showdown — no champion yet."
            ),
            "vitals": [
                {
                    "label": f"Week {playoff_week_start + 2} Championship",
                    "value": f"#{champ_a['rank']} vs #{champ_b['rank']}",
                    "sub": f"{champ_a['team_name']} vs {champ_b['team_name']} · No Champion Yet",
                    "cls": "holiday",
                },
                {
                    "label": f"Semifinal High (W{playoff_week_start + 1})",
                    "value": f"{semi_high['winner']['points']:.2f}",
                    "sub": f"{semi_high['winner']['team_name']} (+{semi_high['margin']:.2f})",
                    "cls": "crimson",
                },
                {
                    "label": f"Round 1 High (W{playoff_week_start})",
                    "value": f"{r1_high['winner']['points']:.2f}",
                    "sub": f"{r1_high['winner']['team_name']} (+{r1_high['margin']:.2f})",
                    "cls": "",
                },
                {
                    "label": "Reg. Season Scoring Champ",
                    "value": f"{scoring_champ['pf']:,.2f}",
                    "sub": f"{scoring_champ['team_name']} ({scoring_champ['record']}, W1–14)",
                    "cls": "",
                },
            ],
        },
        "ward_report": {
            "big_num": f"W{playoff_week_start + 2}",
            "big_caption": f"Championship Week is set: #{champ_a['rank']} {champ_a['team_name']} vs #{champ_b['rank']} {champ_b['team_name']}. No champion has been crowned yet.",
            "headline": "Two Rounds Down, One Title Match Left in the Trauma Ward",
            "paragraphs": [
                (
                    f"Round 1 (Week {playoff_week_start}) opened with twin blowouts while #{byes[0]['seed']} {byes[0]['team_name']} "
                    f"and #{byes[1]['seed']} {byes[1]['team_name']} rested on First-Round Byes: "
                    f"#{round1[0]['winner']['seed']} {round1[0]['winner']['team_name']} detonated for {round1[0]['winner']['points']:.2f} "
                    f"to eliminate #{round1[0]['loser']['seed']} {round1[0]['loser']['team_name']} ({round1[0]['loser']['points']:.2f}), "
                    f"and #{round1[1]['winner']['seed']} {round1[1]['winner']['team_name']} rolled past "
                    f"#{round1[1]['loser']['seed']} {round1[1]['loser']['team_name']} {round1[1]['winner']['points']:.2f}–{round1[1]['loser']['points']:.2f}."
                ),
                (
                    f"In the Week {playoff_week_start + 1} Semifinals, #{semifinals[0]['winner']['seed']} {semifinals[0]['winner']['team_name']} "
                    f"posted {semifinals[0]['winner']['points']:.2f} to defeat #{semifinals[0]['loser']['seed']} {semifinals[0]['loser']['team_name']} "
                    f"({semifinals[0]['loser']['points']:.2f}), while #{semifinals[1]['winner']['seed']} {semifinals[1]['winner']['team_name']} "
                    f"upset #{semifinals[1]['loser']['seed']} {semifinals[1]['loser']['team_name']} "
                    f"{semifinals[1]['winner']['points']:.2f}–{semifinals[1]['loser']['points']:.2f}. "
                    + (
                        f"In the 5th-place game, {fifth_place['winner']['team_name']} defeated {fifth_place['loser']['team_name']} "
                        f"{fifth_place['winner']['points']:.2f}–{fifth_place['loser']['points']:.2f}."
                        if fifth_place else ""
                    )
                ),
                (
                    f"Now all eyes turn to Week {playoff_week_start + 2}: #{champ_a['rank']} {champ_a['team_name']} vs "
                    f"#{champ_b['rank']} {champ_b['team_name']} for the 2026 Tier 1 Dynasty title — no champion yet."
                ),
            ],
        },
        "chat_blurb": (
            f"🏆 TIER 1 TRAUMA — CHAMPIONSHIP WEEK {playoff_week_start + 2} (NO CHAMPION YET) 🏆\n"
            f"⚔️ Finals: #{champ_a['rank']} {champ_a['team_name']} vs #{champ_b['rank']} {champ_b['team_name']}\n"
            f"🔥 Semis (W{playoff_week_start + 1}): {semifinals[0]['winner']['team_name']} {semifinals[0]['winner']['points']:.2f} def. {semifinals[0]['loser']['team_name']} {semifinals[0]['loser']['points']:.2f} | "
            f"{semifinals[1]['winner']['team_name']} {semifinals[1]['winner']['points']:.2f} def. {semifinals[1]['loser']['team_name']} {semifinals[1]['loser']['points']:.2f}\n"
            f"💥 Round 1 (W{playoff_week_start}): {round1[0]['winner']['team_name']} {round1[0]['winner']['points']:.2f} def. {round1[0]['loser']['team_name']} {round1[0]['loser']['points']:.2f} | "
            f"{round1[1]['winner']['team_name']} {round1[1]['winner']['points']:.2f} def. {round1[1]['loser']['team_name']} {round1[1]['loser']['points']:.2f}\n"
            + (
                f"🏅 5th Place (W{playoff_week_start + 1}): {fifth_place['winner']['team_name']} {fifth_place['winner']['points']:.2f} def. {fifth_place['loser']['team_name']} {fifth_place['loser']['points']:.2f}"
                if fifth_place else ""
            )
        ),
        "scoring_champion": {
            "roster_id": scoring_champ["roster_id"],
            "team_name": scoring_champ["team_name"],
            "manager": scoring_champ["manager"],
            "avatar": scoring_champ["avatar"],
            "record": scoring_champ["record"],
            "streak": scoring_champ["streak"],
            "pf": scoring_champ["pf"],
            "ppg": round2(scoring_champ["pf"] / max(1, reg_season_weeks)),
            "max_pf": teams_by_roster[scoring_champ["roster_id"]]["max_pf"],
        },
        "championship": {
            "label": f"Week {playoff_week_start + 2} Championship · Finals",
            "status_badge": "Upcoming · No Champion Yet" if not champion_declared else "Final",
            "team_a": card(champ_a_id, {"path": semi_summary(champ_a_id)}),
            "team_b": card(champ_b_id, {"path": semi_summary(champ_b_id)}),
            "storyline": (
                f"The #{champ_a['rank']} seed and regular-season scoring champion meets the #{champ_b['rank']} seed in Week {playoff_week_start + 2}. "
                f"Both squads cleared 140+ in the Semifinals — title is on the line, no champion yet."
            ),
        },
        "third_place": {
            "label": f"Week {playoff_week_start + 2} · 3rd Place Matchup",
            "status_badge": "Upcoming · Semifinal Losers",
            "team_a": card(third_a_id, {"path": semi_loss_summary(third_a_id)}),
            "team_b": card(third_b_id, {"path": semi_loss_summary(third_b_id)}),
        },
        "semifinals": semifinals,
        "fifth_place": fifth_place,
        "round1": round1,
        "byes": byes,
        "consolation_games": consolation_games,
        "toilet_bowl_final": toilet_bowl_final,
    }


def build_data() -> dict[str, Any]:
    league = fetch_json(f"{SLEEPER_BASE}/league/{LEAGUE_ID}")
    nfl_state = fetch_json(f"{SLEEPER_BASE}/state/nfl")
    users = fetch_json(f"{SLEEPER_BASE}/league/{LEAGUE_ID}/users")
    rosters = fetch_json(f"{SLEEPER_BASE}/league/{LEAGUE_ID}/rosters")

    season = int(league.get("season", 2026))
    playoff_teams = int(league.get("settings", {}).get("playoff_teams", 6))
    playoff_week_start = int(league.get("settings", {}).get("playoff_week_start", 15))
    leg = int(league.get("settings", {}).get("leg", 1))
    display_week = int(nfl_state.get("display_week") or leg)
    # Regular-season totals MUST be strictly Weeks 1..(playoff_week_start - 1)
    max_reg_week = min(playoff_week_start - 1, max(leg, display_week))

    user_map = {u["user_id"]: u for u in users}
    teams_by_roster: dict[int, dict[str, Any]] = {}
    for r in rosters:
        rid = int(r["roster_id"])
        u = user_map.get(r.get("owner_id"), {})
        meta = u.get("metadata") or {}
        team_name = (meta.get("team_name") or u.get("display_name") or f"Team {rid}").strip()
        team_name = team_name.replace("\u2019", "'")
        manager = u.get("display_name") or f"Manager {rid}"
        avatar_id = meta.get("avatar") or u.get("avatar")
        if avatar_id and not str(avatar_id).startswith("http"):
            avatar_url = f"https://sleepercdn.com/avatars/thumbs/{avatar_id}"
        else:
            avatar_url = avatar_id or ""

        s = r.get("settings") or {}
        pf = round2(s.get("fpts", 0) + s.get("fpts_decimal", 0) / 100.0)
        max_pf = round2(s.get("ppts", 0) + s.get("ppts_decimal", 0) / 100.0)
        pa = round2(s.get("fpts_against", 0) + s.get("fpts_against_decimal", 0) / 100.0)
        teams_by_roster[rid] = {
            "roster_id": rid,
            "team_name": team_name,
            "manager": manager,
            "avatar": avatar_url,
            "wins": int(s.get("wins", 0)),
            "losses": int(s.get("losses", 0)),
            "ties": int(s.get("ties", 0)),
            "pf": pf,
            "max_pf": max_pf,
            "pa": pa,
            "efficiency": round2((pf / max_pf * 100.0) if max_pf > 0 else 0.0),
        }

    raw_matchups_by_week: dict[int, list[dict[str, Any]]] = {}
    needed_player_ids: set[str] = set()
    completed_weeks: list[int] = []

    for w in range(1, max_reg_week + 1):
        mdata = fetch_json(f"{SLEEPER_BASE}/league/{LEAGUE_ID}/matchups/{w}")
        if not mdata:
            continue
        total_pts = sum(float(entry.get("points") or 0.0) for entry in mdata)
        if total_pts <= 0:
            continue
        completed_weeks.append(w)
        raw_matchups_by_week[w] = mdata
        for entry in mdata:
            for pid in (entry.get("players") or []):
                needed_player_ids.add(str(pid))

    players = load_or_fetch_players(needed_player_ids)

    cum: dict[int, dict[str, Any]] = {
        rid: {
            "wins": 0,
            "losses": 0,
            "ties": 0,
            "pf": 0.0,
            "pa": 0.0,
            "streak_type": "",
            "streak_len": 0,
            "all_play_w": 0,
            "all_play_l": 0,
            "weekly_scores": [],
        }
        for rid in teams_by_roster
    }

    weeks_out: list[dict[str, Any]] = []
    latest_week = completed_weeks[-1] if completed_weeks else 1

    for w in completed_weeks:
        mdata = raw_matchups_by_week[w]
        theme = get_theme(w)

        by_mid: dict[int, list[dict[str, Any]]] = {}
        for entry in mdata:
            mid = entry.get("matchup_id")
            if mid is None:
                continue
            by_mid.setdefault(int(mid), []).append(entry)

        pre_ranks: dict[int, int] = {}
        if w > 1:
            pre_sorted = sorted(
                teams_by_roster.keys(),
                key=lambda r: (cum[r]["wins"], cum[r]["pf"], cum[r]["pa"]),
                reverse=True,
            )
            pre_ranks = {r: idx + 1 for idx, r in enumerate(pre_sorted)}

        week_scores_list = [(int(e["roster_id"]), round2(float(e.get("points") or 0.0))) for e in mdata]
        scores_only = [pts for _, pts in week_scores_list]
        mean_score = round2(statistics.mean(scores_only)) if scores_only else 0.0
        median_score = round2(statistics.median(scores_only)) if scores_only else 0.0

        for rid, pts in week_scores_list:
            ap_w = sum(1 for orid, opts in week_scores_list if orid != rid and pts > opts)
            ap_l = sum(1 for orid, opts in week_scores_list if orid != rid and pts < opts)
            cum[rid]["all_play_w"] += ap_w
            cum[rid]["all_play_l"] += ap_l
            cum[rid]["weekly_scores"].append({"week": w, "points": pts})

        matchups_out: list[dict[str, Any]] = []
        bench_regrets: list[dict[str, Any]] = []
        top_starters_league: list[dict[str, Any]] = []

        def extract_lineup(entry: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
            pp = entry.get("players_points") or {}
            starters_set = set(str(x) for x in (entry.get("starters") or []) if x and x != "0")
            starters_list = []
            bench_list = []
            for pid_raw, pval in pp.items():
                pid = str(pid_raw)
                pinfo = players.get(pid, {"name": f"Player {pid}", "pos": "FLEX", "team": "FA"})
                item = {
                    "id": pid,
                    "name": pinfo["name"],
                    "pos": pinfo["pos"],
                    "team": pinfo["team"],
                    "points": round2(float(pval or 0.0)),
                }
                if pid in starters_set:
                    starters_list.append(item)
                else:
                    bench_list.append(item)
            starters_list.sort(key=lambda x: x["points"], reverse=True)
            bench_list.sort(key=lambda x: x["points"], reverse=True)
            return starters_list, bench_list

        for mid, pair in by_mid.items():
            if len(pair) != 2:
                continue
            a, b = pair[0], pair[1]
            pts_a = round2(float(a.get("points") or 0.0))
            pts_b = round2(float(b.get("points") or 0.0))
            if pts_a >= pts_b:
                win_e, lose_e = a, b
                win_pts, lose_pts = pts_a, pts_b
            else:
                win_e, lose_e = b, a
                win_pts, lose_pts = pts_b, pts_a

            wid = int(win_e["roster_id"])
            lid = int(lose_e["roster_id"])
            is_tie = abs(win_pts - lose_pts) < 0.001
            margin = round2(win_pts - lose_pts)

            cum[wid]["pf"] = round2(cum[wid]["pf"] + win_pts)
            cum[wid]["pa"] = round2(cum[wid]["pa"] + lose_pts)
            cum[lid]["pf"] = round2(cum[lid]["pf"] + lose_pts)
            cum[lid]["pa"] = round2(cum[lid]["pa"] + win_pts)

            if is_tie:
                cum[wid]["ties"] += 1
                cum[lid]["ties"] += 1
            else:
                cum[wid]["wins"] += 1
                cum[lid]["losses"] += 1
                if cum[wid]["streak_type"] == "W":
                    cum[wid]["streak_len"] += 1
                else:
                    cum[wid]["streak_type"] = "W"
                    cum[wid]["streak_len"] = 1
                if cum[lid]["streak_type"] == "L":
                    cum[lid]["streak_len"] += 1
                else:
                    cum[lid]["streak_type"] = "L"
                    cum[lid]["streak_len"] = 1

            w_starters, w_bench = extract_lineup(win_e)
            l_starters, l_bench = extract_lineup(lose_e)

            for st in w_starters[:2]:
                top_starters_league.append({**st, "team_name": teams_by_roster[wid]["team_name"], "roster_id": wid})
            for st in l_starters[:2]:
                top_starters_league.append({**st, "team_name": teams_by_roster[lid]["team_name"], "roster_id": lid})

            for rid_x, b_list, won_flag, m_val in [(wid, w_bench, True, margin), (lid, l_bench, False, margin)]:
                if b_list:
                    top_b = b_list[0]
                    bench_regrets.append({
                        "roster_id": rid_x,
                        "team_name": teams_by_roster[rid_x]["team_name"],
                        "player_name": top_b["name"],
                        "pos": top_b["pos"],
                        "points": top_b["points"],
                        "lost_matchup": not won_flag,
                        "margin": m_val,
                    })

            upset_delta = 0
            if pre_ranks and not is_tie:
                upset_delta = pre_ranks.get(wid, 6) - pre_ranks.get(lid, 6)

            w_mvp = w_starters[0] if w_starters else None
            l_mvp = l_starters[0] if l_starters else None
            l_top_bench = l_bench[0] if l_bench else None

            w_name = teams_by_roster[wid]["team_name"]
            l_name = teams_by_roster[lid]["team_name"]
            combined = round2(win_pts + lose_pts)

            triage_note = build_roast_note(
                week=w,
                mid=mid,
                theme=theme,
                w_name=w_name,
                l_name=l_name,
                win_pts=win_pts,
                lose_pts=lose_pts,
                margin=margin,
                combined=combined,
                mean_score=mean_score,
                w_mvp=w_mvp,
                l_mvp=l_mvp,
                l_top_bench=l_top_bench,
                w_wins=cum[wid]["wins"],
                w_losses=cum[wid]["losses"],
                l_wins=cum[lid]["wins"],
                l_losses=cum[lid]["losses"],
            )

            matchups_out.append({
                "matchup_id": mid,
                "winner": {
                    "roster_id": wid,
                    "team_name": w_name,
                    "manager": teams_by_roster[wid]["manager"],
                    "avatar": teams_by_roster[wid]["avatar"],
                    "points": win_pts,
                    "record": f"{cum[wid]['wins']}-{cum[wid]['losses']}",
                    "top_starters": w_starters[:4],
                    "top_bench": w_bench[:2],
                },
                "loser": {
                    "roster_id": lid,
                    "team_name": l_name,
                    "manager": teams_by_roster[lid]["manager"],
                    "avatar": teams_by_roster[lid]["avatar"],
                    "points": lose_pts,
                    "record": f"{cum[lid]['wins']}-{cum[lid]['losses']}",
                    "top_starters": l_starters[:4],
                    "top_bench": l_bench[:2],
                },
                "margin": margin,
                "combined": combined,
                "upset_delta": upset_delta,
                "triage_note": triage_note,
            })

        matchups_out.sort(key=lambda m: (m["winner"]["points"], m["combined"]), reverse=True)

        standings_rows = []
        for rid, t in teams_by_roster.items():
            c = cum[rid]
            games = max(1, c["wins"] + c["losses"] + c["ties"])
            win_pct = round2(c["wins"] / games * 100.0)
            ap_pct = round2(c["all_play_w"] / max(1, c["all_play_w"] + c["all_play_l"]) * 100.0)
            standings_rows.append({
                "roster_id": rid,
                "team_name": t["team_name"],
                "manager": t["manager"],
                "avatar": t["avatar"],
                "wins": c["wins"],
                "losses": c["losses"],
                "ties": c["ties"],
                "record": f"{c['wins']}-{c['losses']}" + (f"-{c['ties']}" if c["ties"] else ""),
                "streak": format_streak(c["streak_type"], c["streak_len"]),
                "pf": round2(c["pf"]),
                "max_pf": t["max_pf"] if w == latest_week else None,
                "pa": round2(c["pa"]),
                "all_play": f"{c['all_play_w']}-{c['all_play_l']}",
                "all_play_pct": ap_pct,
                "luck_delta": round2(win_pct - ap_pct),
            })
        standings_rows.sort(key=lambda r: (r["wins"], r["pf"], r["pa"]), reverse=True)
        for idx, row in enumerate(standings_rows, start=1):
            row["rank"] = idx

        # Fraud Alert & Schedule Victim (for maximum league-chat banter!)
        biggest_fraud = max(standings_rows, key=lambda r: r["luck_delta"])
        biggest_victim = min(standings_rows, key=lambda r: r["luck_delta"])
        fraud_watch = {
            "fraud": {
                "team_name": biggest_fraud["team_name"],
                "record": biggest_fraud["record"],
                "all_play": biggest_fraud["all_play"],
                "luck_delta": biggest_fraud["luck_delta"],
                "roast": (
                    f"{biggest_fraud['team_name']} ({biggest_fraud['record']}) is riding +{biggest_fraud['luck_delta']:.1f}% "
                    f"schedule luck over their {biggest_fraud['all_play']} All-Play record. Paper tiger alert."
                ),
            },
            "victim": {
                "team_name": biggest_victim["team_name"],
                "record": biggest_victim["record"],
                "all_play": biggest_victim["all_play"],
                "luck_delta": biggest_victim["luck_delta"],
                "roast": (
                    f"{biggest_victim['team_name']} ({biggest_victim['record']}) owns a {biggest_victim['all_play']} All-Play "
                    f"mark ({biggest_victim['luck_delta']:.1f}% luck) — the schedule gods chose violence."
                ),
            },
        }

        scoring_bars = []
        opp_lookup = {}
        for m in matchups_out:
            opp_lookup[m["winner"]["roster_id"]] = (m["loser"]["team_name"], m["margin"], True)
            opp_lookup[m["loser"]["roster_id"]] = (m["winner"]["team_name"], -m["margin"], False)

        for rid, pts in sorted(week_scores_list, key=lambda x: x[1], reverse=True):
            opp_name, signed_margin, won = opp_lookup.get(rid, ("", 0.0, False))
            scoring_bars.append({
                "roster_id": rid,
                "team_name": teams_by_roster[rid]["team_name"],
                "manager": teams_by_roster[rid]["manager"],
                "points": pts,
                "won": won,
                "opponent": opp_name,
                "margin": signed_margin,
            })

        high_bar = scoring_bars[0]
        low_bar = scoring_bars[-1]
        closest_m = min(matchups_out, key=lambda m: m["margin"])
        upset_m = max(matchups_out, key=lambda m: (m["upset_delta"], -m["margin"]))
        shootout_m = max(matchups_out, key=lambda m: m["combined"])
        bench_regrets.sort(key=lambda b: (b["points"] + (6.0 if b["lost_matchup"] else 0.0)), reverse=True)
        worst_bench = bench_regrets[0] if bench_regrets else None
        top_starters_league.sort(key=lambda s: s["points"], reverse=True)

        aw = theme["awards"]
        awards_out = [
            {
                "key": "high",
                "title": aw["high"][0],
                "team": high_bar["team_name"],
                "stat": f"{high_bar['points']:.2f} pts",
                "detail": f"Lapped the field by +{round2(high_bar['points'] - mean_score):.2f} over the {mean_score:.2f} league average.",
            },
            {
                "key": "low",
                "title": aw["low"][0],
                "team": low_bar["team_name"],
                "stat": f"{low_bar['points']:.2f} pts",
                "detail": f"Cratered {round2(mean_score - low_bar['points']):.2f} pts below the Week {w} mean. Check for a pulse.",
            },
            {
                "key": "close",
                "title": aw["close"][0],
                "team": closest_m["winner"]["team_name"],
                "stat": f"+{closest_m['margin']:.2f} pts",
                "detail": f"Robbed {closest_m['loser']['team_name']} ({closest_m['winner']['points']:.2f}–{closest_m['loser']['points']:.2f}).",
            },
        ]
        if upset_m["upset_delta"] > 0 and upset_m["matchup_id"] != closest_m["matchup_id"]:
            awards_out.append({
                "key": "upset",
                "title": aw["upset"][0],
                "team": upset_m["winner"]["team_name"],
                "stat": f"#{pre_ranks[upset_m['winner']['roster_id']]} over #{pre_ranks[upset_m['loser']['roster_id']]}",
                "detail": f"Humiliated {upset_m['loser']['team_name']} {upset_m['winner']['points']:.2f}–{upset_m['loser']['points']:.2f}.",
            })
        else:
            awards_out.append({
                "key": "shootout",
                "title": "Shootout of the Week",
                "team": f"{shootout_m['winner']['team_name']} vs {shootout_m['loser']['team_name']}",
                "stat": f"{shootout_m['combined']:.2f} pts",
                "detail": f"{shootout_m['winner']['team_name']} survived the track meet {shootout_m['winner']['points']:.2f}–{shootout_m['loser']['points']:.2f}.",
            })
        if worst_bench:
            awards_out.append({
                "key": "bench",
                "title": aw["bench"][0],
                "team": worst_bench["team_name"],
                "stat": f"{worst_bench['points']:.1f} pts",
                "detail": f"Left {worst_bench['player_name']} ({worst_bench['pos']}) rotting on the pine"
                + (" in an L." if worst_bench["lost_matchup"] else "."),
            })

        high_matchup = next(m for m in matchups_out if m["winner"]["roster_id"] == high_bar["roster_id"])
        leader1, leader2 = standings_rows[0], standings_rows[1]
        seed6, seed7 = standings_rows[playoff_teams - 1], standings_rows[playoff_teams]
        cellar = standings_rows[-1]
        bubble_gap = seed6["wins"] - seed7["wins"]
        weeks_left = max(0, playoff_week_start - 1 - w)

        deck = (
            f"{high_bar['team_name']} {theme['verbs'][0]} {high_matchup['loser']['team_name']} "
            f"for {high_bar['points']:.2f} points while {low_bar['team_name']} flatlined at {low_bar['points']:.2f}, "
            f"and {closest_m['winner']['team_name']} robbed {closest_m['loser']['team_name']} by {closest_m['margin']:.2f} "
            f"in {league.get('name', 'Tier 1 Dynasty')}."
        )

        if bubble_gap >= 2:
            gap_phrase = f"two full games ({bubble_gap}W) clear of the #{playoff_teams + 1} bubble"
        elif bubble_gap == 1:
            gap_phrase = f"just one game ahead of the #{playoff_teams + 1} bubble"
        else:
            gap_phrase = f"clinging to a PF tiebreaker over {seed7['team_name']}"

        ward_headline = (
            f"{leader1['team_name']} Runs the Ward While {cellar['team_name']} Holds the Morgue Key"
            if w >= 8
            else f"{leader1['team_name']} Sets the Pace in {theme['edition']}"
        )

        ward_p1 = (
            f"Out of Week {w} ({theme['holiday']}), {leader1['team_name']} ({leader1['record']}, {leader1['streak']}) "
            f"and {leader2['team_name']} ({leader2['record']}, {leader2['streak']}) own the top of the ward. "
            f"At the cutoff, {seed6['team_name']} ({seed6['record']}) sits #{playoff_teams} — {gap_phrase} "
            f"with {weeks_left} regular-season {'week' if weeks_left == 1 else 'weeks'} left before Week {playoff_week_start} playoffs."
            if w < playoff_week_start
            else f"Postseason triage is live in Week {w} ({theme['holiday']}), headlined by {high_bar['team_name']}'s {high_bar['points']:.2f}-point detonation."
        )

        mvp1 = top_starters_league[0] if top_starters_league else None
        mvp2 = top_starters_league[1] if len(top_starters_league) > 1 else None
        ward_p2 = (
            f"Six teams cleared the {median_score:.2f} median while {low_bar['team_name']} dragged the league floor down to {low_bar['points']:.2f} "
            f"and {cellar['team_name']} ({cellar['record']}) anchored 12th place. "
            + (
                f"Weekly MVP fireworks belonged to {mvp1['name']} ({mvp1['points']:.1f} pts for {mvp1['team_name']})"
                + (f" and {mvp2['name']} ({mvp2['points']:.1f} pts for {mvp2['team_name']})." if mvp2 else ".")
                if mvp1 else ""
            )
        )

        # Ready-to-paste Group Chat Blurb for Sleeper / Text Chat
        chat_blurb = (
            f"🚨 TIER 1 TRAUMA — WEEK {w}: {theme['edition'].upper()} 🚨\n"
            f"🔥 {aw['high'][0]}: {high_bar['team_name']} ({high_bar['points']:.2f} pts)\n"
            f"💀 {aw['low'][0]}: {low_bar['team_name']} ({low_bar['points']:.2f} pts)\n"
            f"🔪 {aw['close'][0]}: {closest_m['winner']['team_name']} over {closest_m['loser']['team_name']} by {closest_m['margin']:.2f}\n"
            + (
                f"🪑 {aw['bench'][0]}: {worst_bench['team_name']} benched {worst_bench['player_name']} ({worst_bench['points']:.1f})\n"
                if worst_bench else ""
            )
            + f"📊 Full triage, fraud watch & next week's slate: {SITE_URL}?week={w}"
        )

        playoff_picture = []
        field_is_locked = weeks_left > 0 and (seed6["wins"] - seed7["wins"]) > weeks_left
        for idx, row in enumerate(standings_rows[:8], start=1):
            if idx <= 2:
                status = "First-Round Bye (Clinched Playoffs)" if field_is_locked else "First-Round Bye"
            elif idx < playoff_teams:
                status = "Clinched Playoffs" if field_is_locked else "Playoff Field"
            elif idx == playoff_teams:
                status = "Clinched Playoffs (#6)" if field_is_locked else "Last Team In"
            elif idx == playoff_teams + 1:
                status = "Eliminated (First Out)" if field_is_locked else "First Team Out (Bubble)"
            else:
                gb = seed6["wins"] - row["wins"]
                if field_is_locked or gb > weeks_left:
                    status = f"Eliminated ({gb} GB)"
                else:
                    status = f"On the Bubble ({gb} GB)" if gb > 0 else "On the Bubble (PF Tiebreaker)"
            playoff_picture.append({
                "seed": idx,
                "roster_id": row["roster_id"],
                "team_name": row["team_name"],
                "manager": row["manager"],
                "record": row["record"],
                "streak": row["streak"],
                "pf": row["pf"],
                "status": status,
                "in_playoffs": idx <= playoff_teams,
            })

        weeks_out.append({
            "week": w,
            "dispatch_date": dispatch_date_for_week(season, w),
            "theme": {
                "id": theme["id"],
                "motif": theme["motif"],
                "holiday": theme["holiday"],
                "edition": theme["edition"],
                "accent": theme["accent"],
                "accent_soft": theme["accent_soft"],
                "tagline": theme["tagline"],
            },
            "headline": f"Tier 1 Trauma: {theme['edition']}",
            "deck": deck,
            "chat_blurb": chat_blurb,
            "ward_headline": ward_headline,
            "ward_paragraphs": [ward_p1, ward_p2],
            "fraud_watch": fraud_watch,
            "stats": {
                "high_score": high_bar["points"],
                "high_team": high_bar["team_name"],
                "low_score": low_bar["points"],
                "low_team": low_bar["team_name"],
                "mean": mean_score,
                "median": median_score,
                "closest_margin": closest_m["margin"],
                "closest_winner": closest_m["winner"]["team_name"],
                "above_mean_delta": round2(high_bar["points"] - mean_score),
            },
            "top_players": top_starters_league[:6],
            "awards": awards_out,
            "matchups": matchups_out,
            "scoring_bars": scoring_bars,
            "standings": standings_rows,
            "playoff_picture": playoff_picture,
        })

    latest_standings = weeks_out[-1]["standings"] if weeks_out else []
    non_playoff = [r for r in latest_standings if r["rank"] > playoff_teams]
    playoff_squads = [r for r in latest_standings if r["rank"] <= playoff_teams]
    non_playoff.sort(key=lambda r: teams_by_roster[r["roster_id"]]["max_pf"])
    playoff_squads.sort(key=lambda r: r["rank"], reverse=True)

    playoff_stage = build_playoff_stage(
        reg_season_weeks=latest_week,
        playoff_week_start=playoff_week_start,
        playoff_teams=playoff_teams,
        reg_standings=latest_standings,
        teams_by_roster=teams_by_roster,
    )

    draft_order = []
    ordinal = ["Lowest", "2nd-Lowest", "3rd-Lowest", "4th-Lowest", "5th-Lowest", "Highest"]
    reg_season_done = latest_week >= playoff_week_start - 1
    for i, r in enumerate(non_playoff):
        t = teams_by_roster[r["roster_id"]]
        basis = (
            f"LOCKED · {ordinal[i] if i < len(ordinal) else f'#{i+1}'} Max PF (W1–14)"
            if reg_season_done
            else f"{ordinal[i] if i < len(ordinal) else f'#{i+1}'} Max PF (Non-Playoff)"
        )
        draft_order.append({
            "pick": f"1.{i + 1:02d}",
            "roster_id": r["roster_id"],
            "team_name": t["team_name"],
            "manager": t["manager"],
            "record": r["record"],
            "max_pf": t["max_pf"],
            "basis": basis,
            "lottery": True,
            "locked": reg_season_done,
        })

    if playoff_stage and playoff_stage.get("mode") == "championship_week":
        by_rid_s = {r["roster_id"]: r for r in latest_standings}
        fp = playoff_stage.get("fifth_place")
        tp = playoff_stage.get("third_place")
        ch = playoff_stage.get("championship")

        # Annotate standings with verified Sleeper postseason statuses
        ps_map: dict[int, tuple[str, str]] = {}
        if ch:
            ps_map[ch["team_a"]["roster_id"]] = ("Week 17 Championship", "champ")
            ps_map[ch["team_b"]["roster_id"]] = ("Week 17 Championship", "champ")
        if tp:
            ps_map[tp["team_a"]["roster_id"]] = ("Semifinalist · W17 3rd Place", "semi")
            ps_map[tp["team_b"]["roster_id"]] = ("Semifinalist · W17 3rd Place", "semi")
        if fp:
            ps_map[fp["winner"]["roster_id"]] = (f"5th Place (W16 {fp['winner']['points']:.2f}–{fp['loser']['points']:.2f})", "elim")
            ps_map[fp["loser"]["roster_id"]] = (f"6th Place (W16 {fp['loser']['points']:.2f}–{fp['winner']['points']:.2f})", "elim")
        for cg in (playoff_stage.get("consolation_games") or []):
            w_id = cg["winner"]["roster_id"]
            l_id = cg["loser"]["roster_id"]
            if "7th/8th" in cg["label"]:
                ps_map[w_id] = (f"7th Consolation W ({cg['winner']['points']:.2f}–{cg['loser']['points']:.2f})", "consolation")
                ps_map[l_id] = (f"8th Consolation L ({cg['loser']['points']:.2f}–{cg['winner']['points']:.2f})", "consolation")
            else:
                ps_map[w_id] = (f"Escaped Toilet Bowl (W16 {cg['winner']['points']:.2f}–{cg['loser']['points']:.2f})", "consolation")
                ps_map[l_id] = (f"Toilet Bowl Final (W17)", "consolation")

        for row in latest_standings:
            lbl, cls = ps_map.get(row["roster_id"], ("Non-Playoff", "lottery"))
            row["postseason_status"] = lbl
            row["postseason_cls"] = cls

        for row in weeks_out[-1]["playoff_picture"]:
            rid = row["roster_id"]
            if rid in ps_map:
                row["status"] = ps_map[rid][0]

        # Build exact playoff draft slots 1.07-1.12 from Sleeper results
        if fp:
            for pick_str, rid_x, desc in [
                ("1.07", fp["loser"]["roster_id"], f"6th Place (Lost W16 5th-Place Game {fp['loser']['points']:.2f}–{fp['winner']['points']:.2f})"),
                ("1.08", fp["winner"]["roster_id"], f"5th Place (Won W16 5th-Place Game {fp['winner']['points']:.2f}–{fp['loser']['points']:.2f})"),
            ]:
                r_x = by_rid_s[rid_x]
                draft_order.append({
                    "pick": pick_str,
                    "roster_id": rid_x,
                    "team_name": r_x["team_name"],
                    "manager": r_x["manager"],
                    "record": r_x["record"],
                    "max_pf": teams_by_roster[rid_x]["max_pf"],
                    "basis": desc,
                    "lottery": False,
                    "locked": False,
                })
        if tp:
            for rid_x in [tp["team_b"]["roster_id"], tp["team_a"]["roster_id"]]:
                r_x = by_rid_s[rid_x]
                draft_order.append({
                    "pick": "1.09–1.10",
                    "roster_id": rid_x,
                    "team_name": r_x["team_name"],
                    "manager": r_x["manager"],
                    "record": r_x["record"],
                    "max_pf": teams_by_roster[rid_x]["max_pf"],
                    "basis": "Week 17 3rd-Place Game (3rd = 1.10, 4th = 1.09)",
                    "lottery": False,
                    "locked": False,
                })
        if ch:
            for rid_x in [ch["team_b"]["roster_id"], ch["team_a"]["roster_id"]]:
                r_x = by_rid_s[rid_x]
                draft_order.append({
                    "pick": "1.11–1.12",
                    "roster_id": rid_x,
                    "team_name": r_x["team_name"],
                    "manager": r_x["manager"],
                    "record": r_x["record"],
                    "max_pf": teams_by_roster[rid_x]["max_pf"],
                    "basis": "Week 17 Championship (Champion = 1.12, Runner-Up = 1.11)",
                    "lottery": False,
                    "locked": False,
                })
    else:
        for i, r in enumerate(playoff_squads):
            t = teams_by_roster[r["roster_id"]]
            draft_order.append({
                "pick": f"1.{len(non_playoff) + i + 1:02d}",
                "roster_id": r["roster_id"],
                "team_name": t["team_name"],
                "manager": t["manager"],
                "record": r["record"],
                "max_pf": t["max_pf"],
                "basis": (
                    f"TBD · #{r['rank']} Seed (Subject to Playoff Finish)"
                    if reg_season_done
                    else f"Projected #{r['rank']} Seed"
                ),
                "lottery": False,
                "locked": False,
            })

    # Team profiles strictly computed from Regular Season Weeks 1..latest_week (never mixing playoff weeks)
    team_profiles = []
    for row in latest_standings:
        rid = row["roster_id"]
        t = teams_by_roster[rid]
        scores = cum[rid]["weekly_scores"]
        pts_vals = [x["points"] for x in scores]
        reg_pf = round2(cum[rid]["pf"])
        reg_pa = round2(cum[rid]["pa"])
        reg_max_pf = t["max_pf"]
        team_profiles.append({
            "roster_id": rid,
            "rank": row["rank"],
            "team_name": t["team_name"],
            "manager": t["manager"],
            "avatar": t["avatar"],
            "record": row["record"],
            "streak": row["streak"],
            "pf": reg_pf,
            "max_pf": reg_max_pf,
            "pa": reg_pa,
            "efficiency": round2((reg_pf / reg_max_pf * 100.0) if reg_max_pf > 0 else 0.0),
            "all_play": row["all_play"],
            "all_play_pct": row["all_play_pct"],
            "avg_score": round2(statistics.mean(pts_vals)) if pts_vals else 0.0,
            "best_week": max(scores, key=lambda x: x["points"]) if scores else None,
            "worst_week": min(scores, key=lambda x: x["points"]) if scores else None,
            "weekly_scores": scores,
        })

    upcoming = None if playoff_stage else build_upcoming_preview(
        next_week=latest_week + 1,
        teams_by_roster=teams_by_roster,
        latest_standings=latest_standings,
        cum=cum,
        playoff_teams=playoff_teams,
    )

    clinching_scenarios = None if playoff_stage else build_clinching_scenarios(
        next_week=latest_week + 1,
        playoff_week_start=playoff_week_start,
        playoff_teams=playoff_teams,
        latest_standings=latest_standings,
        upcoming=upcoming,
    )

    return {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
        "next_dispatch_at": next_tuesday_iso(),
        "league": {
            "id": LEAGUE_ID,
            "name": league.get("name", "Tier 1 Dynasty"),
            "brand": "Tier 1 Trauma",
            "season": season,
            "total_teams": len(teams_by_roster),
            "playoff_teams": playoff_teams,
            "playoff_week_start": playoff_week_start,
            "ffwrapped_url": f"https://ffwrapped.com/?leagueId={LEAGUE_ID}&view=weekly-report",
            "sleeper_url": f"https://sleeper.com/leagues/{LEAGUE_ID}",
        },
        "latest_week": latest_week,
        "upcoming": upcoming,
        "clinching_scenarios": clinching_scenarios,
        "playoff_stage": playoff_stage,
        "draft_order": draft_order,
        "team_profiles": team_profiles,
        "weeks": weeks_out,
    }


def main() -> None:
    payload = build_data()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    up_w = payload["upcoming"]["week"] if payload.get("upcoming") else "none"
    print(
        f"Generated {OUTPUT_FILE} — Season {payload['league']['season']}, "
        f"{len(payload['weeks'])} weeks (latest: Week {payload['latest_week']}, upcoming preview: Week {up_w})."
    )


if __name__ == "__main__":
    main()
