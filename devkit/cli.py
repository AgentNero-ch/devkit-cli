"""Main CLI entry point for DevKit."""

import click
from rich.console import Console

console = Console()

@click.group()
@click.version_option(version="1.0.0", prog_name="devkit")
def main():
    """DevKit - Developer productivity toolkit.

    A collection of useful tools for developers:
    \b
      organize   - Organize files by type, date, or size
      password   - Generate secure passwords
      expense    - Track expenses with categories
      convert    - Convert between JSON, YAML, TOML, CSV
      snippet    - Manage code snippets
    """
    pass

# Import and register commands
from devkit.organizer import organize
from devkit.password import password
from devkit.expense import expense
from devkit.converter import convert
from devkit.snippets import snippet

main.add_command(organize)
main.add_command(password)
main.add_command(expense)
main.add_command(convert)
main.add_command(snippet)

if __name__ == "__main__":
    main()
