from __future__ import annotations

import os
from pathlib import Path

import discord
from discord import app_commands
from dotenv import load_dotenv

from .engine import GameEngine, GameError


BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")


def _db_path() -> Path:
    configured = Path(os.getenv("DEMO_DB_PATH", "data/demo.db"))
    return configured if configured.is_absolute() else BASE_DIR / configured


engine = GameEngine(db_path=_db_path())


class SoulLineDemoClient(discord.Client):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self) -> None:
        guild_id = os.getenv("DEMO_GUILD_ID", "").strip()
        if guild_id:
            guild = discord.Object(id=int(guild_id))
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
        else:
            await self.tree.sync()


client = SoulLineDemoClient()


async def _reply(interaction: discord.Interaction, content: str, *, ephemeral: bool = False) -> None:
    if interaction.response.is_done():
        await interaction.followup.send(content, ephemeral=ephemeral)
    else:
        await interaction.response.send_message(content, ephemeral=ephemeral)


async def _run(interaction: discord.Interaction, operation, *, ephemeral: bool = False) -> None:
    try:
        result = operation()
        await _reply(interaction, result, ephemeral=ephemeral)
    except GameError as error:
        await _reply(interaction, str(error), ephemeral=True)


@client.tree.command(name="建立人物", description="建立 Soul Line 公開 DEMO 人物")
@app_commands.describe(name="人物名稱（1 到 20 字）")
async def create_character(interaction: discord.Interaction, name: str) -> None:
    await _run(
        interaction,
        lambda: engine.format_profile(engine.create_character(str(interaction.user.id), name)),
        ephemeral=True,
    )


@client.tree.command(name="人物", description="查看 DEMO 人物狀態")
async def profile(interaction: discord.Interaction) -> None:
    await _run(interaction, lambda: engine.format_profile(engine.profile(str(interaction.user.id))), ephemeral=True)


@client.tree.command(name="行動", description="查看所在地與可用行動")
async def action(interaction: discord.Interaction) -> None:
    await _run(
        interaction,
        lambda: engine.format_action_panel(engine.action_panel(str(interaction.user.id))),
        ephemeral=True,
    )


@client.tree.command(name="前往", description="前往 DEMO 開放地圖")
@app_commands.describe(destination="稚匯之城、愛神神殿、懸賞公會或悠悠草原")
async def travel(interaction: discord.Interaction, destination: str) -> None:
    await _run(
        interaction,
        lambda: (lambda entry: f"已前往「{entry['map_name']}」。\n{entry['description']}")(
            engine.travel(str(interaction.user.id), destination)
        ),
        ephemeral=True,
    )


@client.tree.command(name="祈禱", description="在愛神神殿取得今日祝福")
async def pray(interaction: discord.Interaction) -> None:
    await _run(
        interaction,
        lambda: (lambda effect: f"祈禱結果：{effect['effect_name']}\n{effect['message_text']}\n{effect['description']}")(
            engine.pray(str(interaction.user.id))
        ),
        ephemeral=True,
    )


@client.tree.command(name="任務", description="在懸賞公會查看 DEMO 任務")
async def quests(interaction: discord.Interaction) -> None:
    await _run(
        interaction,
        lambda: engine.format_quest_list(engine.list_quests(str(interaction.user.id))),
        ephemeral=True,
    )


@client.tree.command(name="接任務", description="在懸賞公會接取一項任務")
@app_commands.describe(quest="任務 ID 或名稱")
async def accept_quest(interaction: discord.Interaction, quest: str) -> None:
    await _run(
        interaction,
        lambda: (lambda entry: f"已接取：{entry['quest_name']}\n{entry['start_text']}")(
            engine.accept_quest(str(interaction.user.id), quest)
        ),
        ephemeral=True,
    )


@client.tree.command(name="進行中任務", description="查看目前任務進度")
async def quest_progress(interaction: discord.Interaction) -> None:
    await _run(
        interaction,
        lambda: engine.format_progress(engine.quest_progress(str(interaction.user.id))),
        ephemeral=True,
    )


@client.tree.command(name="回報任務", description="在懸賞公會回報一項任務")
@app_commands.describe(quest="任務 ID 或名稱")
async def report_quest(interaction: discord.Interaction, quest: str) -> None:
    await _run(
        interaction,
        lambda: (lambda entry: f"任務完成：{entry['quest_name']}\n{entry['complete_text']}\n{entry['reward_text']}")(
            engine.report_quest(str(interaction.user.id), quest)
        ),
        ephemeral=True,
    )


@client.tree.command(name="探索", description="探索目前地圖")
async def explore(interaction: discord.Interaction) -> None:
    await _run(
        interaction,
        lambda: engine.format_explore(engine.explore(str(interaction.user.id))),
    )


@client.tree.command(name="攻擊", description="進行一回合普通攻擊")
async def attack(interaction: discord.Interaction) -> None:
    await _run(
        interaction,
        lambda: engine.format_attack(engine.attack(str(interaction.user.id))),
    )


@client.tree.command(name="背包", description="查看 DEMO 背包")
async def inventory(interaction: discord.Interaction) -> None:
    await _run(
        interaction,
        lambda: engine.format_inventory(engine.inventory(str(interaction.user.id))),
        ephemeral=True,
    )


@client.event
async def on_ready() -> None:
    print(f"Soul Line DEMO logged in as {client.user}")


@client.event
async def on_message(message: discord.Message) -> None:
    if not message.content.strip().lower().startswith("sl "):
        return
    allowed_ai_ids = {
        value.strip() for value in os.getenv("AI_USER_IDS", "").split(",") if value.strip()
    }
    if message.author.bot and str(message.author.id) not in allowed_ai_ids:
        return
    try:
        response = engine.parse_ai_command(str(message.author.id), message.content)
    except GameError as error:
        response = str(error)
    await message.reply(response, mention_author=False)


def run() -> None:
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not token:
        raise RuntimeError("DISCORD_TOKEN is missing. Copy .env.example to .env and set the token.")
    client.run(token)

