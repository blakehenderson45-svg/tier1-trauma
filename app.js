/* ==========================================================================
   TIER 1 TRAUMA — Interactive Client App
   Loads data/league-data.json, renders unbiased league-wide dispatches,
   holiday themes, sortable standings, matchup drawers, and team pulse charts.
   ========================================================================== */

(function () {
  "use strict";

  const state = {
    data: null,
    selectedWeek: null,
    sortKey: "rank",
    sortDir: "asc",
    selectedTeamId: null,
  };

  function fmt(num, digits = 2) {
    if (num === null || num === undefined || Number.isNaN(Number(num))) return "—";
    return Number(num).toLocaleString("en-US", {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    });
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function avatarHtml(teamName, avatarUrl) {
    const initials = (teamName || "T1")
      .split(/\s+/)
      .slice(0, 2)
      .map((w) => w[0] || "")
      .join("")
      .toUpperCase();
    if (avatarUrl) {
      return `<img class="team-avatar" src="${escapeHtml(avatarUrl)}" alt="" loading="lazy" onerror="this.style.display='none'" />`;
    }
    return `<span class="team-avatar-fallback" aria-hidden="true">${escapeHtml(initials)}</span>`;
  }

  function streakHtml(streak) {
    if (!streak || streak === "-") return "";
    const isWin = streak.startsWith("W");
    const cls = isWin ? "hot" : "cold";
    return `<span class="streak-badge ${cls}">${escapeHtml(streak)}</span>`;
  }

  function getWeekObj(weekNum) {
    return state.data.weeks.find((w) => w.week === weekNum) || state.data.weeks[state.data.weeks.length - 1];
  }

  function applyHolidayTheme(weekObj) {
    const root = document.documentElement;
    root.style.setProperty("--holiday-accent", weekObj.theme.accent || "#D9822B");
    root.style.setProperty("--holiday-accent-soft", weekObj.theme.accent_soft || "rgba(217, 130, 43, 0.16)");
  }

  function renderWeekSelector() {
    const sel = document.getElementById("week-select");
    const prevBtn = document.getElementById("prev-week-btn");
    const nextBtn = document.getElementById("next-week-btn");
    const weeks = state.data.weeks;

    sel.innerHTML = weeks
      .slice()
      .reverse()
      .map(
        (w) =>
          `<option value="${w.week}" ${w.week === state.selectedWeek ? "selected" : ""}>Week ${w.week} · ${escapeHtml(w.theme.holiday)}</option>`
      )
      .join("");

    const minW = weeks[0].week;
    const maxW = weeks[weeks.length - 1].week;
    prevBtn.disabled = state.selectedWeek <= minW;
    nextBtn.disabled = state.selectedWeek >= maxW;
  }

  function motifSvg(motif) {
    const paths = {
      wheat: '<path d="M12 21V3M12 7c-2.5-1.5-4-1-4-1s-.5 2 2 3.5M12 7c2.5-1.5 4-1 4-1s.5 2-2 3.5M12 12c-2.5-1.5-4-1-4-1s-.5 2 2 3.5M12 12c2.5-1.5 4-1 4-1s.5 2-2 3.5"/>',
      pumpkin: '<path d="M12 5c-4.5 0-8 2.8-8 7s3.5 7 8 7 8-2.8 8-7-3.5-7-8-7Z"/><path d="M12 5V2.5M12 5c-2 2-2 12 0 14M12 5c2 2 2 12 0 14"/>',
      snowflake: '<path d="M12 2v20M4.93 4.93l14.14 14.14M2 12h20M4.93 19.07L19.07 4.93"/>',
      tree: '<path d="M12 3l-6 7h3l-4 6h14l-4-6h3l-6-7zM12 16v5"/>',
      tag: '<path d="M12.5 3H5v7.5l8.5 8.5L21 11.5 12.5 3z"/><circle cx="8.5" cy="8.5" r="1.2"/>',
      spark: '<path d="M12 2l2.2 6.8L21 11l-6.8 2.2L12 20l-2.2-6.8L3 11l6.8-2.2L12 2z"/>',
      moon: '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
      leaf: '<path d="M19 5c-7 0-12 4-13 13 9-1 13-6 13-13zM6 18l7-7"/>',
      star: '<path d="M12 2l2.9 6.2L22 9.2l-5 4.8 1.2 7L12 17.6 5.8 21 7 14 2 9.2l7.1-1L12 2z"/>',
      flame: '<path d="M12 2c2.5 3.5 6 6.5 6 11a6 6 0 1 1-12 0c0-2.8 1.6-5.4 3.5-7.2 0 1.8.8 3 2 3.5C11.2 6.8 11.5 4.2 12 2z"/>',
      skull: '<circle cx="12" cy="10" r="7"/><path d="M9 17v3h6v-3M9.5 10h.01M14.5 10h.01"/>',
      clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
      trophy: '<path d="M6 9H4a2 2 0 0 1-2-2V5h4M18 9h2a2 2 0 0 0 2-2V5h-4M6 4h12v6a6 6 0 0 1-12 0V4zM12 16v4M8 20h8"/>',
    };
    const inner = paths[motif] || '<path d="M2 12h4l2.5-6 3.5 12 2.5-6H22"/>';
    return `<svg class="holiday-motif-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${inner}</svg>`;
  }

  function renderHeroAndWard(weekObj) {
    document.getElementById("hero-holiday-tag").innerHTML = `${motifSvg(weekObj.theme.motif)}${escapeHtml(weekObj.theme.holiday)} Edition`;
    document.getElementById("hero-date-label").textContent = `Week ${weekObj.week} · ${weekObj.dispatch_date}`;
    document.getElementById("hero-headline").textContent = weekObj.headline;
    document.getElementById("hero-deck").textContent = weekObj.deck;

    const s = weekObj.stats;
    const vitalsEl = document.getElementById("vitals-grid");
    vitalsEl.innerHTML = `
      <div class="vital-card">
        <div class="vital-label">High Score</div>
        <div class="vital-value crimson">${fmt(s.high_score)}</div>
        <div class="vital-sub">${escapeHtml(s.high_team)}</div>
      </div>
      <div class="vital-card">
        <div class="vital-label">League Mean</div>
        <div class="vital-value">${fmt(s.mean)}</div>
        <div class="vital-sub">Median: ${fmt(s.median)} pts</div>
      </div>
      <div class="vital-card">
        <div class="vital-label">Closest Escape</div>
        <div class="vital-value holiday">+${fmt(s.closest_margin)}</div>
        <div class="vital-sub">${escapeHtml(s.closest_winner)}</div>
      </div>
      <div class="vital-card">
        <div class="vital-label">Week Floor</div>
        <div class="vital-value">${fmt(s.low_score)}</div>
        <div class="vital-sub">${escapeHtml(s.low_team)}</div>
      </div>
    `;

    document.getElementById("ward-high-num").textContent = fmt(s.high_score);
    document.getElementById("ward-high-caption").textContent =
      `Highest score of Week ${weekObj.week} by ${s.high_team}, ${fmt(s.above_mean_delta)} points above the ${fmt(s.mean)} league average.`;
    document.getElementById("ward-headline").textContent = weekObj.ward_headline;
    document.getElementById("ward-paragraphs").innerHTML = weekObj.ward_paragraphs
      .map((p) => `<p>${escapeHtml(p)}</p>`)
      .join("");
    document.getElementById("ward-tagline").textContent = `// ${weekObj.theme.tagline}`;

    const fraudEl = document.getElementById("fraud-strip");
    if (fraudEl && weekObj.fraud_watch) {
      const f = weekObj.fraud_watch.fraud;
      const v = weekObj.fraud_watch.victim;
      fraudEl.innerHTML = `
        <div class="fraud-card">
          <div class="fraud-kicker">Fraud Watch · Paper Tiger (+${fmt(f.luck_delta, 1)}% Luck)</div>
          <p class="fraud-text">${escapeHtml(f.roast)}</p>
        </div>
        <div class="fraud-card victim">
          <div class="fraud-kicker">Schedule Victim · Unluckiest Roster (${fmt(v.luck_delta, 1)}% Luck)</div>
          <p class="fraud-text">${escapeHtml(v.roast)}</p>
        </div>
      `;
    }
  }

  function renderAwards(weekObj) {
    document.getElementById("awards-heading").textContent = `Week ${weekObj.week} · ${weekObj.theme.holiday} Awards`;
    const grid = document.getElementById("awards-grid");
    grid.innerHTML = weekObj.awards
      .map(
        (a) => `
        <article class="award-card" data-key="${escapeHtml(a.key)}">
          <div class="award-kicker">${escapeHtml(a.title)}</div>
          <div class="award-team">${escapeHtml(a.team)}</div>
          <div class="award-stat">${escapeHtml(a.stat)}</div>
          <div class="award-detail">${escapeHtml(a.detail)}</div>
        </article>
      `
      )
      .join("");
  }

  function renderPlayerList(starters, bench) {
    const sHtml = (starters || [])
      .map(
        (p) => `
        <div class="player-line">
          <span>${escapeHtml(p.name)} <small style="color:var(--text-muted)">${escapeHtml(p.pos)}</small></span>
          <span class="p-pts">${fmt(p.points, 1)}</span>
        </div>
      `
      )
      .join("");
    const bHtml =
      bench && bench.length && bench[0].points > 0
        ? `<div class="player-line bench-line">
            <span>Bench: ${escapeHtml(bench[0].name)} (${escapeHtml(bench[0].pos)})</span>
            <span class="p-pts">${fmt(bench[0].points, 1)}</span>
          </div>`
        : "";
    return sHtml + bHtml;
  }

  function renderMatchups(weekObj) {
    document.getElementById("scoreboard-heading").textContent = `Week ${weekObj.week} Scoreboard & Triage`;
    const grid = document.getElementById("matchups-grid");
    grid.innerHTML = weekObj.matchups
      .map(
        (m, idx) => {
          const wMvp = m.winner.top_starters && m.winner.top_starters[0];
          const lMvp = m.loser.top_starters && m.loser.top_starters[0];
          const mvpsHtml = (wMvp || lMvp)
            ? `<div class="matchup-mvps">
                ${wMvp ? `<span>Top: <strong>${escapeHtml(wMvp.name)}</strong> ${fmt(wMvp.points, 1)}</span>` : ""}
                ${lMvp ? `<span>vs <strong>${escapeHtml(lMvp.name)}</strong> ${fmt(lMvp.points, 1)}</span>` : ""}
              </div>`
            : "";
          return `
        <article class="matchup-card" data-matchup-idx="${idx}" tabindex="0" role="button" aria-expanded="false">
          <div class="matchup-row winner">
            <div class="matchup-team-info">
              ${avatarHtml(m.winner.team_name, m.winner.avatar)}
              <span class="matchup-name">${escapeHtml(m.winner.team_name)}<span class="matchup-rec">(${escapeHtml(m.winner.record)})</span></span>
            </div>
            <span class="matchup-score">${fmt(m.winner.points)}</span>
          </div>
          <div class="matchup-row loser">
            <div class="matchup-team-info">
              ${avatarHtml(m.loser.team_name, m.loser.avatar)}
              <span class="matchup-name">${escapeHtml(m.loser.team_name)}<span class="matchup-rec">(${escapeHtml(m.loser.record)})</span></span>
            </div>
            <span class="matchup-score">${fmt(m.loser.points)}</span>
          </div>
          ${mvpsHtml}
          <p class="matchup-note">${escapeHtml(m.triage_note)}</p>
          <div class="matchup-expand-hint">
            <span>Margin: +${fmt(m.margin)} · Combined: ${fmt(m.combined)}</span>
            <span class="expand-label">Inspect Box Score +</span>
          </div>
          <div class="matchup-drawer">
            <div class="drawer-col">
              <h4>${escapeHtml(m.winner.team_name)} Top Starters</h4>
              ${renderPlayerList(m.winner.top_starters, m.winner.top_bench)}
            </div>
            <div class="drawer-col">
              <h4>${escapeHtml(m.loser.team_name)} Top Starters</h4>
              ${renderPlayerList(m.loser.top_starters, m.loser.top_bench)}
            </div>
          </div>
        </article>
      `;
        }
      )
      .join("");

    grid.querySelectorAll(".matchup-card").forEach((card) => {
      const toggle = () => {
        const expanded = card.classList.toggle("expanded");
        card.setAttribute("aria-expanded", String(expanded));
        const lbl = card.querySelector(".expand-label");
        if (lbl) lbl.textContent = expanded ? "Hide Box Score −" : "Inspect Box Score +";
      };
      card.addEventListener("click", toggle);
      card.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          toggle();
        }
      });
    });
  }

  function renderScoringBars(weekObj) {
    const bars = weekObj.scoring_bars;
    const maxVal = Math.max(...bars.map((b) => b.points), weekObj.stats.mean, 100) * 1.06;
    const meanPct = (weekObj.stats.mean / maxVal) * 100;

    document.getElementById("dist-heading").textContent = `Week ${weekObj.week} Scoring Distribution`;
    document.getElementById("dist-sub").textContent =
      `Mean ${fmt(weekObj.stats.mean)} · Median ${fmt(weekObj.stats.median)} — all 12 teams on equal footing (crimson = win, slate = loss).`;
    document.getElementById("legend-mean-text").textContent = `Mean (${fmt(weekObj.stats.mean)})`;

    const wrap = document.getElementById("scoring-bars");
    wrap.innerHTML = bars
      .map((b, i) => {
        const widthPct = Math.max(2, (b.points / maxVal) * 100);
        const marker =
          i === 0
            ? `<div class="mean-marker" style="left:${meanPct.toFixed(2)}%"><span class="mean-marker-tag">Mean ${fmt(weekObj.stats.mean)}</span></div>`
            : `<div class="mean-marker" style="left:${meanPct.toFixed(2)}%"></div>`;
        const title = `${b.team_name}: ${fmt(b.points)} pts (${b.won ? "W" : "L"} vs ${b.opponent}, ${b.margin >= 0 ? "+" : ""}${fmt(b.margin)})`;
        return `
          <div class="bar-row ${b.won ? "won" : "lost"}" title="${escapeHtml(title)}">
            <div class="bar-label">${escapeHtml(b.team_name)}</div>
            <div class="bar-track">
              <div class="bar-fill" style="width:${widthPct.toFixed(2)}%"></div>
              ${marker}
            </div>
            <div class="bar-val">${fmt(b.points)}</div>
          </div>
        `;
      })
      .join("");
  }

  function renderStandings(weekObj) {
    const isFinalReg = weekObj.week === (state.data.league.playoff_week_start - 1);
    document.getElementById("standings-heading").textContent = isFinalReg
      ? `Final Regular Season Standings (Week ${weekObj.week})`
      : `Standings Through Week ${weekObj.week}`;
    const rows = weekObj.standings.slice();
    const maxPfLeaderId = rows.reduce((best, r) => (!best || r.pf > best.pf ? r : best), null)?.roster_id;
    const key = state.sortKey;
    const dir = state.sortDir === "asc" ? 1 : -1;

    rows.sort((a, b) => {
      if (key === "team_name") return a.team_name.localeCompare(b.team_name) * dir;
      if (key === "wins") {
        const diff = (a.wins - b.wins) * dir;
        return diff !== 0 ? diff : (a.pf - b.pf) * dir;
      }
      const va = a[key] ?? -1;
      const vb = b[key] ?? -1;
      return (va - vb) * dir;
    });

    const playoffCut = state.data.league.playoff_teams || 6;
    const tbody = document.getElementById("standings-body");
    tbody.innerHTML = rows
      .map((r, idx) => {
        const isCutline = state.sortKey === "rank" && state.sortDir === "asc" && idx + 1 === playoffCut;
        const champBadge =
          isFinalReg && r.roster_id === maxPfLeaderId
            ? '<span class="scoring-champ-tag">Scoring Champ</span>'
            : "";
        return `
          <tr class="${isCutline ? "cutline-row" : ""}">
            <td class="rank-num">${r.rank}</td>
            <td>
              <div class="team-cell">
                ${avatarHtml(r.team_name, r.avatar)}
                <span>${escapeHtml(r.team_name)}${champBadge}</span>
              </div>
            </td>
            <td>${escapeHtml(r.manager)}</td>
            <td class="num">${escapeHtml(r.record)}${streakHtml(r.streak)}</td>
            <td class="num">${fmt(r.pf)}</td>
            <td class="num">${r.max_pf !== null ? fmt(r.max_pf) : "—"}</td>
            <td class="num">${fmt(r.pa)}</td>
            <td class="num">${escapeHtml(r.all_play)} <small style="color:var(--text-muted)">(${fmt(r.all_play_pct, 0)}%)</small></td>
          </tr>
        `;
      })
      .join("");

    document.querySelectorAll("#standings-table th.sortable").forEach((th) => {
      th.classList.toggle("sorted", th.dataset.sort === state.sortKey);
    });
  }

  function renderPlayoffsAndDraft(weekObj) {
    const playoffCut = state.data.league.playoff_teams || 6;
    const pp = weekObj.playoff_picture || [];
    const summaryEl = document.getElementById("playoff-summary");
    if (summaryEl && pp.length >= playoffCut + 1) {
      const s1 = pp[0];
      const s2 = pp[1];
      const lastIn = pp[playoffCut - 1];
      const firstOut = pp[playoffCut];
      summaryEl.innerHTML = `
        <div class="playoff-pill">
          <div class="playoff-pill-label">Top Seeds (Byes)</div>
          <div class="playoff-pill-team">#1 ${escapeHtml(s1.team_name)} · #2 ${escapeHtml(s2.team_name)}</div>
          <div class="playoff-pill-meta">${escapeHtml(s1.record)} &amp; ${escapeHtml(s2.record)}</div>
        </div>
        <div class="playoff-pill">
          <div class="playoff-pill-label">#${playoffCut} Seed (Playoffs)</div>
          <div class="playoff-pill-team">${escapeHtml(lastIn.team_name)}</div>
          <div class="playoff-pill-meta">${escapeHtml(lastIn.record)} · ${fmt(lastIn.pf)} PF</div>
        </div>
        <div class="playoff-pill bubble">
          <div class="playoff-pill-label">First Out (#${playoffCut + 1})</div>
          <div class="playoff-pill-team">${escapeHtml(firstOut.team_name)}</div>
          <div class="playoff-pill-meta">${escapeHtml(firstOut.record)} · ${fmt(firstOut.pf)} PF</div>
        </div>
      `;
    }

    const pBody = document.getElementById("playoff-body");
    pBody.innerHTML = weekObj.playoff_picture
      .map((p) => {
        let cls = "";
        if (p.seed <= 2) cls = "bye";
        else if (p.seed === playoffCut) cls = "last-in";
        else if (p.seed > playoffCut) cls = "bubble";

        return `
          <tr class="${p.seed === playoffCut ? "cutline-row" : ""}">
            <td class="rank-num">${p.seed}</td>
            <td style="color:var(--text-primary);font-weight:600">${escapeHtml(p.team_name)}</td>
            <td><span class="status-tag ${cls}">${escapeHtml(p.status)}</span></td>
            <td class="num">${escapeHtml(p.record)}</td>
            <td class="num">${fmt(p.pf)}</td>
          </tr>
        `;
      })
      .join("");

    const lockedBody = document.getElementById("draft-locked-body");
    const tbdBody = document.getElementById("draft-tbd-body");
    const lockedPicks = state.data.draft_order.filter((d) => d.lottery);
    const tbdPicks = state.data.draft_order.filter((d) => !d.lottery);

    if (lockedBody) {
      lockedBody.innerHTML = lockedPicks
        .map(
          (d) => `
          <tr>
            <td class="rank-num">${escapeHtml(d.pick)}</td>
            <td style="color:var(--text-primary);font-weight:600">${escapeHtml(d.team_name)} <small style="color:var(--text-muted)">(${escapeHtml(d.record)})</small></td>
            <td><span class="status-tag" style="color:#4ade80">${escapeHtml(d.basis)}</span></td>
            <td class="num">${fmt(d.max_pf)}</td>
          </tr>
        `
        )
        .join("");
    }

    if (tbdBody) {
      tbdBody.innerHTML = tbdPicks
        .map(
          (d) => `
          <tr>
            <td class="rank-num">${escapeHtml(d.pick)}</td>
            <td style="color:var(--text-primary);font-weight:600">${escapeHtml(d.team_name)} <small style="color:var(--text-muted)">(${escapeHtml(d.record)})</small></td>
            <td><span class="status-tag">${escapeHtml(d.basis)}</span></td>
            <td class="num">${fmt(d.max_pf)}</td>
          </tr>
        `
        )
        .join("");
    }
  }

  function renderTeamPulse() {
    const profiles = state.data.team_profiles;
    if (!profiles || !profiles.length) return;
    if (!state.selectedTeamId) state.selectedTeamId = profiles[0].roster_id;

    const pills = document.getElementById("team-pills");
    pills.innerHTML = profiles
      .map(
        (t) => `
        <button
          type="button"
          class="team-pill ${t.roster_id === state.selectedTeamId ? "active" : ""}"
          data-roster-id="${t.roster_id}"
          role="tab"
          aria-selected="${t.roster_id === state.selectedTeamId}"
        >
          #${t.rank} ${escapeHtml(t.team_name)}
        </button>
      `
      )
      .join("");

    pills.querySelectorAll(".team-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.selectedTeamId = Number(btn.dataset.rosterId);
        renderTeamPulse();
      });
    });

    const team = profiles.find((t) => t.roster_id === state.selectedTeamId) || profiles[0];
    const scores = team.weekly_scores || [];
    const vals = scores.map((s) => s.points);
    const minY = Math.max(0, Math.min(...vals, 60) - 15);
    const maxY = Math.max(...vals, 160) + 15;
    const W = 560;
    const H = 150;
    const padX = 28;
    const padY = 20;

    const pts = scores.map((s, i) => {
      const x = scores.length === 1 ? W / 2 : padX + (i / (scores.length - 1)) * (W - padX * 2);
      const y = H - padY - ((s.points - minY) / Math.max(1, maxY - minY)) * (H - padY * 2);
      return { x, y, week: s.week, points: s.points };
    });

    const polyline = pts.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
    const areaPath =
      pts.length > 1
        ? `M ${pts[0].x.toFixed(1)},${H - padY} L ${pts.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" L ")} L ${pts[pts.length - 1].x.toFixed(1)},${H - padY} Z`
        : "";

    const avgY = H - padY - ((team.avg_score - minY) / Math.max(1, maxY - minY)) * (H - padY * 2);

    const dots = pts
      .map(
        (p) => `
        <g>
          <circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="4" fill="#E53935" stroke="#0B0D11" stroke-width="1.5">
            <title>Week ${p.week}: ${fmt(p.points)} pts</title>
          </circle>
          <text x="${p.x.toFixed(1)}" y="${H - 4}" text-anchor="middle" fill="#6E7A8A" font-size="9" font-family="JetBrains Mono, monospace">W${p.week}</text>
        </g>
      `
      )
      .join("");

    document.getElementById("pulse-detail").innerHTML = `
      <div class="pulse-meta">
        <h3>${escapeHtml(team.team_name)}</h3>
        <div class="pulse-mgr">@${escapeHtml(team.manager)} · Seed #${team.rank} (${escapeHtml(team.record)}, ${escapeHtml(team.streak)})</div>
        <div class="pulse-stats">
          <div class="pulse-stat"><span>Season Avg</span><strong>${fmt(team.avg_score)}</strong></div>
          <div class="pulse-stat"><span>Lineup Eff.</span><strong>${fmt(team.efficiency, 1)}%</strong></div>
          <div class="pulse-stat"><span>Best Week</span><strong>${team.best_week ? `${fmt(team.best_week.points)} (W${team.best_week.week})` : "—"}</strong></div>
          <div class="pulse-stat"><span>All-Play</span><strong>${escapeHtml(team.all_play)}</strong></div>
        </div>
      </div>
      <div class="sparkline-box">
        <div class="sparkline-header">
          <span>Weekly Scoring Trajectory (Weeks 1–${state.data.latest_week})</span>
          <span>Avg: ${fmt(team.avg_score)} pts</span>
        </div>
        <svg class="sparkline-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-label="Weekly scoring chart for ${escapeHtml(team.team_name)}">
          <defs>
            <linearGradient id="pulseFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#E53935" stop-opacity="0.28" />
              <stop offset="100%" stop-color="#E53935" stop-opacity="0.0" />
            </linearGradient>
          </defs>
          <line x1="${padX}" y1="${avgY.toFixed(1)}" x2="${W - padX}" y2="${avgY.toFixed(1)}" stroke="rgba(255,255,255,0.18)" stroke-dasharray="4 4" />
          ${areaPath ? `<path d="${areaPath}" fill="url(#pulseFill)" />` : ""}
          <polyline fill="none" stroke="#E53935" stroke-width="2.2" points="${polyline}" />
          ${dots}
        </svg>
      </div>
    `;
  }

  function renderCurrentWeek() {
    const weekObj = getWeekObj(state.selectedWeek);
    applyHolidayTheme(weekObj);
    renderWeekSelector();
    renderHeroAndWard(weekObj);
    renderAwards(weekObj);
    renderMatchups(weekObj);
    renderScoringBars(weekObj);
    renderStandings(weekObj);
    renderPlayoffsAndDraft(weekObj);

    const url = new URL(window.location.href);
    url.searchParams.set("week", String(weekObj.week));
    window.history.replaceState({}, "", url.toString());
  }

  function startCountdown(targetIso) {
    const el = document.getElementById("next-dispatch-clock");
    if (!el || !targetIso) return;
    const target = new Date(targetIso).getTime();

    function tick() {
      const diff = target - Date.now();
      if (diff <= 0) {
        el.textContent = "LIVE SOON";
        return;
      }
      const d = Math.floor(diff / 86400000);
      const h = Math.floor((diff % 86400000) / 3600000);
      const m = Math.floor((diff % 3600000) / 60000);
      el.textContent = d > 0 ? `${d}d ${h}h` : `${h}h ${m}m`;
    }

    tick();
    setInterval(tick, 60000);
  }

  function renderUpcomingPreview() {
    const section = document.getElementById("preview");
    const up = state.data.upcoming;
    if (!section || !up || !up.matchups || !up.matchups.length) {
      if (section) section.style.display = "none";
      return;
    }

    document.getElementById("preview-heading").textContent =
      `Week ${up.week} Preview · ${up.theme.edition}`;
    document.getElementById("preview-sub").textContent =
      `Upcoming ${up.theme.holiday} matchups pulled live from Sleeper with playoff stakes and recent-form favorites.`;

    const grid = document.getElementById("preview-grid");
    grid.innerHTML = up.matchups
      .map((m) => {
        let stakeCls = "";
        if (m.stake.includes("Playoff")) stakeCls = "clash";
        else if (m.stake.includes("Bubble") || m.stake.includes("Trap")) stakeCls = "bubble";

        return `
          <article class="preview-card">
            <div class="preview-top">
              <span class="stake-tag ${stakeCls}">${escapeHtml(m.stake)}</span>
              <span class="preview-fav">Lean: ${escapeHtml(m.favorite)} (+${fmt(m.edge, 1)})</span>
            </div>
            <div class="preview-matchup">
              <div class="preview-team">
                <div class="preview-team-left">
                  ${avatarHtml(m.team_a.team_name, m.team_a.avatar)}
                  <span class="preview-team-name">#${m.team_a.rank} ${escapeHtml(m.team_a.team_name)} <span class="matchup-rec">(${escapeHtml(m.team_a.record)})</span></span>
                </div>
                <span class="preview-team-avg">${fmt(m.team_a.avg, 1)} ppg</span>
              </div>
              <div class="preview-team">
                <div class="preview-team-left">
                  ${avatarHtml(m.team_b.team_name, m.team_b.avatar)}
                  <span class="preview-team-name">#${m.team_b.rank} ${escapeHtml(m.team_b.team_name)} <span class="matchup-rec">(${escapeHtml(m.team_b.record)})</span></span>
                </div>
                <span class="preview-team-avg">${fmt(m.team_b.avg, 1)} ppg</span>
              </div>
            </div>
            <p class="preview-blurb">${escapeHtml(m.blurb)}</p>
          </article>
        `;
      })
      .join("");
  }

  function bindEvents() {
    document.getElementById("week-select").addEventListener("change", (e) => {
      state.selectedWeek = Number(e.target.value);
      renderCurrentWeek();
    });

    document.getElementById("prev-week-btn").addEventListener("click", () => {
      const minW = state.data.weeks[0].week;
      if (state.selectedWeek > minW) {
        state.selectedWeek -= 1;
        renderCurrentWeek();
      }
    });

    document.getElementById("next-week-btn").addEventListener("click", () => {
      const maxW = state.data.weeks[state.data.weeks.length - 1].week;
      if (state.selectedWeek < maxW) {
        state.selectedWeek += 1;
        renderCurrentWeek();
      }
    });

    const copyBtn = document.getElementById("copy-blurb-btn");
    if (copyBtn) {
      copyBtn.addEventListener("click", async () => {
        const weekObj = getWeekObj(state.selectedWeek);
        const text = weekObj.chat_blurb || `${weekObj.headline} — ${window.location.href}`;
        try {
          await navigator.clipboard.writeText(text);
        } catch {
          const ta = document.createElement("textarea");
          ta.value = text;
          ta.style.position = "fixed";
          ta.style.opacity = "0";
          document.body.appendChild(ta);
          ta.select();
          document.execCommand("copy");
          document.body.removeChild(ta);
        }
        copyBtn.textContent = "Copied to Clipboard!";
        copyBtn.classList.add("copied");
        setTimeout(() => {
          copyBtn.textContent = "Copy Chat Blurb";
          copyBtn.classList.remove("copied");
        }, 2200);
      });
    }

    document.querySelectorAll("#standings-table th.sortable").forEach((th) => {
      th.addEventListener("click", () => {
        const key = th.dataset.sort;
        if (state.sortKey === key) {
          state.sortDir = state.sortDir === "asc" ? "desc" : "asc";
        } else {
          state.sortKey = key;
          state.sortDir = key === "rank" || key === "team_name" ? "asc" : "desc";
        }
        renderStandings(getWeekObj(state.selectedWeek));
      });
    });
  }

  function renderClinchingScenarios() {
    const section = document.getElementById("clinching");
    const cs = state.data.clinching_scenarios;
    if (!section || !cs || !cs.scenarios || !cs.scenarios.length) {
      if (section) section.style.display = "none";
      return;
    }

    document.getElementById("clinching-heading").textContent = cs.headline;
    document.getElementById("clinching-sub").textContent =
      `Exact Week ${cs.week} First-Round Bye clinching paths for all ${cs.scenarios.length} playoff teams (tiebreaker: Total PF).`;
    document.getElementById("clinch-banner").textContent = cs.banner;

    const grid = document.getElementById("clinch-grid");
    grid.innerHTML = cs.scenarios
      .map((s) => {
        const pathsHtml = s.paths
          .map(
            (p, idx) => `
            <div class="clinch-path">
              <span>${escapeHtml(p)}</span>
              ${idx < s.paths.length - 1 ? '<span class="clinch-or">OR</span>' : ""}
            </div>
          `
          )
          .join("");

        return `
          <article class="clinch-card">
            <div class="clinch-head">
              <div class="clinch-team-wrap">
                ${avatarHtml(s.team_name, s.avatar)}
                <div style="min-width:0">
                  <div class="clinch-team-name"><span class="clinch-seed">#${s.seed}</span> ${escapeHtml(s.team_name)}</div>
                  <div class="clinch-meta">${escapeHtml(s.record)} (${escapeHtml(s.streak)}) · ${fmt(s.pf)} PF · W${cs.week} vs ${escapeHtml(s.opponent)}</div>
                </div>
              </div>
              <span class="clinch-tier ${escapeHtml(s.tier_cls)}">${escapeHtml(s.tier)}</span>
            </div>
            <div class="clinch-goal">${escapeHtml(s.goal)}</div>
            <div class="clinch-paths">${pathsHtml}</div>
            <p class="clinch-take">${escapeHtml(s.take)}</p>
          </article>
        `;
      })
      .join("");
  }

  function renderPlayoffStage() {
    const section = document.getElementById("playoffs-stage");
    const ps = state.data.playoff_stage;
    if (!section || !ps || !ps.round1 || !ps.round1.length) {
      if (section) section.style.display = "none";
      return;
    }

    section.style.display = "block";
    // Hide regular-season upcoming preview when Playoff Main Stage is active
    const prevSec = document.getElementById("preview");
    if (prevSec) prevSec.style.display = "none";

    document.getElementById("playoffs-stage-heading").textContent =
      `Playoff Matchups Main Stage · Week ${ps.round_week} Round 1`;
    document.getElementById("playoffs-stage-sub").textContent =
      `Official Round 1 elimination matchups with projected winners, losers, and final scores. Round 2 re-seeds in Week ${ps.semis_week} → Championship in Week ${ps.finals_week}.`;

    const sc = ps.scoring_champion;
    if (sc) {
      document.getElementById("scoring-champ-banner").innerHTML = `
        <div>
          <div class="champ-kicker">2026 Regular Season Scoring Champion · #1 Overall Seed</div>
          <div class="champ-title">${escapeHtml(sc.team_name)}</div>
          <div class="champ-sub">@${escapeHtml(sc.manager)} · Finished ${escapeHtml(sc.record)} (${escapeHtml(sc.streak)}) with a league-best ${fmt(sc.pf)} total points.</div>
        </div>
        <div class="champ-metrics">
          <div class="champ-metric"><span>Total PF</span><strong>${fmt(sc.pf)}</strong></div>
          <div class="champ-metric"><span>Avg PPG</span><strong>${fmt(sc.ppg)}</strong></div>
          <div class="champ-metric"><span>Max PF</span><strong>${fmt(sc.max_pf)}</strong></div>
        </div>
      `;
    }

    document.getElementById("playoff-main-grid").innerHTML = ps.round1
      .map((m) => {
        const w = m.projected_winner;
        const l = m.projected_loser;
        return `
          <article class="playoff-stage-card">
            <div class="stage-top">
              <span class="stage-round-label">${escapeHtml(m.label)}</span>
              ${m.is_upset_projected ? '<span class="stage-upset-pill">Projected Upset</span>' : ""}
            </div>
            <div class="stage-team-row proj-win">
              <div class="stage-team-left">
                ${avatarHtml(w.team_name, w.avatar)}
                <div style="min-width:0">
                  <span class="stage-role-tag win">Projected Winner</span>
                  <div class="stage-team-name">#${w.seed} ${escapeHtml(w.team_name)}</div>
                  <div class="stage-team-sub">@${escapeHtml(w.manager)} · ${escapeHtml(w.record)} (${escapeHtml(w.streak)}) · ${fmt(w.pf)} PF</div>
                </div>
              </div>
              <div class="stage-proj-score">
                <strong>${fmt(w.projected_points)}</strong>
                <span>Proj Final</span>
              </div>
            </div>
            <div class="stage-team-row proj-loss">
              <div class="stage-team-left">
                ${avatarHtml(l.team_name, l.avatar)}
                <div style="min-width:0">
                  <span class="stage-role-tag loss">Projected Loser</span>
                  <div class="stage-team-name">#${l.seed} ${escapeHtml(l.team_name)}</div>
                  <div class="stage-team-sub">@${escapeHtml(l.manager)} · ${escapeHtml(l.record)} (${escapeHtml(l.streak)}) · ${fmt(l.pf)} PF</div>
                </div>
              </div>
              <div class="stage-proj-score">
                <strong>${fmt(l.projected_points)}</strong>
                <span>Proj Final</span>
              </div>
            </div>
            <div class="stage-scoreline">
              <span>Projected Final: <strong>${escapeHtml(m.projected_score_line)}</strong></span>
              <span>Margin: +${fmt(m.projected_margin)} pts</span>
            </div>
            <p class="stage-storyline">${escapeHtml(m.storyline)}</p>
          </article>
        `;
      })
      .join("");

    document.getElementById("playoff-byes-grid").innerHTML = (ps.byes || [])
      .map(
        (b) => `
        <div class="bye-card">
          <div class="stage-team-left">
            ${avatarHtml(b.team_name, b.avatar)}
            <div style="min-width:0">
              <div class="stage-team-name">#${b.seed} ${escapeHtml(b.team_name)} <span class="matchup-rec">(${escapeHtml(b.record)}, ${escapeHtml(b.streak)})</span></div>
              <div class="stage-team-sub">${escapeHtml(b.note)}</div>
            </div>
          </div>
          <span class="bye-badge">Round 1 Bye</span>
        </div>
      `
      )
      .join("");
  }

  async function init() {
    try {
      const resp = await fetch("data/league-data.json", { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      state.data = await resp.json();

      document.getElementById("league-subtitle").textContent =
        `${state.data.league.name} · ${state.data.league.season}`;
      document.getElementById("footer-league-name").textContent = state.data.league.name;

      const updatedDate = new Date(state.data.generated_at);
      document.getElementById("last-updated-label").textContent =
        `Updated ${updatedDate.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}`;

      const params = new URLSearchParams(window.location.search);
      const reqWeek = Number(params.get("week"));
      const validWeeks = new Set(state.data.weeks.map((w) => w.week));
      state.selectedWeek = validWeeks.has(reqWeek) ? reqWeek : state.data.latest_week;

      bindEvents();
      renderCurrentWeek();
      renderPlayoffStage();
      renderClinchingScenarios();
      if (!state.data.playoff_stage) {
        renderUpcomingPreview();
      }
      renderTeamPulse();
      startCountdown(state.data.next_dispatch_at);
    } catch (err) {
      console.error("Failed to load Tier 1 Trauma data:", err);
      document.getElementById("hero-deck").textContent =
        "Unable to load league dispatch data. Please refresh in a moment.";
    }
  }

  init();
})();
