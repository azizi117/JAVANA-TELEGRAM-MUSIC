# JAVANA Telegram Music Player

A standalone Telegram voice-chat music player. This repository is separate from **JAVANA AI SIGNAL**.

## Current design

- A dedicated Telegram user session joins an active channel/group voice chat through PyTgCalls.
- Commands are sent by the authenticated account itself in the configured target channel.
- Audio is read only from local files in `music/` (MP3, M4A, AAC, OGG, OPUS, WAV, FLAC).
- Queue, pause, resume, skip, stop, volume, and status commands.
- No YouTube scraping, external stream extraction, or automatic real-money/trading integration.

## Commands

Send these commands in the configured channel using the Telegram account connected to the player:

| Command | Action |
|---|---|
| `/play filename.mp3` | Play a local audio file, or add it to the queue |
| `/queue` | Show the queue |
| `/pause` | Pause playback |
| `/resume` | Resume playback |
| `/skip` | Skip to the next queued track |
| `/stop` | Stop and clear the queue |
| `/volume 0-200` | Set playback volume |
| `/status` | Show player status |
| `/help` | Show commands |

The channel must already have an active voice chat. The Telegram account used by the player must be a member with permission to join/speak in that voice chat.

## Local setup

1. Use Python 3.10+ and install FFmpeg.
2. Install dependencies: `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and fill in the values.
4. Put audio files you own or are licensed to broadcast into `music/`.
5. Start with `python bot.py`.

### Telegram credentials

- Create an API ID and API hash at https://my.telegram.org.
- Create a dedicated Telegram account for voice playback.
- Generate its Pyrogram session string locally. Never send the session string, API hash, or other credentials in chat or commit them to GitHub.
- Set `TARGET_CHAT_ID` to the numeric ID of the channel (usually starts with `-100`).

## Render

This application is designed as a **Background Worker**, not a public web service. A Render worker deployment is not created by this commit. Configure the environment variables securely in Render before deploying. Persistent storage is required if audio files are to be uploaded or retained between deploys; otherwise include permitted audio files in the repository (observe repository size limits and licensing).

## Safety and permissions

Only broadcast audio you own or are authorized to distribute. Do not upload private Telegram session data or API credentials. Keep this repository private before adding any audio files or other sensitive material.

## Project status

Initial code scaffold. Live voice-chat operation still requires Telegram credentials, an active voice chat, a permitted audio file, and end-to-end testing.
