# PhysioCards

**PhysioCards** is an autonomous, AI-powered CLI tool built for physiology students.  
It turns your lecture notes (text or PDF) into high-quality Anki-style flashcards using Google's Gemini 2.5 Flash model, then helps you review them with a built-in spaced repetition system (simple SM-2).

Perfect for medical, dental, physiotherapy, and biology students who want smarter, faster memorization.

## Features

- **AI Flashcard Generation** — Paste text or upload PDF → Gemini creates concise, exam-ready cards as a strict physiology professor.
- **Spaced Repetition (SM-2)** — Cards are scheduled automatically based on how well you know them.
- **Interactive Review** — See front → think → reveal back → mark correct/wrong → schedule updated.
- **Progress Tracking** — Stats: total cards, due today, average ease factor.
- **Local-first** — Everything runs on your computer. No account needed except your Gemini API key.

## Installation

### Option 1: Quick install from GitHub (recommended)

```bash
pip install git+https://github.com/zainabsiddiqui833251/PhysioCards.git
```

### Option 2: Local Development Install

```bash
git clone https://github.com/zainabsiddiqui833251/PhysioCards.git
cd physio-cards
python -m venv venv
venv\Scripts\activate        # Windows
# or source venv/bin/activate  # Mac/Linux
pip install -e .