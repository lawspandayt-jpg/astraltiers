const config = window.TIERLIST_CONFIG || {};
const discordUrl = config.discordUrl || "https://discord.gg/";

const modes = {
  crystal: {
    title: "Crystal PvP Rankings",
    subtext: "Crystal PvP tiers from your Discord bot leaderboard.",
  },
};

const tierColors = {
  LT1: "#d2a33e",
  HT1: "#f4c542",
  LT2: "#8c99aa",
  HT2: "#b6c4d8",
  LT3: "#bd7639",
  HT3: "#ef9545",
  LT4: "#6d5b96",
  HT4: "#9b83d8",
  LT5: "#525d6f",
  HT5: "#6d7c92",
};

const modeIcons = {
  crystal: "&#9670;",
};

let players = [];

const tierOrder = ["crystal"];
const rankColors = ["#efbd35", "#8da6ad", "#c46c2d", "#26394f", "#26394f", "#26394f", "#26394f", "#26394f"];
let activeMode = "crystal";

const playersEl = document.querySelector("#players");
const emptyState = document.querySelector("#emptyState");
const tableTitle = document.querySelector("#tableTitle");
const tableSubtext = document.querySelector("#tableSubtext");
const searchInput = document.querySelector("#playerSearch");
const dataSource = document.querySelector("#dataSource");
const totalPlayers = document.querySelector("#totalPlayers");
const topPlayer = document.querySelector("#topPlayer");
const topRegion = document.querySelector("#topRegion");
const lastUpdated = document.querySelector("#lastUpdated");
const discordLinks = document.querySelectorAll("#discordNav, #discordButton");
const discordCards = document.querySelectorAll(".discord-card");

function setupConfig() {
  document.title = `${config.siteName || "Crystal Tiers"} | Crystal PvP Tierlist`;
  document.querySelector(".brand-text").textContent = config.siteName || "Crystal Tiers";
  lastUpdated.textContent = config.lastUpdated || "Today";
  [...discordLinks, ...discordCards].forEach((link) => {
    link.href = discordUrl;
  });
}

function modeScore(player, mode) {
  const tier = player.tiers[mode];
  const index = ["HT1", "LT1", "HT2", "LT2", "HT3", "LT3", "HT4", "LT4", "HT5", "LT5"].indexOf(tier);
  return index === -1 ? -1 : 100 - index;
}

function sortedPlayers() {
  const search = searchInput.value.trim().toLowerCase();
  return [...players]
    .filter((player) => player.name.toLowerCase().includes(search))
    .sort((a, b) => modeScore(b, activeMode) - modeScore(a, activeMode));
}

function avatarUrl(name) {
  return `https://mc-heads.net/body/${encodeURIComponent(name)}/right`;
}

function renderTier(mode, tier) {
  if (!tier) {
    return `
      <span class="tier-chip" title="No tier">
        <span class="tier-icon">&middot;</span>
        <span class="tier-label">-</span>
      </span>
    `;
  }

  return `
    <span class="tier-chip" title="${mode.toUpperCase()} ${tier}" style="--tier-color: ${tierColors[tier] || "#8c99aa"}">
      <span class="tier-icon">${modeIcons[mode] || "&#9670;"}</span>
      <span class="tier-label">${tier}</span>
    </span>
  `;
}

function render() {
  const rows = sortedPlayers();
  const modeInfo = modes[activeMode];

  tableTitle.textContent = modeInfo.title;
  tableSubtext.textContent = modeInfo.subtext;
  emptyState.hidden = rows.length > 0;
  renderStats(rows);

  playersEl.innerHTML = rows
    .map((player, index) => {
      const availableModes = tierOrder.filter((mode) => player.tiers[mode]);
      const modesToShow = availableModes.length ? availableModes : ["crystal"];
      const tiers = modesToShow.map((mode) => renderTier(mode, player.tiers[mode])).join("");
      const regionColor = player.region === "EU" ? "#52d970" : player.region === "NA" ? "#ed5f73" : "#69b9ff";
      const meta = `${player.points} points`;

      return `
        <article class="player-row">
          <div class="rank-card" style="--rank-color: ${rankColors[index] || "#26394f"}">
            <strong>${index + 1}.</strong>
            <img class="avatar" src="${avatarUrl(player.minecraft)}" alt="" loading="lazy" />
          </div>

          <div class="player-main">
            <div class="player-name">${player.name}</div>
            <div class="player-title"><b>*</b> ${player.rank} - ${meta}</div>
          </div>

          <div class="region" style="--region-color: ${regionColor}">${player.region}</div>
          <div class="tier-list">${tiers}</div>
        </article>
      `;
    })
    .join("");
}

function renderStats(rows) {
  const regionCounts = players.reduce((counts, player) => {
    counts[player.region] = (counts[player.region] || 0) + 1;
    return counts;
  }, {});
  const regionLeader = Object.entries(regionCounts).sort((a, b) => b[1] - a[1])[0];

  totalPlayers.textContent = players.length;
  topPlayer.textContent = rows[0]?.name || "-";
  topRegion.textContent = regionLeader ? regionLeader[0] : "-";
}

function normalizePlayers(data) {
  const list = Array.isArray(data) ? data : data.players || data.rankings || [];

  return list.map((player) => ({
    name: player.name || player.username || player.minecraft || "Unknown",
    minecraft: player.minecraft || player.username || player.name || "Steve",
    region: player.region || "NA",
    rank: player.rank || player.title || `${player.tiers?.crystal || player.current_tier || "Unranked"} Crystal PvP`,
    points: Number(player.points || player.score || 0),
    lastTested: player.lastTested || player.last_test_date || null,
    tester: player.tester || player.last_tester_name || null,
    tiers: player.tiers || {},
  }));
}

function formatShortDate(value) {
  if (!value) return "";
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return "";
  return date.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

document.querySelectorAll(".mode-tab").forEach((button) => {
  button.addEventListener("click", () => {
    activeMode = button.dataset.mode;
    document.querySelectorAll(".mode-tab").forEach((tab) => tab.classList.toggle("is-active", tab === button));
    render();
  });
});

searchInput.addEventListener("input", render);

window.addEventListener("keydown", (event) => {
  if (event.key === "/" && document.activeElement !== searchInput) {
    event.preventDefault();
    searchInput.focus();
  }
});

async function loadBotData() {
  if (!config.apiEndpoint) {
    players = normalizePlayers(window.TIERLIST_PLAYERS || []);
    dataSource.textContent = players.length ? "Using bot export" : "No bot data connected";
    return;
  }

  try {
    const response = await fetch(config.apiEndpoint);
    if (!response.ok) throw new Error("Could not load rankings");
    players = normalizePlayers(await response.json());
    dataSource.textContent = "Using bot API";
  } catch {
    dataSource.textContent = "Bot data not found";
  }
}

setupConfig();
loadBotData().finally(render);
