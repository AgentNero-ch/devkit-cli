"""Code snippet manager - save, search, and manage code snippets."""

import json
import os
from datetime import datetime
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax
from rich.text import Text

console = Console()

# Data file
DATA_DIR = Path.home() / ".devkit"
SNIPPETS_FILE = DATA_DIR / "snippets.json"

def ensure_data_dir():
    """Create data directory if it doesn't exist."""
    DATA_DIR.mkdir(exist_ok=True)

def load_snippets():
    """Load snippets from JSON file."""
    ensure_data_dir()
    if SNIPPETS_FILE.exists():
        with open(SNIPPETS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_snippets(snippets):
    """Save snippets to JSON file."""
    ensure_data_dir()
    with open(SNIPPETS_FILE, 'w', encoding='utf-8') as f:
        json.dump(snippets, f, indent=2, ensure_ascii=False)

def get_language_from_ext(filename):
    """Get language from file extension."""
    ext_map = {
        ".py": "python", ".js": "javascript", ".ts": "typescript",
        ".java": "java", ".cpp": "cpp", ".c": "c", ".h": "c",
        ".cs": "csharp", ".go": "go", ".rs": "rust", ".rb": "ruby",
        ".php": "php", ".swift": "swift", ".kt": "kotlin",
        ".html": "html", ".css": "css", ".scss": "scss",
        ".json": "json", ".yaml": "yaml", ".yml": "yaml",
        ".xml": "xml", ".sql": "sql", ".sh": "bash", ".bash": "bash",
        ".ps1": "powershell", ".bat": "batch", ".md": "markdown",
        ".r": "r", ".scala": "scala", ".lua": "lua", ".perl": "perl",
    }
    ext = Path(filename).suffix.lower()
    return ext_map.get(ext, "text")

@click.group()
def snippet():
    """Manage code snippets."""
    pass

@snippet.command()
@click.argument("title")
@click.option("-c", "--code", help="Code snippet (or use stdin)")
@click.option("-f", "--file", type=click.Path(exists=True), help="Read code from file")
@click.option("-l", "--lang", help="Programming language (auto-detected from file)")
@click.option("-t", "--tags", help="Comma-separated tags")
@click.option("-d", "--description", default="", help="Snippet description")
def add(title, code, file, lang, tags, description):
    """Add a new code snippet.

    Examples:
        devkit snippet add "Quick Sort" -c "def quicksort(arr): ..."
        devkit snippet add "React Hook" -f useAuth.ts -t "react,hooks"
        echo "console.log('hello')" | devkit snippet add "Hello World" -c -
    """
    # Get code content
    if file:
        with open(file, 'r', encoding='utf-8') as f:
            code = f.read()
        if not lang:
            lang = get_language_from_ext(file)
    elif code == "-":
        # Read from stdin
        import sys
        code = sys.stdin.read()
    elif not code:
        console.print("[red]Error: Provide code with -c or -f flag[/red]")
        return

    if not lang:
        lang = "text"

    snippets = load_snippets()

    snippet_entry = {
        "id": len(snippets) + 1,
        "title": title,
        "code": code,
        "language": lang,
        "tags": [t.strip() for t in tags.split(",")] if tags else [],
        "description": description,
        "created": datetime.now().isoformat(),
        "usage_count": 0,
    }

    snippets.append(snippet_entry)
    save_snippets(snippets)

    console.print(f"[green]Done! Added snippet:[/green] {title}")
    console.print(f"  Language: {lang}")
    if tags:
        console.print(f"  Tags: {tags}")

@snippet.command()
@click.option("-t", "--tag", help="Filter by tag")
@click.option("-l", "--lang", help="Filter by language")
@click.option("-n", "--limit", default=20, help="Max snippets to show", show_default=True)
def list(tag, lang, limit):
    """List saved snippets."""
    snippets = load_snippets()

    if not snippets:
        console.print("[yellow]No snippets saved yet. Use 'devkit snippet add' to add one.[/yellow]")
        return

    # Apply filters
    filtered = snippets
    if tag:
        filtered = [s for s in filtered if tag.lower() in [t.lower() for t in s.get("tags", [])]]
    if lang:
        filtered = [s for s in filtered if s.get("language", "").lower() == lang.lower()]

    if not filtered:
        console.print("[yellow]No snippets match the filters.[/yellow]")
        return

    # Show table
    table = Table(title="Code Snippets")
    table.add_column("ID", justify="right", width=4)
    table.add_column("Title", style="cyan")
    table.add_column("Language", style="dim")
    table.add_column("Tags", style="yellow")
    table.add_column("Created")

    for s in filtered[:limit]:
        created = datetime.fromisoformat(s["created"]).strftime("%Y-%m-%d")
        tags_str = ", ".join(s.get("tags", []))
        table.add_row(
            str(s["id"]),
            s["title"],
            s.get("language", "text"),
            tags_str,
            created
        )

    console.print(table)
    console.print(f"\n[dim]Showing {min(limit, len(filtered))} of {len(filtered)} snippets[/dim]")

@snippet.command()
@click.argument("snippet_id", type=int)
def show(snippet_id):
    """Show a snippet with syntax highlighting."""
    snippets = load_snippets()

    # Find snippet
    snippet_data = None
    for s in snippets:
        if s["id"] == snippet_id:
            snippet_data = s
            break

    if not snippet_data:
        console.print(f"[red]Error: Snippet with ID {snippet_id} not found[/red]")
        return

    # Update usage count
    snippet_data["usage_count"] = snippet_data.get("usage_count", 0) + 1
    save_snippets(snippets)

    # Display snippet
    console.print(Panel(f"[bold]{snippet_data['title']}[/bold]", style="blue"))
    if snippet_data.get("description"):
        console.print(f"[dim]{snippet_data['description']}[/dim]\n")

    # Syntax highlighted code
    lang = snippet_data.get("language", "text")
    syntax = Syntax(snippet_data["code"], lang, theme="monokai", line_numbers=True)
    console.print(syntax)

    # Metadata
    console.print(f"\n[dim]Language: {lang}[/dim]")
    if snippet_data.get("tags"):
        console.print(f"[dim]Tags: {', '.join(snippet_data['tags'])}[/dim]")
    console.print(f"[dim]Used: {snippet_data['usage_count']} times[/dim]")

@snippet.command()
@click.argument("query")
@click.option("-c", "--code", is_flag=True, help="Search in code content too")
def search(query, code):
    """Search snippets by title, tags, or content.

    Examples:
        devkit snippet search "sort"
        devkit snippet search "react" --code
    """
    snippets = load_snippets()
    query_lower = query.lower()

    results = []
    for s in snippets:
        # Search in title, tags, description
        if (query_lower in s["title"].lower() or
            query_lower in s.get("description", "").lower() or
            any(query_lower in t.lower() for t in s.get("tags", []))):
            results.append(s)
        elif code and query_lower in s.get("code", "").lower():
            results.append(s)

    if not results:
        console.print(f"[yellow]No snippets found matching '{query}'[/yellow]")
        return

    console.print(f"[bold]Found {len(results)} snippet(s):[/bold]\n")

    for s in results:
        tags = ", ".join(s.get("tags", []))
        console.print(f"[cyan]#{s['id']}[/cyan] {s['title']}")
        if tags:
            console.print(f"  Tags: [yellow]{tags}[/yellow]")
        if s.get("description"):
            console.print(f"  [dim]{s['description']}[/dim]")
        # Show first 3 lines of code
        code_lines = s["code"].split("\n")[:3]
        for line in code_lines:
            console.print(f"  [dim]{line}[/dim]")
        if len(s["code"].split("\n")) > 3:
            console.print("  [dim]...[/dim]")
        console.print()

@snippet.command()
@click.argument("snippet_id", type=int)
def copy(snippet_id):
    """Copy snippet code to clipboard."""
    snippets = load_snippets()

    snippet_data = None
    for s in snippets:
        if s["id"] == snippet_id:
            snippet_data = s
            break

    if not snippet_data:
        console.print(f"[red]Error: Snippet with ID {snippet_id} not found[/red]")
        return

    # Try to copy to clipboard
    try:
        import subprocess
        code = snippet_data["code"]

        # Try different clipboard methods
        if os.name == 'nt':  # Windows
            process = subprocess.Popen(['clip'], stdin=subprocess.PIPE)
            process.communicate(code.encode('utf-16-le'))
        elif os.name == 'posix':
            # Try xclip first, then pbcopy
            try:
                process = subprocess.Popen(['xclip', '-selection', 'clipboard'], stdin=subprocess.PIPE)
                process.communicate(code.encode())
            except FileNotFoundError:
                process = subprocess.Popen(['pbcopy'], stdin=subprocess.PIPE)
                process.communicate(code.encode())

        # Update usage count
        snippet_data["usage_count"] = snippet_data.get("usage_count", 0) + 1
        save_snippets(snippets)

        console.print(f"[green]Done! Copied '{snippet_data['title']}' to clipboard[/green]")
    except Exception as e:
        console.print(f"[red]Error copying to clipboard: {e}[/red]")
        console.print("[yellow]Try 'devkit snippet show {snippet_id}' to view the code[/yellow]")

@snippet.command()
@click.argument("snippet_id", type=int)
def delete(snippet_id):
    """Delete a snippet."""
    snippets = load_snippets()

    snippet_data = None
    for s in snippets:
        if s["id"] == snippet_id:
            snippet_data = s
            break

    if not snippet_data:
        console.print(f"[red]Error: Snippet with ID {snippet_id} not found[/red]")
        return

    console.print(f"Snippet: [cyan]{snippet_data['title']}[/cyan]")
    if click.confirm("Delete this snippet?"):
        snippets.remove(snippet_data)
        save_snippets(snippets)
        console.print(f"[green]Done! Deleted snippet {snippet_id}[/green]")

@snippet.command()
def languages():
    """List all languages used in saved snippets."""
    snippets = load_snippets()

    if not snippets:
        console.print("[yellow]No snippets saved yet.[/yellow]")
        return

    # Count by language
    lang_count = {}
    for s in snippets:
        lang = s.get("language", "text")
        lang_count[lang] = lang_count.get(lang, 0) + 1

    table = Table(title="Languages Used")
    table.add_column("Language", style="cyan")
    table.add_column("Snippets", justify="right")

    for lang, count in sorted(lang_count.items(), key=lambda x: x[1], reverse=True):
        table.add_row(lang, str(count))

    console.print(table)

@snippet.command()
def tags():
    """List all tags used in saved snippets."""
    snippets = load_snippets()

    if not snippets:
        console.print("[yellow]No snippets saved yet.[/yellow]")
        return

    # Count by tag
    tag_count = {}
    for s in snippets:
        for tag in s.get("tags", []):
            tag_count[tag] = tag_count.get(tag, 0) + 1

    if not tag_count:
        console.print("[yellow]No tags found.[/yellow]")
        return

    table = Table(title="Tags Used")
    table.add_column("Tag", style="yellow")
    table.add_column("Snippets", justify="right")

    for tag, count in sorted(tag_count.items(), key=lambda x: x[1], reverse=True):
        table.add_row(tag, str(count))

    console.print(table)
