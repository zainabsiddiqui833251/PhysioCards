import typer
from rich import print
from typing_extensions import Annotated
import os
import json
import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict
from datetime import date, timedelta
import uuid
import pypdf  # for PDF reading

from google import genai
from google.genai import types

app = typer.Typer()

CARDS_FILE = "cards.json"

def load_cards() -> List[Dict]:
    try:
        with open(CARDS_FILE, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            if not content:
                return []
            return json.loads(content)
    except (FileNotFoundError, json.JSONDecodeError):
        return []
    except Exception as e:
        print(f"[red]Error loading cards:[/red] {e}")
        return []

def save_cards(cards: List[Dict]):
    try:
        with open(CARDS_FILE, 'w', encoding='utf-8') as f:
            json.dump(cards, f, indent=4)
        print(f"[green]Saved {len(cards)} cards[/green]")
    except Exception as e:
        print(f"[red]Error saving:[/red] {e}")

def update_card(card: Dict, correct: bool) -> Dict:
    if correct:
        card["ease"] = min(2.5, card["ease"] + 0.15)
        card["interval"] = max(1, int(card["interval"] * card["ease"]))
    else:
        card["ease"] = 2.5
        card["interval"] = 1

    card["last_review"] = date.today().isoformat()
    card["next_review"] = (date.today() + timedelta(days=card["interval"])).isoformat()
    return card

async def generate_flashcards(content: str) -> List[Dict]:
    MODEL_NAME = "gemini-2.5-flash"  # or "gemini-2.5-flash-latest" if needed
    TEMPERATURE = 0.6
    SYSTEM_PROMPT = (
        "You are a strict physiology professor. "
        "Create concise, high-quality Anki flashcards from the given lecture content. "
        "Return ONLY a valid JSON list of objects. "
        "Each object must have exactly these keys: "
        '"front" (question), "back" (answer + short explanation), "topic" (main topic name). '
        "Do not include any other text, explanations, markdown or code blocks outside the JSON."
    )

    try:
        client = genai.Client()

        loop = asyncio.get_running_loop()

        response = await loop.run_in_executor(
            ThreadPoolExecutor(),
            lambda: client.models.generate_content(
                model=MODEL_NAME,
                contents=[
                    {"role": "model", "parts": [{"text": SYSTEM_PROMPT}]},
                    {"role": "user", "parts": [{"text": content}]}
                ],
                config=types.GenerateContentConfig(
                    temperature=TEMPERATURE,
                    max_output_tokens=2048,
                )
            )
        )

        if not response.text:
            print("[yellow]Empty response[/yellow]")
            return []

        json_string = response.text.strip()

        if json_string.startswith("```json"):
            json_string = json_string.split("```json", 1)[1].lstrip()
        if json_string.endswith("```"):
            json_string = json_string.rsplit("```", 1)[0].rstrip()
        json_string = json_string.strip("` \n\t")

        flashcards_list = json.loads(json_string)

        if not isinstance(flashcards_list, list):
            print("[red]Not a list[/red]")
            return []

        validated = []
        for item in flashcards_list:
            if isinstance(item, dict) and all(k in item for k in ["front", "back", "topic"]):
                card = {
                    "id": str(uuid.uuid4()),
                    "front": str(item["front"]).strip(),
                    "back": str(item["back"]).strip(),
                    "topic": str(item["topic"]).strip(),
                    "interval": 1,
                    "ease": 2.5,
                    "last_review": date.today().isoformat(),
                    "next_review": (date.today() + timedelta(days=1)).isoformat()
                }
                validated.append(card)

        print(f"[green]Generated {len(validated)} cards[/green]")
        return validated

    except Exception as e:
        print(f"[red]Generation error:[/red] {e}")
        return []

@app.command()
def generate(
    file: Annotated[str, typer.Option(help="PDF path")] = None,
    text: Annotated[str, typer.Option(help="Direct text")] = None,
):
    if file is None and text is None:
        print("[red]Use --file or --text[/red]")
        raise typer.Exit(1)
    if file and text:
        print("[red]Choose one: --file or --text[/red]")
        raise typer.Exit(1)

    content = text
    if file:
        try:
            reader = pypdf.PdfReader(file)
            content = "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as e:
            print(f"[red]PDF read error:[/red] {e}")
            raise typer.Exit(1)

    new_cards = asyncio.run(generate_flashcards(content))

    if new_cards:
        existing = load_cards()
        existing.extend(new_cards)
        save_cards(existing)
    else:
        print("[yellow]No cards generated[/yellow]")

@app.command()
def review():
    cards = load_cards()
    today_str = date.today().isoformat()

    # Migrate old cards (add missing fields)
    updated = False
    for card in cards:
        if "next_review" not in card:
            card["interval"] = 1
            card["ease"] = 2.5
            card["last_review"] = today_str
            card["next_review"] = today_str
            updated = True
    if updated:
        save_cards(cards)
        print("[yellow]Old cards updated with repetition fields[/yellow]")

    due = [c for c in cards if c["next_review"] <= today_str]

    if not due:
        print("[yellow]No cards due today[/yellow]")
        return

    print(f"[bold]Reviewing {len(due)} due cards[/bold]")

    for card in due:
        print(f"\n[bold cyan]Front:[/bold cyan] {card['front']}")
        input("Press Enter to see back...")
        print(f"[bold green]Back:[/bold green] {card['back']}")

        correct = input("Correct? (y/n): ").strip().lower() == 'y'
        update_card(card, correct)
        print("[dim]Updated[/dim]")

    save_cards(cards)
    print("[green]Review complete![/green]")

@app.command()
def stats():
    cards = load_cards()
    if not cards:
        print("[yellow]No cards yet.[/yellow]")
        return

    today_str = date.today().isoformat()
    total = len(cards)
    due_today = len([c for c in cards if c["next_review"] <= today_str])
    avg_ease = sum(c["ease"] for c in cards) / total if total else 0

    print(f"[bold]Date today:[/bold] {today_str}")
    print(f"[bold]Total cards:[/bold] {total}")
    print(f"[bold]Due today:[/bold] {due_today}")
    print(f"[bold]Average ease:[/bold] {avg_ease:.2f}")

if __name__ == "__main__":
    app()