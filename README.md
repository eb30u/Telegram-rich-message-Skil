# Telegram Rich HTML Skill

An AI agent skill for building and debugging Telegram bot messages, including Rich HTML, classic HTML, Persian RTL layouts, media, custom emoji, keyboards and captions.

## Install

Clone this repository into your agent's supported skills directory as `telegram-rich-html`. Its root contains `SKILL.md`. No third-party Python dependencies are required for the local checks.

```bash
git clone https://github.com/eb30u/Telegram-rich-message-Skil.git telegram-rich-html
cd telegram-rich-html
python3 scripts/test_html.py
python3 scripts/examples.py
```

## Contents

- `SKILL.md`: agent instructions and workflow
- `references/`: formatting, emoji, integration and evidence
- `scripts/telegram_html.py`: escaping and conservative local validation
- `scripts/examples.py`: example payloads
- `scripts/test_html.py`: offline tests
- `agents/openai.yaml`: agent metadata
- `assets/icon.svg`: skill icon

## Validate a message

```bash
printf '%s' '<b>Hello!</b>' | python3 scripts/telegram_html.py classic
```

Local validation is not a substitute for a live Telegram API test. Verify current API support and account permissions before sending messages or custom emoji. Never commit tokens or credentials.

See [SKILL.md](SKILL.md) and the [integration reference](references/integration.md) for usage details.
