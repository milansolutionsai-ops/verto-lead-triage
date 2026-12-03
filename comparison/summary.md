Runs per model: 3. Each run = the brief's 12 + the 17 edge cases.

| Model | Brief categories | Brief routes | Edge categories | Edge routes | Triage per 100 | Per reply draft | Seconds per lead |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 12/12, 12/12, 12/12 | 12/12, 12/12, 12/12 | 17/17, 17/17, 17/17 | 16/17, 16/17, 16/17 | $0.017 | $0.0003 | 1.8 |
| claude-sonnet-5-5 | 12/12, 12/12, 12/12 | 12/12, 12/12, 12/12 | 17/17, 17/17, 17/17 | 17/17, 17/17, 17/17 | $0.337 | $0.0052 | 2.6 |
| claude-opus-5-5 | 12/12, 12/12, 12/12 | 12/12, 12/12, 12/12 | 17/17, 17/17, 17/17 | 17/17, 17/17, 17/17 | $0.661 | $0.0115 | 2.8 |
| anthropic/claude-haiku-5.5 via OpenRouter, Anthropic servers excluded (backup, --simulate-outage) | 12/12, 12/12, 12/12 | 12/12, 12/12, 11/12 | 17/17, 17/17, 17/17 | 17/17, 16/17, 17/17 | $0.019 | $0.0004 | 2.6 |
| openai/gpt-5.6-luna (backup, --simulate-outage) | 12/12, 12/12, 12/12 | 12/12, 12/12, 12/12 | 17/17, 17/17, 17/17 | 17/17, 17/17, 17/17 | $0.021 | $0.0004 | 2.3 |
| google/gemini-3.8-flash (backup, --simulate-outage) | 12/12, 12/12, 12/12 | 12/12, 12/12, 12/12 | 17/17, 17/17, 17/17 | 17/17, 17/17, 17/17 | $0.215 | $0.0070 | 7.3 |
