import argparse
import sys
import logging
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, FloatPrompt, Confirm
from rich import print as rprint
from bot.logging_config import setup_logging
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)
from bot.orders import OrderService

console = Console()


def interactive_mode():
    """BONUS 2: Enhanced interactive CLI with prompts and menus."""
    console.print(Panel.fit(
        "[bold cyan]Binance Futures Testnet Trading Bot[/bold cyan]\n"
        "[dim]Interactive Order Placement[/dim]",
        border_style="cyan"
    ))

    # Symbol
    while True:
        symbol = Prompt.ask("[cyan]Trading Symbol[/cyan]", default="BTCUSDT").upper()
        try:
            symbol = validate_symbol(symbol)
            break
        except ValueError as e:
            console.print(f"[red]✗ {e}[/red]")

    # Side
    while True:
        console.print("\n[cyan]Select Side:[/cyan]")
        console.print("  [bold]1.[/bold] BUY")
        console.print("  [bold]2.[/bold] SELL")
        choice = Prompt.ask("Enter choice", choices=["1", "2"], default="1")
        side = "BUY" if choice == "1" else "SELL"
        break

    # Order Type
    while True:
        console.print("\n[cyan]Select Order Type:[/cyan]")
        console.print("  [bold]1.[/bold] MARKET")
        console.print("  [bold]2.[/bold] LIMIT")
        console.print("  [bold]3.[/bold] STOP_LIMIT")
        choice = Prompt.ask("Enter choice", choices=["1", "2", "3"], default="1")
        order_type = {"1": "MARKET", "2": "LIMIT", "3": "STOP_LIMIT"}[choice]
        break

    # Quantity
    while True:
        try:
            quantity = FloatPrompt.ask("\n[cyan]Quantity[/cyan]")
            quantity = validate_quantity(quantity)
            break
        except ValueError as e:
            console.print(f"[red]✗ {e}[/red]")

    # Price
    price = None
    stop_price = None
    if order_type in ["LIMIT", "STOP_LIMIT"]:
        while True:
            try:
                price = FloatPrompt.ask("[cyan]Limit Price[/cyan]")
                price = validate_price(price, order_type)
                break
            except ValueError as e:
                console.print(f"[red]✗ {e}[/red]")

    if order_type == "STOP_LIMIT":
        while True:
            try:
                stop_price = FloatPrompt.ask("[cyan]Stop Trigger Price[/cyan]")
                stop_price = validate_stop_price(stop_price, order_type)
                break
            except ValueError as e:
                console.print(f"[red]✗ {e}[/red]")

    return symbol, side, order_type, quantity, price, stop_price


def print_order_summary(symbol, side, order_type, quantity, price, stop_price):
    console.rule("[bold yellow]Order Request Summary")
    table = Table(show_header=False, box=None)
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="white")
    table.add_row("Symbol", symbol)
    table.add_row("Side", f"[green]{side}[/green]" if side == "BUY" else f"[red]{side}[/red]")
    table.add_row("Order Type", order_type)
    table.add_row("Quantity", str(quantity))
    if price:
        table.add_row("Limit Price", str(price))
    if stop_price:
        table.add_row("Stop Trigger Price", str(stop_price))
    console.print(table)


def print_order_response(response):
    console.rule("[bold green]Order Response")
    table = Table(show_header=False, box=None)
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="white")
    for key, value in response.items():
        if key in ["orderId", "clientOrderId", "symbol", "status",
                   "executedQty", "cumQty", "avgPrice", "origQty",
                   "price", "stopPrice", "type", "side"]:
            display_key = key.replace("_", " ").title()
            table.add_row(display_key, str(value))
    console.print(table)

    status = response.get("status")
    if status in ["NEW", "FILLED", "PARTIALLY_FILLED"]:
        console.print(f"\n[bold green]✓ Order placed successfully! Status: {status}[/bold green]")
    else:
        console.print(f"\n[yellow]⚠ Order status: {status}[/yellow]")


def main():
    setup_logging()
    logger = logging.getLogger(__name__)

    parser = argparse.ArgumentParser(
        description="Place orders on Binance Futures Testnet",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Interactive mode (no args):
  python cli.py

  # Non-interactive:
  python cli.py --symbol BTCUSDT --side BUY --order-type MARKET --quantity 0.001
  python cli.py --symbol BTCUSDT --side SELL --order-type LIMIT --quantity 0.001 --price 60000
  python cli.py --symbol BTCUSDT --side BUY --order-type STOP_LIMIT --quantity 0.001 --price 58000 --stop-price 58500
        """
    )
    parser.add_argument("--symbol", help="Trading pair, e.g., BTCUSDT")
    parser.add_argument("--side", choices=["BUY", "SELL"], help="BUY or SELL")
    parser.add_argument("--order-type", choices=["MARKET", "LIMIT", "STOP_LIMIT"], help="Order type")
    parser.add_argument("--quantity", type=float, help="Order quantity")
    parser.add_argument("--price", type=float, help="Limit price (required for LIMIT and STOP_LIMIT)")
    parser.add_argument("--stop-price", type=float, help="Stop trigger price (required for STOP_LIMIT)")
    parser.add_argument("--interactive", "-i", action="store_true", help="Force interactive mode")

    args = parser.parse_args()

    # Determine mode: interactive if no args provided OR --interactive flag used
    is_interactive = args.interactive or not any([
        args.symbol, args.side, args.order_type, args.quantity
    ])

    if is_interactive:
        # BONUS 2: Interactive mode
        try:
            symbol, side, order_type, quantity, price, stop_price = interactive_mode()
        except KeyboardInterrupt:
            console.print("\n[yellow]Cancelled.[/yellow]")
            sys.exit(0)
    else:
        # Non-interactive: validate all required args are provided
        missing = []
        if not args.symbol: missing.append("--symbol")
        if not args.side: missing.append("--side")
        if not args.order_type: missing.append("--order-type")
        if args.quantity is None: missing.append("--quantity")
        if missing:
            console.print(f"[red]Missing required arguments: {', '.join(missing)}[/red]")
            console.print("[dim]Run without arguments for interactive mode.[/dim]")
            sys.exit(1)

        try:
            symbol = validate_symbol(args.symbol)
            side = validate_side(args.side)
            order_type = validate_order_type(args.order_type)
            quantity = validate_quantity(args.quantity)
            price = validate_price(args.price, order_type)
            stop_price = validate_stop_price(args.stop_price, order_type)
        except ValueError as e:
            console.print(f"[red]✗ Validation error: {e}[/red]")
            sys.exit(1)

    # Confirm order in interactive mode
    print_order_summary(symbol, side, order_type, quantity, price, stop_price)

    if is_interactive:
        if not Confirm.ask("\n[yellow]Confirm and place this order?[/yellow]", default=False):
            console.print("[yellow]Order cancelled.[/yellow]")
            sys.exit(0)

    # Place order
    try:
        service = OrderService()
        if order_type == "MARKET":
            response = service.create_market_order(symbol, side, quantity)
        elif order_type == "LIMIT":
            response = service.create_limit_order(symbol, side, quantity, price)
        elif order_type == "STOP_LIMIT":
            response = service.create_stop_limit_order(symbol, side, quantity, price, stop_price)

        print_order_response(response)

    except Exception as e:
        logger.exception("Failed to place order")
        console.print(f"\n[red]✗ Error placing order: {e}[/red]")
        sys.exit(1)


if __name__ == "__main__":
    main()