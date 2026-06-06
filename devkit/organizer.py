"""File organizer - organize files by type, date, or size."""

import os
import shutil
from datetime import datetime
from pathlib import Path
from collections import defaultdict

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

# File type categories
FILE_CATEGORIES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".ico", ".tiff"],
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".xls", ".xlsx", ".ppt", ".pptx", ".csv"],
    "Videos": [".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm", ".m4v"],
    "Audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"],
    "Code": [".py", ".js", ".ts", ".java", ".cpp", ".c", ".h", ".css", ".html", ".json", ".xml", ".yaml", ".yml", ".toml", ".md", ".sh", ".bat"],
    "Executables": [".exe", ".msi", ".dmg", ".app", ".deb", ".rpm"],
}

def get_category(ext):
    """Get category for file extension."""
    ext = ext.lower()
    for category, extensions in FILE_CATEGORIES.items():
        if ext in extensions:
            return category
    return "Other"

def get_files_info(directory):
    """Get information about all files in directory."""
    files = []
    for item in Path(directory).iterdir():
        if item.is_file():
            stat = item.stat()
            files.append({
                "name": item.name,
                "path": str(item),
                "ext": item.suffix.lower(),
                "size": stat.st_size,
                "modified": datetime.fromtimestamp(stat.st_mtime),
                "category": get_category(item.suffix),
            })
    return files

def format_size(size):
    """Format file size to human readable."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"

@click.group()
def organize():
    """Organize files by type, date, or size."""
    pass

@organize.command()
@click.argument("directory", type=click.Path(exists=True), default=".")
@click.option("--move", is_flag=True, help="Move files instead of copying")
def by_type(directory, move):
    """Organize files by their type (Images, Documents, etc.)."""
    files = get_files_info(directory)

    if not files:
        console.print("[yellow]No files found in the directory.[/yellow]")
        return

    # Group by category
    categories = defaultdict(list)
    for f in files:
        categories[f["category"]].append(f)

    # Show preview
    table = Table(title="Organization Preview")
    table.add_column("Category", style="cyan")
    table.add_column("Count", justify="right")
    table.add_column("Files", style="dim")

    for cat, cat_files in sorted(categories.items()):
        file_names = ", ".join(f["name"] for f in cat_files[:3])
        if len(cat_files) > 3:
            file_names += f" (+{len(cat_files) - 3} more)"
        table.add_row(cat, str(len(cat_files)), file_names)

    console.print(table)

    if not click.confirm(f"\n{'Move' if move else 'Copy'} files to categorized folders?"):
        return

    # Create folders and move/copy files
    action = shutil.move if move else shutil.copy2
    for cat, cat_files in categories.items():
        cat_dir = Path(directory) / cat
        cat_dir.mkdir(exist_ok=True)

        for f in cat_files:
            src = Path(f["path"])
            dst = cat_dir / f["name"]
            if dst.exists():
                dst = cat_dir / f"{src.stem}_{datetime.now().strftime('%Y%m%d%H%M%S')}{src.suffix}"
            action(str(src), str(dst))

    console.print(f"[green]Done! Organized {len(files)} files into {len(categories)} categories[/green]")

@organize.command()
@click.argument("directory", type=click.Path(exists=True), default=".")
@click.option("--move", is_flag=True, help="Move files instead of copying")
def by_date(directory, move):
    """Organize files by modification date (YYYY/MM structure)."""
    files = get_files_info(directory)

    if not files:
        console.print("[yellow]No files found in the directory.[/yellow]")
        return

    # Group by year/month
    dates = defaultdict(list)
    for f in files:
        key = f["modified"].strftime("%Y/%m")
        dates[key].append(f)

    # Show preview
    table = Table(title="Organization Preview")
    table.add_column("Date", style="cyan")
    table.add_column("Count", justify="right")

    for date, date_files in sorted(dates.items()):
        table.add_row(date, str(len(date_files)))

    console.print(table)

    if not click.confirm(f"\n{'Move' if move else 'Copy'} files to date folders?"):
        return

    action = shutil.move if move else shutil.copy2
    for date, date_files in dates.items():
        date_dir = Path(directory) / date
        date_dir.mkdir(parents=True, exist_ok=True)

        for f in date_files:
            src = Path(f["path"])
            dst = date_dir / f["name"]
            if dst.exists():
                dst = date_dir / f"{src.stem}_{datetime.now().strftime('%H%M%S')}{src.suffix}"
            action(str(src), str(dst))

    console.print(f"[green]Done! Organized {len(files)} files by date[/green]")

@organize.command()
@click.argument("directory", type=click.Path(exists=True), default=".")
def stats(directory):
    """Show file statistics for a directory."""
    files = get_files_info(directory)

    if not files:
        console.print("[yellow]No files found in the directory.[/yellow]")
        return

    # Calculate stats
    total_size = sum(f["size"] for f in files)
    categories = defaultdict(lambda: {"count": 0, "size": 0})
    for f in files:
        categories[f["category"]]["count"] += 1
        categories[f["category"]]["size"] += f["size"]

    # Display
    console.print(Panel(f"[bold]Directory: {directory}[/bold]", style="blue"))
    console.print(f"Total files: [cyan]{len(files)}[/cyan]")
    console.print(f"Total size: [cyan]{format_size(total_size)}[/cyan]\n")

    table = Table(title="Breakdown by Category")
    table.add_column("Category", style="cyan")
    table.add_column("Files", justify="right")
    table.add_column("Size", justify="right")
    table.add_column("Percentage", justify="right")

    for cat, data in sorted(categories.items(), key=lambda x: x[1]["size"], reverse=True):
        pct = (data["size"] / total_size * 100) if total_size > 0 else 0
        table.add_row(cat, str(data["count"]), format_size(data["size"]), f"{pct:.1f}%")

    console.print(table)
