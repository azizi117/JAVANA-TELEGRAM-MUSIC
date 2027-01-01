# JAVANA Telegram Music Player

A standalone Telegram voice-chat music player. This repository is separate from **JAVANA AI SIGNAL**.

## Features

- A dedicated Telegram user session joins an active channel/group voice chat through PyTgCalls.
- Commands are sent by the authenticated playback account itself in the configured target channel.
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

The channel voice chat must already be active. The playback account must be a channel member with permission to join and speak.

## Telegram setup

1. Create an API ID and API hash at https://my.telegram.org.
2. Use a separate Telegram account dedicated to playback.
3. Generate that account's Pyrogram session string locally. Never send the session string or API credentials in chat or commit them to GitHub.
4. Set `TARGET_CHAT_ID` to the numeric channel ID (usually starts with `-100`).

## Deploy on Render

The included `render.yaml` defines a separate **Background Worker** in Frankfurt. It is not a public website. The first Render Blueprint sync must be reviewed and approved, and all four Telegram environment variables must be supplied securely in Render.

A paid worker plan is specified in the Blueprint. No service is running until the Blueprint is approved and deployed.

## Audio files

Place audio files you own or are licensed to broadcast into `music/`. The current worker image contains only the repository files; add authorized tracks to the repository before deployment, or configure persistent storage in a later step. Keep the repository private before adding audio files.

## Project status

The bot code, Docker build definition, and Render worker Blueprint are prepared. Live voice-chat operation is **not yet tested** and requires Telegram credentials, an active voice chat, a permitted audio file, and a successful first deployment.
