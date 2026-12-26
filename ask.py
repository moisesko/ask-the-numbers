"""Answers a manager's question about the hotel numbers.

The model only picks ONE approved metric and ONE period. The code does the calculation with
queries written in advance, and shows where the number comes from. The model never writes SQL
and never writes the number.
"""
import json
import os
import shlex
import sqlite3
import subprocess
import sys
import urllib.request
from datetime import date
from pathlib import Path

DB = Path(__file__).with_name("hotel.db")
MODEL = os.environ.get("MODEL_NAME", "qwen3.5:4b")  # runs on my own computer with Ollama

PERIODS = {  # first day, and the first day after the period
    "september_2026": ("2026-09-01", "2026-10-01"),
    "october_2026": ("2026-10-01", "2026-11-01"),
    "november_2026": ("2026-11-01", "2026-12-01"),
    "autumn_2026": ("2026-09-01", "2026-12-01"),
}

SOLD = "SELECT {} FROM nights WHERE night >= :start AND night < :end"
STAYS = "SELECT {} FROM bookings WHERE check_in >= :start AND check_in < :end"
ROOM_NIGHTS = "((SELECT COUNT(*) FROM rooms) * :days)"

# name: (unit, definition, source, query)
METRICS = {
    "occupancy": ("%", "room nights sold divided by room nights available", "tables nights and rooms",
                  SOLD.format("100.0 * COUNT(*) / " + ROOM_NIGHTS)),
    "average_rate": ("euros", "room revenue divided by room nights sold", "table nights",
                     SOLD.format("AVG(rate)")),
    "room_revenue": ("euros", "sum of the nightly rates, without cancelled bookings", "table nights",
                     SOLD.format("TOTAL(rate)")),
    "revenue_per_available_room": ("euros", "room revenue divided by room nights available",
                                   "tables nights and rooms", SOLD.format("TOTAL(rate) / " + ROOM_NIGHTS)),
    "cancellation_rate": ("%", "cancelled bookings divided by all bookings with arrival in the period",
                          "table bookings", STAYS.format("100.0 * AVG(status = 'cancelled')")),
    "average_stay": ("nights", "average nights of confirmed bookings with arrival in the period", "table bookings",
                     STAYS.format("AVG(nights)") + " AND status = 'confirmed'"),
}

PROMPT = """A hotel manager asks a question. Choose the metric and the period that answer it.
Send only JSON, with no other text: {"metric": "occupancy", "period": "october_2026"}
Metrics:
%s
Periods: %s (autumn_2026 means September to November together).
If no metric answers the question, or the period is not in the list, send {"metric": "none", "period": "none"}.""" % (
    "\n".join(f"- {name}: {info[1]}" for name, info in METRICS.items()), ", ".join(PERIODS))


def ask_model(question):
    """Sends the question to the model and returns its text."""
    messages = [{"role": "system", "content": PROMPT}, {"role": "user", "content": question}]
    command = os.environ.get("MODEL_COMMAND")  # any program that reads a prompt and prints the answer
    if command:
        prompt = "\n\n".join(f"{m['role']}: {m['content']}" for m in messages)
        return subprocess.run(shlex.split(command), input=prompt, capture_output=True, text=True, timeout=600, check=True).stdout
    body = {"model": MODEL, "stream": False, "think": False, "options": {"temperature": 0}, "messages": messages}
    request = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]["content"]


def read_choice(raw):
    """Returns (metric, period), or None if the answer is not exactly one of the approved pairs."""
    try:
        choice = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
        if choice["metric"] in METRICS and choice["period"] in PERIODS:
            return choice["metric"], choice["period"]
    except (ValueError, KeyError, TypeError):
        pass
    return None


def calculate(db, metric, period):
    start, end = PERIODS[period]
    days = (date.fromisoformat(end) - date.fromisoformat(start)).days
    return db.execute(METRICS[metric][3], {"start": start, "end": end, "days": days}).fetchone()[0]


def answer(db, question, ask=ask_model):
    choice = read_choice(ask(question))
    if choice is None:
        return ("I cannot answer that one. I can give: " + ", ".join(METRICS).replace("_", " ")
                + ". Periods: " + ", ".join(PERIODS).replace("_", " ") + ".")
    metric, period = choice
    unit, definition, source, _ = METRICS[metric]
    value = calculate(db, metric, period)
    shown = "no data" if value is None else f"{value:,.1f} {unit}"
    updated = db.execute("SELECT MAX(finished_at) FROM updates").fetchone()[0]
    return (f"{metric.replace('_', ' ').capitalize()}, {period.replace('_', ' ')}: {shown}\n"
            f"Definition: {definition}.\nSource: {source} in hotel.db.\nLast update: {updated}.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit('Usage: python3 ask.py "How full were we in October?"')
    print(answer(sqlite3.connect(DB), sys.argv[1]))
