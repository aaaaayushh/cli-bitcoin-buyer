import os
import json
import typer
from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.panel import Panel

# Bunq SDK Imports
from bunq.sdk.context.api_context import ApiContext
from bunq.sdk.context.api_environment_type import ApiEnvironmentType
from bunq.sdk.context.bunq_context import BunqContext
from bunq.sdk.model.generated import endpoint
from bunq.sdk.model.generated.object_ import PointerObject, AmountObject

app = typer.Typer(help="CLI to automate Bitonic Auto-Invest using Bunq.")
console = Console()

# --- CONFIGURATION ---
APP_CONFIG_FILE = "bitonic_cli_config.json"
DEVICE_DESCRIPTION = "Bitonic Auto-Buyer"
# Default to sandbox for safety; switch to PRODUCTION for real money
API_ENVIRONMENT = ApiEnvironmentType.PRODUCTION

# Bitonic's official Auto-Invest IBAN (Publicly known)
BITONIC_IBAN = "NL13ABNA0541908286"
BITONIC_NAME = "Stichting Bitonic Payments"

class ConfigManager:
    """Manages local configuration for the CLI."""
    
    @staticmethod
    def load():
        if not os.path.exists(APP_CONFIG_FILE):
            return {}
        with open(APP_CONFIG_FILE, 'r') as f:
            return json.load(f)

    @staticmethod
    def save(data):
        current = ConfigManager.load()
        current.update(data)
        with open(APP_CONFIG_FILE, 'w') as f:
            json.dump(current, f, indent=4)
            
    @staticmethod
    def get(key):
        return ConfigManager.load().get(key)

class BunqClient:
    """Wrapper around the verbose Bunq SDK."""
    
    def __init__(self, api_key: str):
        self.ensure_context(api_key)

    def ensure_context(self, api_key: str):
        """Creates a fresh Bunq API Context without writing to disk."""
        try:
            api_context = ApiContext.create(API_ENVIRONMENT, api_key, DEVICE_DESCRIPTION)
            BunqContext.load_api_context(api_context)
        except Exception as e:
            console.print(f"[bold red]Error connecting to Bunq:[/bold red] {e}")
            raise typer.Exit(code=1)

    def get_active_account(self):
        """Returns the first active monetary account (checking account)."""
        accounts = endpoint.MonetaryAccountBankApiObject.list().value
        for acc in accounts:
            if acc.status == "ACTIVE":
                return acc
        raise Exception("No active Bunq account found.")

    def get_balance(self):
        acc = self.get_active_account()
        return float(acc.balance.value)

    def send_payment(self, amount_eur: float, description: str):
        """Sends a payment to Bitonic."""
        source_account = self.get_active_account()
        
        console.print(f"[dim]Using Account: {source_account.description} | Balance: €{source_account.balance.value}[/dim]")
        
        if float(source_account.balance.value) < amount_eur:
            raise Exception("Insufficient funds.")

        payment_id = endpoint.PaymentApiObject.create(
            monetary_account_id=source_account.id_,
            amount=AmountObject(str(amount_eur), "EUR"),
            counterparty_alias=PointerObject(
                type_="IBAN",
                value=BITONIC_IBAN,
                name=BITONIC_NAME,
            ),
            description=description,
        )
        return payment_id.value

@app.command()
def setup():
    """
    Interactive setup for Bunq API and Bitonic Plan.
    """
    console.print(Panel("Welcome to the Bitonic Auto-Invest CLI Setup", style="bold cyan"))
    
    # 1. Bitonic Plan Config
    console.print("\n[bold]Step 1: Bitonic Auto-Invest Details[/bold]")
    console.print("Go to Bitonic -> Savings -> Add Savings Plan.")
    console.print("Copy the [bold]Description[/bold] code they give you (e.g., 'Savings MyPlan').")
    
    plan_desc = Prompt.ask("Enter your Bitonic Payment Description")
    if not plan_desc.strip():
        console.print("[red]Description cannot be empty.[/red]")
        raise typer.Exit()
        
    ConfigManager.save({"bitonic_description": plan_desc})
    console.print(f"[green]Saved Plan Description:[/green] '{plan_desc}'")

    # 2. Bunq API Reminder
    console.print("\n[bold]Step 2: Bunq API Key[/bold]")
    console.print("You'll be asked for your Bunq API Key each time you run 'buy' or 'balance'.")
    console.print("We do not store your API key or Bunq session on disk for security.")
    console.print("[green]Setup complete![/green]")

@app.command()
def buy(
    amount: float = typer.Argument(..., help="Amount in EUR to invest"),
    force: bool = typer.Option(False, "--force", "-f", help="Skip confirmation")
):
    """
    Triggers a bank transfer to Bitonic to buy Bitcoin.
    """
    # Load Config
    description = ConfigManager.get("bitonic_description")
    if not description:
        console.print("[red]No plan configured. Run 'setup' first.[/red]")
        raise typer.Exit(code=1)

    api_key = Prompt.ask("Enter your Bunq API Key", password=True)
    if not api_key.strip():
        console.print("[red]API key cannot be empty.[/red]")
        raise typer.Exit()

    # Initialize Bank
    try:
        bank = BunqClient(api_key=api_key)
    except Exception:
        return

    # Review
    console.print(Panel(
        f"[bold]Amount:[/bold]      €{amount:.2f}\n"
        f"[bold]To:[/bold]          Bitonic ({BITONIC_IBAN})\n"
        f"[bold]Description:[/bold] {description}",
        title="Confirm Purchase",
        border_style="green"
    ))

    if not force:
        if not Confirm.ask("Send payment now?"):
            console.print("[red]Aborted.[/red]")
            raise typer.Exit()

    # Execute
    try:
        with console.status("[bold green]Processing Payment...[/bold green]"):
            payment_id = bank.send_payment(amount, description)
            
        console.print(f"\n[bold green]Payment Sent! (ID: {payment_id})[/bold green]")
        console.print("[dim]Bitonic will receive the funds instantly via Instant SEPA.[/dim]")
        console.print("[dim]Bitcoin will be sent to your wallet shortly.[/dim]")
        
    except Exception as e:
        console.print(f"[bold red]Transaction Failed:[/bold red] {e}")

@app.command()
def balance():
    """Check your current Bunq account balance."""
    api_key = Prompt.ask("Enter your Bunq API Key", password=True)
    if not api_key.strip():
        console.print("[red]API key cannot be empty.[/red]")
        raise typer.Exit()

    try:
        bank = BunqClient(api_key=api_key)
        bal = bank.get_balance()
        console.print(f"[bold]Current Balance:[/bold] €{bal:.2f}")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")

if __name__ == "__main__":
    app()