from __future__ import annotations

import asyncio
import logging
import os
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from pyrogram import Client, filters, idle
from pyrogram.types import Message
from pytgcalls import PyTgCalls, filters as call_filters
from pytgcalls.types import MediaStream, StreamEnded

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("javana-music")

API_ID = int(os.environ.get("API_ID", "0"))
API_HASH = os.environ.get("API_HASH", "")
SESSION_STRING = os.environ.get("SESSION_STRING", "")
TARGET_CHAT_ID = int(os.environ.get("TARGET_CHAT_ID", "0"))
PLAYER_NAME = os.environ.get("PLAYER_NAME", "JAVANA Music Player")

MUSIC_DIR = Path(os.environ.get("MUSIC_DIR", "music")).resolve()
SUPPORTED_AUDIO = {".mp3", ".m4a", ".aac", ".ogg", ".opus", ".wav", ".flac"}

if not API_ID or not API_HASH or not SESSION_STRING or not TARGET_CHAT_ID:
    raise RuntimeError(
        "Missing configuration. Set API_ID, API_HASH, SESSION_STRING, "
        "and TARGET_CHAT_ID in the environment."
    )

MUSIC_DIR.mkdir(parents=True, exist_ok=True)

telegram = Client(
    name="javana_music_user",
    api_id=API_ID,
    api_hash=API_HASH,
    session_string=SESSION_STRING,
)
calls = PyTgCalls(telegram)


@dataclass(frozen=True)
class Track:
    path: Path

    @property
    def title(self) -> str:
        return self.path.stem


queue: deque[Track] = deque()
current_track: Track | None = None
playback_lock = asyncio.Lock()
is_paused = False


def find_track(query: str) -> Track | None:
    """Find a permitted local audio file by filename or title."""
    clean_query = query.strip().strip('"').strip("'")
    if not clean_query:
        return None

    candidate = (MUSIC_DIR / clean_query).resolve()
    if candidate.parent != MUSIC_DIR or not candidate.is_file():
        candidate = None

    if candidate and candidate.suffix.lower() in SUPPORTED_AUDIO:
        return Track(candidate)

    normalized = clean_query.casefold()
    for path in MUSIC_DIR.iterdir():
        if path.is_file() and path.suffix.lower() in SUPPORTED_AUDIO:
            if path.name.casefold() == normalized or path.stem.casefold() == normalized:
                return Track(path)
    return None


async def start_track(chat_id: int, track: Track) -> None:
    global current_track, is_paused
    async with playback_lock:
        current_track = track
        is_paused = False
        # MediaStream's IGNORE flag makes this an audio-only voice-chat stream.
        await calls.play(
            chat_id,
            MediaStream(
                str(track.path),
                video_flags=MediaStream.Flags.IGNORE,
            ),
        )
    log.info("Now playing: %s", track.path.name)


async def play_next(chat_id: int) -> bool:
    if not queue:
        return False
    track = queue.popleft()
    await start_track(chat_id, track)
    return True


async def reply(message: Message, text: str) -> None:
    await message.reply_text(text, quote=True)


def command_filter(command: str):
    # The dedicated user account itself sends commands in the target channel.
    return filters.outgoing & filters.chat(TARGET_CHAT_ID) & filters.command(command)


@telegram.on_message(command_filter(["help", "start"]))
async def help_handler(_: Client, message: Message) -> None:
    await reply(
        message,
        "🎵 **JAVANA Music Player**\n\n"
        "/play filename.mp3 — پخش یا افزودن آهنگ به صف\n"
        "/queue — نمایش صف پخش\n"
        "/pause — مکث\n"
        "/resume — ادامه پخش\n"
        "/skip — آهنگ بعدی\n"
        "/stop — توقف و پاک‌کردن صف\n"
        "/volume 0-200 — تنظیم صدا\n"
        "/status — وضعیت پخش\n"
        "/help — راهنما",
    )


@telegram.on_message(command_filter("play"))
async def play_handler(_: Client, message: Message) -> None:
    global current_track
    query = message.text.split(maxsplit=1)
    if len(query) < 2:
        await reply(message, "نام فایل را بنویس. مثال: /play song.mp3")
        return

    track = find_track(query[1])
    if not track:
        await reply(
            message,
            "این فایل در پوشه music پیدا نشد. نام فایل صوتی مجاز را دقیق بنویس.",
        )
        return

    if current_track is None:
        try:
            await start_track(TARGET_CHAT_ID, track)
            await reply(message, f"▶️ شروع پخش: **{track.title}**")
        except Exception as exc:
            log.exception("Could not start voice-chat playback")
            current_track = None
            await reply(message, f"پخش شروع نشد: {type(exc).__name__}. "
                                 "مطمئن شو ویس‌چت کانال فعال است و حساب پخش اجازه صحبت دارد.")
    else:
        queue.append(track)
        await reply(message, f"➕ به صف اضافه شد: **{track.title}** | جایگاه: {len(queue)}")


