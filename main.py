import discord
from discord import app_commands
from discord.ext import commands
import youtube_dl
import asyncio
import os  # 👈 Importar os para leer variables de entorno

# Configuración de intents
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# Suprimir logs de youtube_dl
youtube_dl.utils.bug_reports_message = lambda: ''

ytdl_format_options = {
    'format': 'bestaudio/best',
    'quiet': True,
    'extractaudio': True,
    'audioformat': 'mp3',
    'outtmpl': '%(extractor)s-%(id)s-%(title)s.%(ext)s',
    'restrictfilenames': True,
    'noplaylist': True,
    'nocheckcertificate': True,
    'ignoreerrors': False,
    'logtostderr': False,
    'default_search': 'auto',
    'source_address': '0.0.0.0'
}

ffmpeg_options = {
    'options': '-vn'
}

ytdl = youtube_dl.YoutubeDL(ytdl_format_options)

class YTDLSource(discord.PCMVolumeTransformer):
    def __init__(self, source, *, data, volume=0.5):
        super().__init__(source, volume)
        self.data = data
        self.title = data.get('title')

    @classmethod
    async def from_url(cls, url, *, loop=None, stream=False):
        loop = loop or asyncio.get_event_loop()
        data = await loop.run_in_executor(None, lambda: ytdl.extract_info(url, download=not stream))

        if data is None:
            return None

        if 'entries' in data:
            data = data['entries'][0]

        filename = data['url'] if stream else ytdl.prepare_filename(data)
        return cls(discord.FFmpegPCMAudio(filename, **ffmpeg_options), data=data)

# Evento: Bot listo
@bot.event
async def on_ready():
    try:
        synced = await bot.tree.sync()
        print(f"✅ Bot conectado como {bot.user} | {len(synced)} comandos sincronizados")
    except Exception as e:
        print(f"Error al sincronizar comandos: {e}")

# Slash command: Unirse al canal de voz
@bot.tree.command(name="join", description="El bot se une a tu canal de voz")
async def join(interaction: discord.Interaction):
    if interaction.user.voice:
        channel = interaction.user.voice.channel
        await channel.connect()
        await interaction.response.send_message(f"✅ Conectado a **{channel}**")
    else:
        await interaction.response.send_message("❌ Debes estar en un canal de voz.")

# Slash command: Salir del canal de voz
@bot.tree.command(name="leave", description="El bot sale del canal de voz")
async def leave(interaction: discord.Interaction):
    if interaction.guild.voice_client:
        await interaction.guild.voice_client.disconnect()
        await interaction.response.send_message("👋 Me he desconectado.")
    else:
        await interaction.response.send_message("❌ No estoy en un canal de voz.")

# Slash command: Reproducir música
@bot.tree.command(name="play", description="Reproduce música desde un enlace")
async def play(interaction: discord.Interaction, url: str):
    if not interaction.user.voice:
        await interaction.response.send_message("❌ Debes estar en un canal de voz para usar este comando.")
        return

    voice_client = interaction.guild.voice_client
    if not voice_client:
        channel = interaction.user.voice.channel
        voice_client = await channel.connect()

    await interaction.response.defer()

    player = await YTDLSource.from_url(url, loop=bot.loop, stream=True)
    if player is None:
        await interaction.followup.send("❌ No se pudo obtener audio del enlace.")
        return

    voice_client.play(player, after=lambda e: print(f"Error: {e}") if e else None)
    await interaction.followup.send(f"🎶 Reproduciendo: **{player.title}**")

# Slash command: Pausar
@bot.tree.command(name="pause", description="Pausa la música")
async def pause(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if vc and vc.is_playing():
        vc.pause()
        await interaction.response.send_message("⏸️ Música pausada.")
    else:
        await interaction.response.send_message("❌ No hay música reproduciéndose.")

# Slash command: Reanudar
@bot.tree.command(name="resume", description="Reanuda la música pausada")
async def resume(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if vc and vc.is_paused():
        vc.resume()
        await interaction.response.send_message("▶️ Música reanudada.")
    else:
        await interaction.response.send_message("❌ No hay música pausada.")

# Slash command: Parar
@bot.tree.command(name="stop", description="Detiene la música")
async def stop(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if vc and vc.is_playing():
        vc.stop()
        await interaction.response.send_message("⏹️ Música detenida.")
    else:
        await interaction.response.send_message("❌ No hay música reproduciéndose.")

# Ejecutar el bot con variable de entorno
bot.run(os.getenv("DISCORD_TOKEN"))  # 👈 AQUÍ ya no va el token directo
