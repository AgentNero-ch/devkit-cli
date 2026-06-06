"""Password generator - generate secure passwords with customizable rules."""

import secrets
import string
import math
import re

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

console = Console()

# Character sets
LOWERCASE = string.ascii_lowercase
UPPERCASE = string.ascii_uppercase
DIGITS = string.digits
SYMBOLS = "!@#$%^&*()_+-=[]{}|;:,.<>?"
AMBIGUOUS = "Il1O0"

def calculate_entropy(password):
    """Calculate password entropy in bits."""
    charset_size = 0
    if re.search(r'[a-z]', password):
        charset_size += 26
    if re.search(r'[A-Z]', password):
        charset_size += 26
    if re.search(r'[0-9]', password):
        charset_size += 10
    if re.search(r'[^a-zA-Z0-9]', password):
        charset_size += len(SYMBOLS)

    if charset_size == 0:
        return 0
    return len(password) * math.log2(charset_size)

def get_strength_label(entropy):
    """Get strength label based on entropy."""
    if entropy < 28:
        return "Very Weak", "red"
    elif entropy < 36:
        return "Weak", "yellow"
    elif entropy < 60:
        return "Fair", "blue"
    elif entropy < 80:
        return "Strong", "green"
    else:
        return "Very Strong", "bright_green"

def generate_password(length, use_upper, use_digits, use_symbols, exclude_ambiguous, exclude_chars):
    """Generate a secure password."""
    charset = LOWERCASE
    required = []

    if use_upper:
        charset += UPPERCASE
        required.append(secrets.choice(UPPERCASE))
    if use_digits:
        charset += DIGITS
        required.append(secrets.choice(DIGITS))
    if use_symbols:
        charset += SYMBOLS
        required.append(secrets.choice(SYMBOLS))

    # Remove ambiguous characters if requested
    if exclude_ambiguous:
        for c in AMBIGUOUS:
            charset = charset.replace(c, "")

    # Remove excluded characters
    for c in exclude_chars:
        charset = charset.replace(c, "")

    if not charset:
        console.print("[red]Error: No characters available after exclusions[/red]")
        return None

    # Generate password ensuring required character types are included
    while True:
        password = ''.join(secrets.choice(charset) for _ in range(length))
        # Check if all required character types are present
        if all(any(c in password for c in req_chars) for req_chars in [LOWERCASE, UPPERCASE if use_upper else "", DIGITS if use_digits else "", SYMBOLS if use_symbols else ""] if req_chars):
            # Ensure required characters are included
            if all(c in password for c in required):
                break

    return password

@click.group()
def password():
    """Generate secure passwords."""
    pass

@password.command()
@click.option("-l", "--length", default=16, help="Password length", show_default=True)
@click.option("-n", "--count", default=1, help="Number of passwords to generate", show_default=True)
@click.option("--no-upper", is_flag=True, help="Exclude uppercase letters")
@click.option("--no-digits", is_flag=True, help="Exclude digits")
@click.option("--no-symbols", is_flag=True, help="Exclude symbols")
@click.option("--exclude-ambiguous", is_flag=True, help="Exclude ambiguous characters (I, l, 1, O, 0)")
@click.option("--exclude", default="", help="Additional characters to exclude")
@click.option("--show-entropy", is_flag=True, help="Show password entropy")
def generate(length, count, no_upper, no_digits, no_symbols, exclude_ambiguous, exclude, show_entropy):
    """Generate secure random passwords."""
    if length < 1:
        console.print("[red]Error: Password length must be at least 1[/red]")
        return

    passwords = []
    for _ in range(count):
        pwd = generate_password(
            length,
            use_upper=not no_upper,
            use_digits=not no_digits,
            use_symbols=not no_symbols,
            exclude_ambiguous=exclude_ambiguous,
            exclude_chars=exclude
        )
        if pwd:
            passwords.append(pwd)

    if not passwords:
        return

    # Display passwords
    console.print(Panel("[bold]Generated Passwords[/bold]", style="blue"))

    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("#", justify="right", width=4)
    table.add_column("Password", style="bright_white")
    if show_entropy:
        table.add_column("Entropy", justify="right")
        table.add_column("Strength")

    for i, pwd in enumerate(passwords, 1):
        if show_entropy:
            entropy = calculate_entropy(pwd)
            strength, color = get_strength_label(entropy)
            table.add_row(str(i), pwd, f"{entropy:.1f} bits", f"[{color}]{strength}[/{color}]")
        else:
            table.add_row(str(i), pwd)

    console.print(table)

    # Show tips
    if count == 1 and show_entropy:
        entropy = calculate_entropy(passwords[0])
        strength, color = get_strength_label(entropy)
        console.print(f"\n[dim]Password strength: [{color}]{strength}[/{color}] ({entropy:.1f} bits of entropy)[/dim]")

@password.command()
@click.argument("pwd")
def check(pwd):
    """Check the strength of an existing password."""
    entropy = calculate_entropy(pwd)
    strength, color = get_strength_label(entropy)

    # Analyze password
    checks = {
        "Length >= 8": len(pwd) >= 8,
        "Length >= 12": len(pwd) >= 12,
        "Length >= 16": len(pwd) >= 16,
        "Has lowercase": bool(re.search(r'[a-z]', pwd)),
        "Has uppercase": bool(re.search(r'[A-Z]', pwd)),
        "Has digits": bool(re.search(r'[0-9]', pwd)),
        "Has symbols": bool(re.search(r'[^a-zA-Z0-9]', pwd)),
        "No repeated chars": not bool(re.search(r'(.)\1{2,}', pwd)),
        "No sequential chars": not bool(re.search(r'(abc|bcd|cde|def|efg|123|234|345|456|567|678|789)', pwd.lower())),
    }

    console.print(Panel(f"[bold]Password Analysis[/bold]", style="blue"))
    console.print(f"Password: [dim]{'*' * len(pwd)}[/dim] (length: {len(pwd)})")
    console.print(f"Entropy: [cyan]{entropy:.1f} bits[/cyan]")
    console.print(f"Strength: [{color}]{strength}[/{color}]\n")

    table = Table(title="Security Checks")
    table.add_column("Check", style="cyan")
    table.add_column("Status", justify="center")

    for check_name, passed in checks.items():
        status = "[green]PASS[/green]" if passed else "[red]FAIL[/red]"
        table.add_row(check_name, status)

    console.print(table)

    # Recommendations
    failed = [name for name, passed in checks.items() if not passed]
    if failed:
        console.print("\n[yellow]Recommendations:[/yellow]")
        for name in failed:
            if "Length" in name:
                console.print(f"  - Make your password longer ({name.split('>= ')[1]}+ characters)")
            elif "lowercase" in name:
                console.print("  - Add lowercase letters")
            elif "uppercase" in name:
                console.print("  - Add uppercase letters")
            elif "digits" in name:
                console.print("  - Add numbers")
            elif "symbols" in name:
                console.print("  - Add special characters (!@#$%^&*)")
