# Crystal PvP Tierlist Website

This is a static leaderboard website for a Crystal PvP tierlist. It only displays Crystal PvP rankings.

## Customize Site Info

Open `config.js` to change your site name, Discord invite, and optional Discord bot API endpoint.

```js
window.TIERLIST_CONFIG = {
  siteName: "Astral Tiers",
  domain: "AstralTiers.com",
  discordUrl: "https://discord.gg/jZkRJUaxJz",
  apiEndpoint: "https://your-api.com/rankings",
  lastUpdated: "May 10, 2026"
};
```

## Custom Domain

The `CNAME` file is set to `AstralTiers.com` for hosts like GitHub Pages. You still need to own the domain and point its DNS records to your website host.

## Connect Your Discord Bot

Do not put your Discord bot token in this website. Browser code is public.

Use one of these safe options:

1. Set `apiEndpoint` in `config.js` to a public endpoint from your bot/backend.
2. Export your bot tierlist to `data/players.js`.

The website accepts either an array:

```json
window.TIERLIST_PLAYERS = [
  {
    "name": "PlayerName",
    "minecraft": "MinecraftUsername",
    "region": "NA",
    "rank": "Combat Master",
    "points": 330,
    "tiers": {
      "crystal": "HT1"
    }
  }
];
```

Or set `apiEndpoint` in `config.js` to an endpoint that returns this array, or an object with a `players` or `rankings` array.

## Auto Update From Your Bot

Run this file while your Discord bot is running:

```powershell
.\watch-tierlist.ps1
```

It refreshes `data/players.js` every 30 seconds from saved database tiers and Discord tier roles.

For Discord role syncing, your bot `.env` needs `DISCORD_TOKEN` and `GUILD_ID`, and the bot may need the Server Members Intent enabled in the Discord Developer Portal.

Each player uses this shape:

```js
{
  name: "PlayerName",
  minecraft: "MinecraftUsername",
  region: "NA",
  rank: "Combat Master",
  points: 330,
  tiers: {
    crystal: "HT1"
  }
}
```

## Connect Your Discord Bot

If your bot can expose rankings through an API, replace the static `players` array in `script.js` with a fetch call to your endpoint, then call `render()` after loading the data.

Example:

```js
const response = await fetch("/api/rankings");
players = await response.json();
render();
```

## Run Locally

Open `index.html` in a browser, or run any simple static web server from this folder.
