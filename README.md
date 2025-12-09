# Bitonic Auto-Invest CLI

CLI to automate Bitonic Auto-Invest payments via Bunq. The Bunq API key is requested at runtime for every action and is never written to disk; only the Bitonic payment description is stored locally.

## Requirements

- Python 3.14 (see `.python-version`)
- Bunq account with an active API key
- Bitonic Auto-Invest plan (to obtain the payment description)

## Installation

1. Install uv (if you don't have it):
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```
2. Create a virtual environment (uses Python 3.14 from `.python-version`):
   ```bash
   uv venv .venv
   ```
3. Activate it (or skip activation and run commands via `uv run ...`):
   ```bash
   source .venv/bin/activate
   ```
4. Install dependencies from `pyproject.toml` and `uv.lock`:
   ```bash
   uv sync
   ```

## Configuration (one-time)

`setup` only saves your Bitonic payment description to `bitonic_cli_config.json`. The Bunq API key is not stored; you will be prompted for it each time you run a command.
You will need to setup an [Auto-Invest plan](https://bitonic.nl/en/news/282/bitonic-savings-formerly-bits-is-now-available-in-the-app-automated-saving-in-bitcoin-is-now-even-easier) in Bitonic first. This is the description that will be used to identify the payment. So, all the payments sent to Bitonic with this particular description will be automatically bought into Bitcoin.

Run:

```bash
uv run python main.py setup
```

Follow the prompts:

- Enter the Bitonic payment description shown in your Bitonic Savings plan (e.g., `Savings MyPlan`).
- Read the reminder that your Bunq API key stays in memory only.

## Usage

Buy Bitcoin via Bitonic:

```bash
uv run python main.py buy 50
```

- You will be asked for your Bunq API key at runtime.
- Review the confirmation panel; add `--force` to skip confirmation.

Check balance:

```bash
uv run python main.py balance
```

- You will be asked for your Bunq API key at runtime.

## Security Notes

- The Bunq API key and session are kept in memory only; nothing sensitive is written to disk.
- `bitonic_cli_config.json` stores only the Bitonic payment description.

## Environment

The CLI currently uses the Bunq PRODUCTION environment (`API_ENVIRONMENT = ApiEnvironmentType.PRODUCTION`). If you need to test safely, change this constant in `main.py` to `ApiEnvironmentType.SANDBOX`.
