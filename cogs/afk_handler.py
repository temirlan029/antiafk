import discord
from discord.ext import commands
import asyncio
import logging
import os

log = logging.getLogger(__name__)

GUILD_ID = int(os.getenv("GUILD_ID"))
AFK_CHANNEL_ID = int(os.getenv("AFK_CHANNEL_ID"))
LOG_CHANNEL_ID = int(os.getenv("LOG_CHANNEL_ID"))
DISCONNECT_DELAY = 5  # секунд до отключения


class AFKHandler(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._pending: set[int] = set()

    async def send_log(self, member: discord.Member, disconnected: bool):
        """Отправляет embed в лог-канал."""
        channel = self.bot.get_channel(LOG_CHANNEL_ID)
        if channel is None:
            log.warning(f"Лог-канал {LOG_CHANNEL_ID} не найден!")
            return

        if disconnected:
            color = discord.Color.from_rgb(255, 80, 80)   # красный — отключён
            status = "🔇 Отключён из АФК-канала"
        else:
            color = discord.Color.from_rgb(100, 200, 100)  # зелёный — ушёл сам
            status = "✅ Покинул АФК-канал самостоятельно"

        embed = discord.Embed(color=color, timestamp=discord.utils.utcnow())
        embed.set_author(
            name=f"{member.display_name}",
            icon_url=member.display_avatar.url,
        )
        embed.add_field(name="Статус", value=status, inline=False)
        embed.set_footer(text=f"ID: {member.id}")

        await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ):
        # Игнорируем ботов
        if member.bot:
            return

        # Работаем только на нашем сервере
        if member.guild.id != GUILD_ID:
            return

        # Проверяем: пользователь оказался в АФК-канале
        if after.channel is None or after.channel.id != AFK_CHANNEL_ID:
            return

        # Если задача уже запущена для этого пользователя — не дублируем
        if member.id in self._pending:
            return

        log.info(
            f"{member.display_name} попал в АФК-канал. "
            f"Отключение через {DISCONNECT_DELAY} сек..."
        )

        self._pending.add(member.id)
        try:
            await asyncio.sleep(DISCONNECT_DELAY)

            # Обновляем состояние пользователя
            await member.guild.fetch_member(member.id)
            current_voice = member.voice

            if current_voice and current_voice.channel and current_voice.channel.id == AFK_CHANNEL_ID:
                await member.move_to(None)
                log.info(f"{member.display_name} отключён из АФК-канала.")
                await self.send_log(member, disconnected=True)
            else:
                log.info(f"{member.display_name} сам покинул АФК-канал.")
                await self.send_log(member, disconnected=False)

        except discord.Forbidden:
            log.error(f"Нет прав для отключения {member.display_name}.")
        except discord.HTTPException as e:
            log.error(f"Ошибка при отключении {member.display_name}: {e}")
        finally:
            self._pending.discard(member.id)


async def setup(bot: commands.Bot):
    await bot.add_cog(AFKHandler(bot))
