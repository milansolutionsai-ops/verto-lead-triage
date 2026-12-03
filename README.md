# Contact form lead triage

A small Python workflow that sorts every contact-form submission into hot, warm, cold or not a lead, says why in one sentence, and sends it to the right place. Hot leads land in Slack together with a first reply that a salesperson can edit and send.

```
submissions.json
   |
   1. rule checks, no AI: spam, duplicates, prompt injection
   |
   2. Claude sorts it: category + route + one-sentence reason
   |
   3. guards: broken answer, API down, injection that says "hot"  =  needs_review
   |
   4. every result saved to results/results.json and results/results.csv
   |
   5. hot leads: Claude drafts a first reply, posted to Slack for a person to send
```

## Run it

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env        (add ANTHROPIC_API_KEY and SLACK_WEBHOOK_URL)
.venv\Scripts\python triage.py
.venv\Scripts\python check.py
.venv\Scripts\python tests\test_failures.py
```

Without a Slack webhook, or with `--no-slack`, the Slack posts go to `results/slack_dry_run.txt` so nothing is lost.

The results in this repo come from a real run that posted to a test Slack workspace. `docs/slack-hot-lead-post.jpg` shows lead #8 as it arrived, with the Bulgarian reply draft and the English summary under it.

## How I checked it

I wrote down what I expected for all 12 submissions in `data/expected.json` before the first run. Five of those labels are yours from the brief, the other seven are mine. `check.py` compares the output against that file.

| Run | Your 5 labels | All 12 categories | All 12 routes |
|---|---|---|---|
| First run, Opus 5.5 | 5/5 | 12/12 | 10/12 |
| After tightening the routing rule, two runs | 5/5 | 12/12 | 12/12 |
| Same prompt on Haiku 5.5 | 5/5 | 12/12 | 12/12 |

The two route misses on the first run were #5 and #7. Both were cold and the model sent them to sales. That was my instruction being vague about where cold leads go, so I made the rule explicit: cold goes nowhere, unless it asks for something only a person can answer, like #11's rate card.

The failure handling has its own tests in `tests/test_failures.py`. They swap Claude for a fake client that misbehaves on purpose: the API goes down, the answer comes back broken once, then twice, the answer gets cut off, the model falls for the injection in #7. Others cover odd input: empty fields sent as null, a number where text should be, two people with the same surname at one company, and normal wording like "for the AI industry" that must not look like an injection. All 13 pass and cost nothing to run. To make sure they prove something, I ran them against the earlier version of the code and watched the new ones fail, and I switched the injection guard off once and watched its test fail.

### A harder set the brief didn't include

`data/edge_cases.json` has 17 more submissions I wrote to try to break it: an injection in German hidden in the job title field, an injection pasted as a ready-made JSON answer, an ideal client on a gmail address, an existing client with a support issue, a GDPR deletion request, a software vendor and a recruiter pitching us, an empty message from a CMO, a very long message, a 10,000+ tech company, a pre-seed startup, a SaaS selling only in Australia, a resend under a shorter name, link spam, a lead written in German, and a row with null and missing fields.

```
.venv\Scripts\python triage.py --no-slack --input data/edge_cases.json --out results_edge
.venv\Scripts\python check.py --expected data/edge_expected.json --results results_edge/results.json
```

The first run on it showed two real gaps. The existing client and the GDPR request both went "nowhere", because the brief's four routes have no place for "not a lead, but someone must act on it". So I added a fifth route, `operations`. A recruiter offering candidates went to partnerships, so the prompt now sends recruiters to HR. After those changes it scores 17/17, but to be fair about it: those three cases are no longer unseen, and several cases accept more than one answer because they're judgement calls.

Twelve, or 29, examples prove the plumbing and the obvious cases. They don't prove accuracy on real traffic. For that I'd want a few hundred real past submissions with what happened to them (see the last section).

## What happens when things go wrong

| Situation | What the workflow does |
|---|---|
| API down, rate limited or a server error | The SDK retries twice on its own. If it still fails, the lead becomes `needs_review`, gets saved, and is posted to Slack as "needs a person". It is never dropped. |
| Model returns broken output | The answer has to match a fixed shape (category, route, reason, language) with only the allowed values. If it doesn't, it retries once, then `needs_review`. |
| Answer cut off, or model refuses | Same as above. |
| Prompt injection (#7) | The text is passed to the model as data inside tags, and the instructions say a stranger wrote it. A keyword check flags it before the AI call. If a flagged message still comes back "hot", it's held for a person and never pinged as hot. |
| Same person submits twice (#9) | Same first initial, surname and company email domain means duplicate, so "Sarah Klein" and "S. Klein" at fernbrook.io match. On gmail and other free addresses it needs the exact same address. It copies the first answer, skips the AI call and never pings Slack twice. |
| Empty, null or missing fields | Every field is turned into text before anything else runs. If one row still hits an error, that row becomes `needs_review` and the rest of the batch carries on. |
| API key wrong or expired | The run stops on the first lead with a clear message, instead of marking all of them `needs_review`. |
| Stranger types `<!channel>` or a disguised link | Text from the form is escaped before it goes to Slack, so it shows up as plain text. |
| Spam (#3) | Filtered by rules before the AI call, so it costs nothing. |
| Slack is down | Retries once, then saves the message to `results/slack_failed.txt` (kept between runs) and records it in the results. |

## What it could get wrong

- Company size and country are whatever the person typed. A small company can type 201-500 and look hot.
- #10 ("pricing?") is warm because the model guessed from the domain globexcloud.com that it's a tech company. That's a guess, and the reason says so. A person should check it.
- Duplicates are only caught inside one batch. A resend next week would be a new lead. In real use that check belongs in the CRM, which already knows every contact.
- A duplicate copies the first answer. If someone writes again with much better detail, the second message isn't re-read. It's in the results, but it doesn't change the category.
- The injection keyword check only catches obvious English phrasing. The German one and the JSON one in the edge set got past the keywords, and the model still ignored them. So the model is the main guard and the keywords are a backup.
- The reply drafts can sound confident about things the agency doesn't do. They're drafts for that reason: nothing gets sent without a person reading it.
- It sends form data (names, emails, messages) to Anthropic's API. For real use that needs to be covered in the privacy policy and the data processing agreement.

## What it costs

Measured from the actual token counts of the runs above, not estimated.

| Model | Triage, per 100 submissions | Reply draft, per hot lead | Your 5 labels |
|---|---|---|---|
| Claude Opus 5.5 (default) | about $0.60 | about $0.01 | 5/5 |
| Claude Haiku 5.5 | about $0.02 | under $0.001 | 5/5 |

Spam and duplicates skip the AI, so the bill is a bit lower. I kept Opus as the default. At contact-form volume the difference is cents a month, and one hot lead sorted as cold costs more than years of the bill. Haiku is one setting away (`TRIAGE_MODEL` in `.env`) and scored the same on these 12. I'd move to it once it holds up on a bigger labelled set.

## The next step I built: a first-reply draft for every hot lead

When a lead is hot, Claude writes a short first reply in the lead's own language (so #8 gets one in Bulgarian, with an English summary underneath for whoever reads Slack). It names their actual problem, says in one sentence how the agency usually approaches it, and asks for a 20-minute call with two time slots for the salesperson to fill in. No prices, no promises, no signature. It goes into the same Slack message as the alert. A person edits it and sends it.

Why this over the alternatives:

- **Speed to first reply is what decides inbound leads.** The alert tells sales a lead exists. The draft gets the reply out in two minutes instead of whenever someone finds the time to write it.
- **Creating the CRM record** matters, but most forms already push into the CRM, so I'd be rebuilding something that probably exists.
- **Enrichment** (filling company size and funding from a data provider) would make the triage more accurate, but it adds a paid tool and its own data quality problems. It's the step I'd do second.
- **Sending the reply automatically** saves a few more minutes, but one wrong email to a real prospect costs more than the minutes it saves. A person stays the last step.

## What I'd want to know before running it on real leads

- How fast sales replies to form leads today, and who owns them. That tells us if the draft saves real time or just adds noise.
- A few hundred past submissions with what happened to them (became a client, ignored, spam). That set is the test that counts, and it would tell us if Haiku is enough.
- Where the form already sends data: which CRM, which Slack channel, who gets pinged.
- How many submissions a month and how many are real leads, to size the cost and the alert volume.
- The agency's tone in first replies, ideally three or four emails sales was happy with, so the drafts sound like the team.
- Privacy: is sending form data to an AI provider covered, and how long should results be kept.
