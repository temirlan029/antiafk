import discord
from discord.ext import commands
import os
import logging
import asyncio
from dotenv import load_dotenv

# Загрузка переменных окружения из .env
load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = int(os.getenv("GUILD_ID"))

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

# Настройка интентов
intents = discord.Intents.default()
intents.voice_states = True
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    guild = bot.get_guild(GUILD_ID)
    if guild:
        log.info(f"Бот запущен | Сервер: {guild.name} ({guild.id})")
    else:
        log.warning(f"Бот запущен, но сервер с ID {GUILD_ID} не найден!")


@bot.event
async def on_close():
    log.info("Бот отключается... Завершение работы.")


async def main():
    async with bot:
        await bot.load_extension("cogs.afk_handler")
        try:
            await bot.start(TOKEN)
        except KeyboardInterrupt:
            pass
        finally:
            if not bot.is_closed():
                await bot.close()
            log.info("Бот успешно остановлен.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Получен сигнал завершения (Ctrl+C). Бот остановлен.")
