# Ask the numbers

A manager asks a question in plain English and gets a hotel number, with its definition, its source and the time of the last update. The model never writes SQL and never writes the number.

It comes from an assistant used at the short-stay company I founded. This version uses a made-up hotel with invented bookings.

## How it works

1. The question goes to the model.
2. The model picks one of six approved metrics and one period from a fixed list.
3. The code runs the query written for that metric and builds the reply.

The six metrics are occupancy, average rate, room revenue, revenue per available room, cancellation rate and average stay. The periods are September, October, November 2026 and the three months together. When nothing fits, the reply says what can be asked.

It does not answer follow-up questions or compare two periods.

## Results

With Claude Haiku the right metric and period came back in 12 of 12 questions. No wrong number was shown and no question was refused without a reason. The output is in `results/01-first-run.txt`.

`evaluate.py` runs the 12 questions in `cases.json` (4 of them have no answer here) and counts right choices, wrong numbers shown and needless refusals.

## Run it

You need Python 3.9 or newer and [Ollama](https://ollama.com). There is nothing else to install.

```
ollama pull qwen3.5:4b
python3 make_data.py
python3 ask.py "How full were we in October?"
python3 evaluate.py
python3 test_ask.py
```

By default the model runs on your own computer, so no data leaves it. To use another one, set `MODEL_COMMAND` to a program that reads a prompt and prints the answer. The results above were measured that way.

## Who did what

I chose the problem, set the rules and decided how to check the result. The Python was written with AI coding tools.
