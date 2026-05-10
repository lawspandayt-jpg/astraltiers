import json
import pathlib
import sqlite3
import urllib.error
import urllib.parse
import urllib.request

BOT_DATABASE = pathlib.Path(
    r"C:\Users\OhMar\Documents\Codex\2026-05-09\build-me-a-discord-bot-for\data\astral-tiers.sqlite"
)
BOT_ENV = pathlib.Path(r"C:\Users\OhMar\Documents\Codex\2026-05-09\build-me-a-discord-bot-for\.env")
OUTPUT_FILE = pathlib.Path(__file__).resolve().parent / "data" / "players.js"

TIER_ORDER = ["HT1", "LT1", "HT2", "LT2", "HT3", "LT3", "HT4", "LT4", "HT5", "LT5"]
TIER_SCORE = {
    "HT1": 100,
    "LT1": 92,
    "HT2": 84,
    "LT2": 76,
    "HT3": 68,
    "LT3": 60,
    "HT4": 52,
    "LT4": 44,
    "HT5": 36,
    "LT5": 28,
}

PLAYER_OVERRIDES = {
    "ohmarker": {
        "name": "ewgdffdhfhwerefw",
        "minecraft": "ewgdffdhfhwerefw",
        "tier": "HT3",
    }
}


def load_env():
    values = {}
    if not BOT_ENV.exists():
        return values

    for line in BOT_ENV.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def discord_request(path, token):
    request = urllib.request.Request(
        f"https://discord.com/api/v10{path}",
        headers={
            "Authorization": f"Bot {token}",
            "User-Agent": "AstralTiersWebsiteExporter/1.0",
        },
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def best_tier(tiers):
    found = [tier for tier in tiers if tier in TIER_ORDER]
    if not found:
        return None
    return sorted(found, key=TIER_ORDER.index)[0]


def fetch_discord_role_players():
    env = load_env()
    token = env.get("DISCORD_TOKEN")
    guild_id = env.get("GUILD_ID")

    if not token or not guild_id:
        print("Discord role sync skipped: DISCORD_TOKEN or GUILD_ID is missing.")
        return []

    try:
        roles = discord_request(f"/guilds/{guild_id}/roles", token)
        role_names = {role["id"]: role["name"] for role in roles}
        tier_role_ids = {role_id for role_id, name in role_names.items() if name in TIER_ORDER}
        region_role_ids = {
            role_id: name.replace("Region ", "")
            for role_id, name in role_names.items()
            if name.startswith("Region ")
        }

        members = []
        after = "0"
        while True:
            query = urllib.parse.urlencode({"limit": 1000, "after": after})
            batch = discord_request(f"/guilds/{guild_id}/members?{query}", token)
            if not batch:
                break
            members.extend(batch)
            after = batch[-1]["user"]["id"]
            if len(batch) < 1000:
                break
    except urllib.error.HTTPError as error:
        print(f"Discord role sync skipped: HTTP {error.code}.")
        if error.code == 403:
            print("Tip: enable Server Members Intent for the bot and make sure it is in this server.")
        return []
    except Exception as error:
        print(f"Discord role sync skipped: {error}")
        return []

    players = []
    for member in members:
        member_roles = set(member.get("roles", []))
        tier = best_tier(role_names[role_id] for role_id in member_roles & tier_role_ids)
        if not tier:
            continue

        user = member.get("user", {})
        display_name = member.get("nick") or user.get("global_name") or user.get("username") or f"discord-{user.get('id', 'unknown')}"
        region = next((region for role_id, region in region_role_ids.items() if role_id in member_roles), "NA")

        players.append(
            {
                "discordUserId": user.get("id"),
                "name": display_name,
                "minecraft": display_name,
                "region": region,
                "rank": f"{tier} Crystal PvP",
                "points": TIER_SCORE.get(tier, 0),
                "lastTested": None,
                "tester": "Discord role",
                "tiers": {"crystal": tier},
            }
        )

    return players


def export_players():
    connection = sqlite3.connect(BOT_DATABASE)
    connection.row_factory = sqlite3.Row

    rows = connection.execute(
        """
        SELECT discord_user_id, minecraft_username, region, current_tier, last_test_date, last_tester_name, updated_at
        FROM players
        WHERE current_tier IS NOT NULL
          AND TRIM(current_tier) != ''
          AND current_tier != 'Untiered'
        ORDER BY CASE current_tier
          WHEN 'HT1' THEN 1
          WHEN 'LT1' THEN 2
          WHEN 'HT2' THEN 3
          WHEN 'LT2' THEN 4
          WHEN 'HT3' THEN 5
          WHEN 'LT3' THEN 6
          WHEN 'HT4' THEN 7
          WHEN 'LT4' THEN 8
          WHEN 'HT5' THEN 9
          WHEN 'LT5' THEN 10
          ELSE 99
        END,
        LOWER(minecraft_username) ASC
        """
    ).fetchall()

    players_by_discord_id = {}
    players_by_name = {}

    for row in rows:
        original_name = row["minecraft_username"]
        override = PLAYER_OVERRIDES.get(original_name.lower(), {})
        tier = override.get("tier", row["current_tier"])
        name = override.get("name", original_name)
        minecraft = override.get("minecraft", name)
        player = {
            "discordUserId": row["discord_user_id"],
            "name": name,
            "minecraft": minecraft,
            "region": row["region"] or "NA",
            "rank": f"{tier} Crystal PvP",
            "points": TIER_SCORE.get(tier, 0),
            "lastTested": row["last_test_date"],
            "tester": row["last_tester_name"],
            "tiers": {"crystal": tier},
        }
        if player["discordUserId"]:
            players_by_discord_id[player["discordUserId"]] = player
        players_by_name[name.lower()] = player

    database_count = len(rows)
    role_players = fetch_discord_role_players()
    print(f"Database tiered players: {database_count}")
    print(f"Discord tier-role players: {len(role_players)}")

    for role_player in role_players:
        override = PLAYER_OVERRIDES.get(role_player["name"].lower(), {})
        if override:
            tier = override.get("tier", role_player["tiers"]["crystal"])
            role_player["name"] = override.get("name", role_player["name"])
            role_player["minecraft"] = override.get("minecraft", role_player["minecraft"])
            role_player["rank"] = f"{tier} Crystal PvP"
            role_player["points"] = TIER_SCORE.get(tier, 0)
            role_player["tiers"] = {"crystal": tier}

        existing = players_by_discord_id.get(role_player.get("discordUserId")) or players_by_name.get(role_player["name"].lower())
        if not existing:
            if role_player.get("discordUserId"):
                players_by_discord_id[role_player["discordUserId"]] = role_player
            players_by_name[role_player["name"].lower()] = role_player
            continue

        current_tier = existing["tiers"]["crystal"]
        role_tier = role_player["tiers"]["crystal"]
        if TIER_ORDER.index(role_tier) < TIER_ORDER.index(current_tier):
            existing["rank"] = f"{role_tier} Crystal PvP"
            existing["points"] = TIER_SCORE.get(role_tier, 0)
            existing["tiers"] = {"crystal": role_tier}

    players = list({id(player): player for player in players_by_name.values()}.values())
    players.sort(key=lambda player: (TIER_ORDER.index(player["tiers"]["crystal"]), player["name"].lower()))
    public_players = [{key: value for key, value in player.items() if key != "discordUserId"} for player in players]

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(
        "window.TIERLIST_PLAYERS = " + json.dumps(public_players, indent=2) + ";\n",
        encoding="utf-8",
    )
    return len(public_players)


if __name__ == "__main__":
    count = export_players()
    print(f"Exported {count} tiered players.")
