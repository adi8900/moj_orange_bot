# Orange Auto Login Bot

Bot do automatycznego logowania do Mój Orange (Docker + Telegram SMS).

## Config

`.env`:
```env
ORANGE_LOGIN=
ORANGE_PASSWORD=
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
```
## Run
docker compose up --build
## Cron
0 3 6 * * docker restart orange-bot
