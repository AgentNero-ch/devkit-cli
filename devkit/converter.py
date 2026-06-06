"""Converter - convert between JSON, YAML, TOML, and CSV formats."""

import json
import csv
import io
from pathlib import Path

import click
from rich.console import Console
from rich.syntax import Syntax

console = Console()

def detect_format(file_path):
    """Detect file format from extension."""
    ext = Path(file_path).suffix.lower()
    format_map = {
        ".json": "json",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".toml": "toml",
        ".csv": "csv",
    }
    return format_map.get(ext)

def read_file(file_path, format_type=None):
    """Read and parse file based on format."""
    if not format_type:
        format_type = detect_format(file_path)
        if not format_type:
            console.print(f"[red]Error: Cannot detect format for {file_path}[/red]")
            return None, None

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    try:
        if format_type == "json":
            data = json.loads(content)
        elif format_type == "yaml":
            import yaml
            data = yaml.safe_load(content)
        elif format_type == "toml":
            try:
                import tomllib
            except ImportError:
                try:
                    import tomli as tomllib
                except ImportError:
                    console.print("[red]Error: TOML support requires Python 3.11+ or 'pip install tomli'[/red]")
                    return None, None
            data = tomllib.loads(content)
        elif format_type == "csv":
            reader = csv.DictReader(io.StringIO(content))
            data = list(reader)
        else:
            console.print(f"[red]Error: Unsupported format: {format_type}[/red]")
            return None, None
    except Exception as e:
        console.print(f"[red]Error parsing {format_type}: {e}[/red]")
        return None, None

    return data, format_type

def write_file(data, file_path, format_type):
    """Write data to file in specified format."""
    content = None

    if format_type == "json":
        content = json.dumps(data, indent=2, ensure_ascii=False)
    elif format_type == "yaml":
        import yaml
        content = yaml.dump(data, default_flow_style=False, allow_unicode=True)
    elif format_type == "toml":
        try:
            import tomli_w
            content = tomli_w.dumps(data)
        except ImportError:
            console.print("[red]Error: TOML write requires 'pip install tomli_w'[/red]")
            return False
    elif format_type == "csv":
        if isinstance(data, list) and data:
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
            content = output.getvalue()
        else:
            console.print("[red]Error: CSV requires a list of objects[/red]")
            return False
    else:
        console.print(f"[red]Error: Unsupported format: {format_type}[/red]")
        return False

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    return True

@click.group()
def convert():
    """Convert between JSON, YAML, TOML, and CSV formats."""
    pass

@convert.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.argument("output_file", type=click.Path())
@click.option("-f", "--from", "from_format", type=click.Choice(["json", "yaml", "toml", "csv"]), help="Source format (auto-detected from extension)")
@click.option("-t", "--to", "to_format", type=click.Choice(["json", "yaml", "toml", "csv"]), help="Target format (auto-detected from extension)")
def file(input_file, output_file, from_format, to_format):
    """Convert a file from one format to another.

    Examples:
        devkit convert file config.yaml config.json
        devkit convert file data.json data.csv
        devkit convert file --from json --to yaml input.txt output.txt
    """
    # Read input
    data, detected_format = read_file(input_file, from_format)
    if data is None:
        return

    # Determine output format
    if not to_format:
        to_format = detect_format(output_file)
        if not to_format:
            console.print("[red]Error: Cannot detect output format. Use --to flag.[/red]")
            return

    # Write output
    if write_file(data, output_file, to_format):
        console.print(f"[green]Done! Converted {input_file} ({detected_format}) -> {output_file} ({to_format})[/green]")

@convert.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.option("-f", "--format", "format_type", type=click.Choice(["json", "yaml", "toml", "csv"]), help="File format (auto-detected)")
def preview(input_file, format_type):
    """Preview a file with syntax highlighting."""
    data, detected_format = read_file(input_file, format_type)
    if data is None:
        return

    # Convert to JSON for display
    content = json.dumps(data, indent=2, ensure_ascii=False)

    # Display with syntax highlighting
    syntax = Syntax(content, "json", theme="monokai", line_numbers=True)
    console.print(Panel(syntax, title=f"[bold]{input_file}[/bold] ({detected_format})", border_style="blue"))

@convert.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.option("-f", "--format", "format_type", type=click.Choice(["json", "yaml", "toml", "csv"]), help="File format (auto-detected)")
def validate(input_file, format_type):
    """Validate a file for correct syntax."""
    data, detected_format = read_file(input_file, format_type)

    if data is not None:
        console.print(f"[green]Done! {input_file} is valid {detected_format}[/green]")

        # Show basic info
        if isinstance(data, dict):
            console.print(f"  Type: Object with {len(data)} keys")
            console.print(f"  Keys: {', '.join(list(data.keys())[:5])}{'...' if len(data) > 5 else ''}")
        elif isinstance(data, list):
            console.print(f"  Type: Array with {len(data)} items")
            if data and isinstance(data[0], dict):
                console.print(f"  Item keys: {', '.join(list(data[0].keys())[:5])}{'...' if len(data[0]) > 5 else ''}")
    else:
        console.print(f"[red]FAIL {input_file} is invalid {detected_format or 'format'}[/red]")

@convert.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.option("-f", "--format", "format_type", type=click.Choice(["json", "yaml", "toml", "csv"]), help="File format (auto-detected)")
def info(input_file, format_type):
    """Show information about a data file."""
    data, detected_format = read_file(input_file, format_type)
    if data is None:
        return

    console.print(Panel(f"[bold]{input_file}[/bold]", style="blue"))
    console.print(f"Format: [cyan]{detected_format}[/cyan]")

    if isinstance(data, dict):
        console.print(f"Type: [cyan]Object[/cyan]")
        console.print(f"Keys: [cyan]{len(data)}[/cyan]")
        console.print("\n[bold]Key Types:[/bold]")
        for key, value in list(data.items())[:10]:
            console.print(f"  {key}: [dim]{type(value).__name__}[/dim]")
    elif isinstance(data, list):
        console.print(f"Type: [cyan]Array[/cyan]")
        console.print(f"Items: [cyan]{len(data)}[/cyan]")
        if data:
            console.print(f"First item type: [dim]{type(data[0]).__name__}[/dim]")
            if isinstance(data[0], dict):
                console.print(f"Item keys: [cyan]{', '.join(data[0].keys())}[/cyan]")
    else:
        console.print(f"Type: [cyan]{type(data).__name__}[/cyan]")