@telegram.on_message(command_filter("queue"))
async def queue_handler(_: Client, message: Message) -> None:
    lines = []
    if current_track:
        lines.append(f"▶️ در حال پخش: {current_track.title}")
    else:
        lines.append("⏹ چیزی در حال پخش نیست.")
    if queue:
        lines.extend(f"{i}. {track.title}" for i, track in enumerate(queue, start=1))
    else:
        lines.append("صف انتظار خالی است.")
    await reply(message, "\n".join(lines))


@telegram.on_message(command_filter("pause"))
async def pause_handler(_: Client, message: Message) -> None:
    global is_paused
    if current_track is None:
        await reply(message, "آهنگی در حال پخش نیست.")
        return
    try:
        await calls.pause(TARGET_CHAT_ID)
        is_paused = True
        await reply(message, "⏸ پخش مکث شد.")
    except Exception as exc:
        await reply(message, f"مکث انجام نشد: {type(exc).__name__}")


@telegram.on_message(command_filter("resume"))
async def resume_handler(_: Client, message: Message) -> None:
    global is_paused
    if current_track is None:
        await reply(message, "آهنگی برای ادامه وجود ندارد.")
        return
    try:
        await calls.resume(TARGET_CHAT_ID)
        is_paused = False
        await reply(message, "▶️ پخش ادامه یافت.")
    except Exception as exc:
        await reply(message, f"ادامه پخش انجام نشد: {type(exc).__name__}")


@telegram.on_message(command_filter("skip"))
async def skip_handler(_: Client, message: Message) -> None:
    global current_track
    try:
        await calls.leave_call(TARGET_CHAT_ID)
        current_track = None
        if await play_next(TARGET_CHAT_ID):
            await reply(message, f"⏭ آهنگ بعدی: **{current_track.title}**")
        else:
            await reply(message, "صف تمام شد؛ پخش متوقف شد.")
    except Exception as exc:
        log.exception("Skip failed")
        await reply(message, f"رد کردن آهنگ انجام نشد: {type(exc).__name__}")


@telegram.on_message(command_filter("stop"))
async def stop_handler(_: Client, message: Message) -> None:
    global current_track, is_paused
    queue.clear()
    try:
        await calls.leave_call(TARGET_CHAT_ID)
    except Exception:
        log.info("No active voice call to leave.")
    current_track = None
    is_paused = False
    await reply(message, "⏹ پخش متوقف شد و صف پاک شد.")


@telegram.on_message(command_filter("volume"))
async def volume_handler(_: Client, message: Message) -> None:
    parts = message.text.split(maxsplit=1)
    if len(parts) != 2 or not parts[1].isdigit():
        await reply(message, "عدد صدا را بین 0 تا 200 وارد کن. مثال: /volume 80")
        return
    volume = int(parts[1])
    if not 0 <= volume <= 200:
        await reply(message, "مقدار صدا باید بین 0 تا 200 باشد.")
        return
    try:
        await calls.change_volume_call(TARGET_CHAT_ID, volume)
        await reply(message, f"🔊 صدای پخش روی {volume}% تنظیم شد.")
    except Exception as exc:
        await reply(message, f"تنظیم صدا انجام نشد: {type(exc).__name__}")


@telegram.on_message(command_filter("status"))
async def status_handler(_: Client, message: Message) -> None:
    if current_track is None:
        status = "⏹ متوقف"
    elif is_paused:
        status = f"⏸ مکث‌شده: {current_track.title}"
    else:
        status = f"▶️ در حال پخش: {current_track.title}"
    await reply(message, f"🎵 **{PLAYER_NAME}**\n{status}\nآهنگ‌های صف: {len(queue)}")


@calls.on_update(call_filters.stream_end())
async def stream_end_handler(_: PyTgCalls, update: StreamEnded) -> None:
    global current_track, is_paused
    if update.chat_id != TARGET_CHAT_ID:
        return
    current_track = None
    is_paused = False
    try:
        if await play_next(TARGET_CHAT_ID):
            log.info("Automatically advanced to: %s", current_track.title)
        else:
            log.info("Queue finished.")
    except Exception:
        log.exception("Could not start the next queued track")
        current_track = None


async def main() -> None:
    log.info("Starting %s for chat %s", PLAYER_NAME, TARGET_CHAT_ID)
    await telegram.start()
    try:
        await calls.start()
        log.info("Telegram client and voice-call engine are ready.")
        await idle()
    finally:
        try:
            await calls.stop()
        except Exception:
            log.exception("Error while stopping PyTgCalls")
        await telegram.stop()


if __name__ == "__main__":
    asyncio.run(main())
