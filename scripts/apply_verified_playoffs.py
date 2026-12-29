#!/usr/bin/env python3
"""
Apply verified Sleeper playoff & consolation results to data/league-data.json
for the local Championship Week 17 preview. Uses ONLY verified results and
existing site data — no invented payouts, no unverified box scores, and no
champion declared yet.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "league-data.json"


def main() -> None:
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))

    # Normalize Hebrew Hammer -> Hebrew Hammerin consistently across current data
    def norm_name(name: str) -> str:
        return "Hebrew Hammerin" if name == "Hebrew Hammer" else name

    # Pull existing avatars/managers/records from Week 14 final standings
    week14 = next(w for w in data["weeks"] if w["week"] == 14)
    by_rid = {}
    for row in week14["standings"]:
        row["team_name"] = norm_name(row["team_name"])
        by_rid[row["roster_id"]] = row

    for row in week14["playoff_picture"]:
        row["team_name"] = norm_name(row["team_name"])

    for prof in data.get("team_profiles", []):
        prof["team_name"] = norm_name(prof["team_name"])

    def team_card(rid: int, extra: dict | None = None) -> dict:
        r = by_rid[rid]
        out = {
            "roster_id": rid,
            "seed": r["rank"],
            "team_name": r["team_name"],
            "manager": r["manager"],
            "avatar": r["avatar"],
            "reg_record": r["record"],
            "pf": r["pf"],
            "max_pf": r["max_pf"],
        }
        if extra:
            out.update(extra)
        return out

    # Verified postseason status & final placement annotations per roster
    postseason_status = {
        2: {"label": "Week 17 Championship", "cls": "champ"},
        6: {"label": "Week 17 Championship", "cls": "champ"},
        8: {"label": "Semifinalist · 3rd Place Game", "cls": "semi"},
        11: {"label": "Semifinalist · 3rd Place Game", "cls": "semi"},
        10: {"label": "Eliminated · Round 1 (Week 15)", "cls": "elim"},
        4: {"label": "Eliminated · Round 1 (Week 15)", "cls": "elim"},
        7: {"label": "Non-Playoff · 1.06 Locked", "cls": "lottery"},
        5: {"label": "Non-Playoff · 1.05 Locked", "cls": "lottery"},
        1: {"label": "Final: 9th · 6-8 (Lost 85.58–120.86)", "cls": "consolation"},
        9: {"label": "Non-Playoff · 1.02 Locked", "cls": "lottery"},
        12: {"label": "Beat BTFU 120.86–85.58 · 1.04 Locked", "cls": "consolation"},
        3: {"label": "Non-Playoff · 1.01 Locked", "cls": "lottery"},
    }

    for row in week14["standings"]:
        rid = row["roster_id"]
        row["postseason_status"] = postseason_status[rid]["label"]
        row["postseason_cls"] = postseason_status[rid]["cls"]

    # Update playoff_picture statuses to reflect verified playoff progression (no champion yet)
    pp_status_map = {
        2: "Week 17 Championship (No Champion Yet)",
        8: "Eliminated in Semifinals (Week 16)",
        6: "Week 17 Championship (No Champion Yet)",
        10: "Eliminated in Round 1 (Week 15)",
        11: "Eliminated in Semifinals (Week 16)",
        4: "Eliminated in Round 1 (Week 15)",
        7: "Non-Playoff · 1.06 Locked",
        5: "Non-Playoff · 1.05 Locked",
    }
    for row in week14["playoff_picture"]:
        rid = row["roster_id"]
        if rid in pp_status_map:
            row["status"] = pp_status_map[rid]

    # Update draft order cleanly:
    # 1.01-1.06 LOCKED IN STONE by existing verified 14-week Max PF.
    # 1.07-1.12 updated strictly with verified Round 1 / Semifinals / Championship brackets.
    new_draft_order = []
    for d in data["draft_order"]:
        d["team_name"] = norm_name(d["team_name"])
        if d["lottery"]:
            if d["roster_id"] == 1:
                d["record"] = "6-8 (9th)"
            new_draft_order.append(d)

    # Playoff picks 1.07-1.12 grouped strictly by verified elimination round / Championship status
    playoff_draft_slots = [
        {
            "pick": "1.07–1.08",
            "roster_id": 4,
            "team_name": by_rid[4]["team_name"],
            "manager": by_rid[4]["manager"],
            "record": by_rid[4]["record"],
            "max_pf": by_rid[4]["max_pf"],
            "basis": "Eliminated in Round 1 (5th/6th Place Finish)",
            "lottery": False,
            "locked": False,
        },
        {
            "pick": "1.07–1.08",
            "roster_id": 10,
            "team_name": by_rid[10]["team_name"],
            "manager": by_rid[10]["manager"],
            "record": by_rid[10]["record"],
            "max_pf": by_rid[10]["max_pf"],
            "basis": "Eliminated in Round 1 (5th/6th Place Finish)",
            "lottery": False,
            "locked": False,
        },
        {
            "pick": "1.09–1.10",
            "roster_id": 11,
            "team_name": by_rid[11]["team_name"],
            "manager": by_rid[11]["manager"],
            "record": by_rid[11]["record"],
            "max_pf": by_rid[11]["max_pf"],
            "basis": "Eliminated in Semifinals (3rd/4th Place Game)",
            "lottery": False,
            "locked": False,
        },
        {
            "pick": "1.09–1.10",
            "roster_id": 8,
            "team_name": by_rid[8]["team_name"],
            "manager": by_rid[8]["manager"],
            "record": by_rid[8]["record"],
            "max_pf": by_rid[8]["max_pf"],
            "basis": "Eliminated in Semifinals (3rd/4th Place Game)",
            "lottery": False,
            "locked": False,
        },
        {
            "pick": "1.11–1.12",
            "roster_id": 6,
            "team_name": by_rid[6]["team_name"],
            "manager": by_rid[6]["manager"],
            "record": by_rid[6]["record"],
            "max_pf": by_rid[6]["max_pf"],
            "basis": "Week 17 Championship (Champion = 1.12, Runner-Up = 1.11)",
            "lottery": False,
            "locked": False,
        },
        {
            "pick": "1.11–1.12",
            "roster_id": 2,
            "team_name": by_rid[2]["team_name"],
            "manager": by_rid[2]["manager"],
            "record": by_rid[2]["record"],
            "max_pf": by_rid[2]["max_pf"],
            "basis": "Week 17 Championship (Champion = 1.12, Runner-Up = 1.11)",
            "lottery": False,
            "locked": False,
        },
    ]
    data["draft_order"] = new_draft_order + playoff_draft_slots

    # Complete verified Playoffs & Championship Week 17 stage (ZERO stale projections!)
    data["playoff_stage"] = {
        "mode": "championship_week",
        "dispatch_date": "Dec 29, 2026",
        "championship_week": 17,
        "champion_declared": False,
        "theme": {
            "id": "new-years-championship",
            "motif": "trophy",
            "holiday": "New Year's Championship Week",
            "edition": "Championship Week 17",
            "accent": "#EAB308",
            "accent_soft": "rgba(234, 179, 8, 0.16)",
            "tagline": "Two rounds of playoff carnage are final — #1 Malone Wilson Flynn & Co vs #3 Hebrew Hammerin for the 2026 title in Week 17. No champion yet.",
        },
        "hero": {
            "headline": "Tier 1 Trauma: Championship Week",
            "deck": (
                "#1 Malone Wilson Flynn & Co (174.98) and #3 Hebrew Hammerin (140.54) survived the Week 16 Semifinals "
                "to set up the Week 17 Championship showdown — no champion yet. In consolation play, BTFU finished 6-8 (9th) "
                "after falling 85.58–120.86 to Eliquis Hurts."
            ),
            "vitals": [
                {
                    "label": "Week 17 Championship",
                    "value": "#1 vs #3",
                    "sub": "Malone vs Hebrew Hammerin · No Champion Yet",
                    "cls": "holiday",
                },
                {
                    "label": "Semifinal High (W16)",
                    "value": "174.98",
                    "sub": "Malone Wilson Flynn & Co (+41.26)",
                    "cls": "crimson",
                },
                {
                    "label": "Round 1 High (W15)",
                    "value": "185.92",
                    "sub": "CeeDee's Nutz (+53.56)",
                    "cls": "",
                },
                {
                    "label": "Reg. Season Scoring Champ",
                    "value": "2,091.02",
                    "sub": "Malone Wilson Flynn & Co (11-3)",
                    "cls": "",
                },
            ],
        },
        "ward_report": {
            "big_num": "W17",
            "big_caption": "Championship Week is set: #1 Malone Wilson Flynn & Co vs #3 Hebrew Hammerin. No champion has been crowned yet.",
            "headline": "Two Rounds Down, One Title Match Left in the Trauma Ward",
            "paragraphs": [
                (
                    "Round 1 (Week 15) opened with twin blowouts while #1 Malone Wilson Flynn & Co and #2 Justin the Nix of time "
                    "rested on First-Round Byes: #5 CeeDee's Nutz detonated for 185.92 to eliminate #4 Bijan Mustard (132.36), "
                    "and #3 Hebrew Hammerin rolled past #6 Glock Purdy & Mac-10 162.76–112.88."
                ),
                (
                    "In the Week 16 Semifinals, #1 Malone Wilson Flynn & Co came off the bye firing, putting up 174.98 to end "
                    "#5 CeeDee's Nutz's run (133.72). On the other side of the bracket, #3 Hebrew Hammerin stayed hot and knocked "
                    "off #2 Justin the Nix of time 140.54–122.54 to punch their ticket to the Week 17 Championship."
                ),
                (
                    "Elsewhere in consolation play, BTFU (@EDRN45) wrapped up the season at 6-8 in 9th place after a 85.58–120.86 "
                    "loss to Eliquis Hurts. Now all eyes turn to Week 17: Malone vs Hebrew Hammerin for the 2026 Tier 1 Dynasty "
                    "crown — no champion yet."
                ),
            ],
        },
        "chat_blurb": (
            "🏆 TIER 1 TRAUMA — CHAMPIONSHIP WEEK 17 (NO CHAMPION YET) 🏆\n"
            "⚔️ Finals: #1 Malone Wilson Flynn & Co vs #3 Hebrew Hammerin\n"
            "🔥 Semis (W16): Malone 174.98 def. CeeDee's Nutz 133.72 | Hebrew Hammerin 140.54 def. Justin 122.54\n"
            "💥 Round 1 (W15): CeeDee's Nutz 185.92 def. Bijan 132.36 | Hebrew Hammerin 162.76 def. Glock 112.88\n"
            "🩺 Consolation: Eliquis Hurts 120.86 def. BTFU 85.58 (BTFU finishes 6-8, 9th)"
        ),
        "scoring_champion": {
            "roster_id": 2,
            "team_name": by_rid[2]["team_name"],
            "manager": by_rid[2]["manager"],
            "avatar": by_rid[2]["avatar"],
            "record": by_rid[2]["record"],
            "streak": by_rid[2]["streak"],
            "pf": by_rid[2]["pf"],
            "ppg": round(by_rid[2]["pf"] / 14.0, 2),
            "max_pf": by_rid[2]["max_pf"],
        },
        "championship": {
            "label": "Week 17 Championship · Finals",
            "status_badge": "Upcoming · No Champion Yet",
            "team_a": team_card(2, {"path": "Round 1 Bye → Semis: 174.98 def. CeeDee's Nutz (133.72)"}),
            "team_b": team_card(6, {"path": "Round 1: 162.76 def. Glock (112.88) → Semis: 140.54 def. Justin (122.54)"}),
            "storyline": (
                "The #1 seed and regular-season scoring champion meets the red-hot #3 seed in Week 17. "
                "Both squads cleared 140+ in the Semifinals — title is on the line, no champion yet."
            ),
        },
        "third_place": {
            "label": "Week 17 · 3rd Place Matchup",
            "status_badge": "Upcoming · Semifinal Losers",
            "team_a": team_card(8, {"path": "Round 1 Bye → Lost Semis 122.54–140.54 to Hebrew Hammerin"}),
            "team_b": team_card(11, {"path": "Round 1: 185.92 def. Bijan (132.36) → Lost Semis 133.72–174.98 to Malone"}),
        },
        "semifinals": [
            {
                "label": "Semifinal 1 · Week 16 Final",
                "margin": 41.26,
                "winner": team_card(2, {"points": 174.98}),
                "loser": team_card(11, {"points": 133.72}),
                "note": "Coming off the #1 bye, Malone Wilson Flynn & Co posted 174.98 to end CeeDee's Nutz's run by 41.26 pts.",
            },
            {
                "label": "Semifinal 2 · Week 16 Final",
                "margin": 18.00,
                "winner": team_card(6, {"points": 140.54}),
                "loser": team_card(8, {"points": 122.54}),
                "note": "Hebrew Hammerin upset the #2 seed off the bye, pulling away by 18.00 pts to reach the Week 17 Championship.",
            },
        ],
        "round1": [
            {
                "label": "Round 1 · Week 15 Final (#5 over #4)",
                "margin": 53.56,
                "winner": team_card(11, {"points": 185.92}),
                "loser": team_card(10, {"points": 132.36}),
                "note": "CeeDee's Nutz erupted for 185.92 to overwhelm #4 Bijan Mustard by 53.56 pts.",
            },
            {
                "label": "Round 1 · Week 15 Final (#3 over #6)",
                "margin": 49.88,
                "winner": team_card(6, {"points": 162.76}),
                "loser": team_card(4, {"points": 112.88}),
                "note": "Hebrew Hammerin cruised past #6 Glock Purdy & Mac-10 by 49.88 pts.",
            },
        ],
        "byes": [
            team_card(2, {"note": "Earned #1 Seed First-Round Bye in Week 15 → Advanced to Championship."}),
            team_card(8, {"note": "Earned #2 Seed First-Round Bye in Week 15 → Fell in Semifinals."}),
        ],
        "consolation": {
            "label": "Consolation Final Result · Verified",
            "winner": team_card(12, {"points": 120.86}),
            "loser": team_card(1, {"points": 85.58, "final_record": "6-8", "final_place": "9th"}),
            "margin": 35.28,
            "note": "Eliquis Hurts defeated BTFU (@EDRN45) 120.86–85.58. BTFU finished the season 6-8 in 9th place.",
        },
    }

    # Remove stale regular-season upcoming preview & clinching scenarios
    data["upcoming"] = None
    data["clinching_scenarios"] = None
    data["generated_at"] = "2026-12-29T16:05:00Z"

    DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("Successfully updated data/league-data.json with verified Playoffs & Championship Week 17 results.")


if __name__ == "__main__":
    main()
