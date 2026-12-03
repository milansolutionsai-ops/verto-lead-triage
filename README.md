# Contact form lead triage

A small Python workflow that sorts every contact-form submission into hot, warm, cold or not a lead, says why in one sentence, and sends it to the right place. Hot leads land in Slack together with a first reply that a salesperson can edit and send.

## How I built it

With Claude Code. It wrote the code, the tests and most of this README. I set the scope, made the calls below and checked the results. Where this README says "I", that's what it means.

The calls I made:

- **Test past your 12 examples.** I asked for cases the brief didn't cover. That became a second set of 17, and it found a gap: no route for "not a lead, but someone has to act".
- **An outside review before sending.** Three other models reviewed the whole repo: Fable, then Gemini and ChatGPT, which I ran myself in their own chats. Claude Code sorted their findings into real problems and wrong claims, and fixed the real ones. Most of the guards in the failure table came out of that.
- **The model.** The first version ran on Opus. That felt like too much for sorting form submissions, so I had Haiku, Sonnet and Opus measured on the same cases. Haiku was the first pick on price. I moved the default to Sonnet once the numbers showed the gap is about 30 cents per 100 submissions (see What it costs).
- **A backup model, from another company.** I asked for a fallback in case Anthropic goes down. The first version used the same Claude model on other servers. I changed it to OpenAI's GPT, so one outage can't take both down.
- **"Existing client" is a claim, not a fact.** The model only reads the message, so it can't know who is a client. I wrote that down as a limit, and the real check belongs to a CRM lookup by email.
- **Duplicates belong to the CRM.** The script only catches a resend inside one batch. In real use the CRM should match a new submission against existing contacts by email or phone, so Sarah Klein (#1 and #9) stays one contact. Not by name: two different people can share one.
- **The next step.** The reply draft is what I built. The CRM handoff is what I'd build next: contact, deal in the right stage, an owner with a task, and an instant "we got your message". I kept the draft on top of it. After that, a research step for hot leads: look up the person and the company beyond what they typed (LinkedIn profile, a few lines on each, recent news) and put it in the Slack post, so the rep has something to open the call with.
- **The labels.** I went through the seven expected labels that aren't from the brief and agree with them.
- **Slack for real**, in my own test workspace, not only as a file.

```
submissions.json
   |
   1. rule checks, no AI: spam, duplicates, prompt injection
   |
   2. Claude sorts it: category + route + one-sentence reason
   |
   3. guards: broken answer, injection that says "hot"  =  needs_review
      Anthropic down?  =  a backup model from another company answers (GPT, via OpenRouter)
   |
   4. every result saved to results/results.json and results/results.csv
   |
   5. hot leads: Claude drafts a first reply, posted to Slack for a person to send
```

## Run it

You need Python 3.10 or newer and an Anthropic API key. Slack and OpenRouter are optional.

Windows:

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env        (add ANTHROPIC_API_KEY, and SLACK_WEBHOOK_URL if you have one)
.venv\Scripts\python triage.py
.venv\Scripts\python check.py
.venv\Scripts\python tests\test_failures.py
```

Mac or Linux:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
.venv/bin/python triage.py
.venv/bin/python check.py
.venv/bin/python tests/test_failures.py
```

To run your own submissions, put them in a JSON file shaped like `data/submissions.json` and pass `--input yourfile.json`.

The tests need no API key: they swap Claude for a stand-in that misbehaves on purpose. Two more commands, both optional:

```
.venv\Scripts\python triage.py --simulate-outage   (needs OPENROUTER_API_KEY: pretends Anthropic is down)
.venv\Scripts\python compare_models.py --backup     (runs Haiku, Sonnet, Opus and the backup, 3 times each)
```

Without a Slack webhook, or with `--no-slack`, the Slack posts go to `results/slack_dry_run.txt` so nothing is lost.

I ran it once against a real test Slack workspace. `docs/slack-hot-lead-1.jpg` and `docs/slack-hot-lead-2.jpg` show lead #8 as it arrived: why it's hot, the contact details, the Bulgarian reply draft and the English summary under it. The results files in the repo come from the latest run, after the review fixes, with Slack switched off, so the posts it would have sent are in `results/slack_dry_run.txt`.

## How I checked it

The expected answer for all 12 submissions was written down in `data/expected.json` before the first run. Five of those labels are yours from the brief, the other seven are mine. `check.py` compares the output against that file.

| Run | Your 5 labels | All 12 categories | All 12 routes |
|---|---|---|---|
| First run, Opus 5.5 | 5/5 | 12/12 | 10/12 |
| After tightening the routing rule, two runs | 5/5 | 12/12 | 12/12 |
| Final prompt, Haiku, Sonnet (the default) and Opus, 3 runs each | 5/5 every run | 12/12 every run | 12/12 every run |

The two route misses on the first run were #5 and #7. Both were cold and the model sent them to sales. That was my instruction being vague about where cold leads go, so I made the rule explicit: cold goes nowhere, unless it asks for something only a person can answer, like #11's rate card.

The failure handling has its own tests in `tests/test_failures.py`. They swap Claude for a fake client that misbehaves on purpose: the API goes down, the answer comes back broken once, then twice, the answer gets cut off, the model falls for the injection in #7, the account runs out of credit. Others cover the rules and odd input: a null row or null id, a number where text should be, Michael and Michelle Chen at one company staying two people, someone typing N/A in every field but writing a real message, a resend after a warm answer getting read again, a stranger typing `</submission>` to break out of the data tags, a hot lead the model sent "nowhere", and normal wording like "for the AI industry" that must not look like an injection. Three more cover the backup provider: Anthropic down and the backup answers, both down, and broken output that must not be sent to the backup. All 23 pass and cost nothing to run. To make sure they prove something, I ran the 20 earlier ones against the version before the last round of fixes: 11 of them fail there.

### A harder set the brief didn't include

`data/edge_cases.json` has 17 more submissions I wrote to try to break it: an injection in German hidden in the job title field, an injection pasted as a ready-made JSON answer, an ideal client on a gmail address, an existing client with a support issue, a GDPR deletion request, a software vendor and a recruiter pitching us, an empty message from a CMO, a very long message, a 10,000+ tech company, a pre-seed startup, a SaaS selling only in Australia, a resend under a shorter name, link spam, a lead written in German, and a row with null and missing fields.

```
.venv\Scripts\python triage.py --no-slack --input data/edge_cases.json --out results_edge
.venv\Scripts\python check.py --expected data/edge_expected.json --results results_edge/results.json
```

The first run on it showed two real gaps. The existing client and the GDPR request both went "nowhere", because the brief's four routes have no place for "not a lead, but someone must act on it". So I added a fifth route, `operations`. A recruiter offering candidates went to partnerships, so the prompt now sends recruiters to HR. After those changes Sonnet (the default) and Opus score 17/17 in every run. Haiku gets every category right but sends the backlink spam (#113) to partnerships instead of nowhere, in all 3 runs. One prompt change didn't fix that. To be fair about the edge set: #103, #104 and #106 are no longer unseen, and several cases accept more than one answer because they're judgement calls.

Twelve, or 29, examples prove the plumbing and the obvious cases. They don't prove accuracy on real traffic. For that I'd want a few hundred real past submissions with what happened to them (see the last section).

## What happens when things go wrong

| Situation | What the workflow does |
|---|---|
| Anthropic down, rate limited or a server error | The SDK retries twice on its own. If it still fails, the same question goes to a backup model from a different company (OpenAI's GPT-5.6 Luna, through OpenRouter), with the same instructions and the same answer check. The row is flagged `answered_by_backup`. If the backup fails too, or isn't set up, the lead becomes `needs_review`, gets saved, and is posted to Slack as "needs a person". It is never dropped. |
| Model returns broken output | The answer has to match a fixed shape (category, route, reason, language) with only the allowed values. If it doesn't, it retries once, then `needs_review`. |
| Answer cut off, or model refuses | Same as above. |
| Prompt injection (#7) | The text is passed to the model as data inside tags, the instructions say a stranger wrote it, and a stranger can't close those tags early. A keyword check flags it before the AI call. If a flagged message still comes back "hot", it's held for a person and never pinged as hot. |
| Same person submits twice (#9) | Same email address, or the same full name at the same company domain, means the same person. If sales was already pinged about them as hot in this batch, the resend skips the AI call and Slack. A resend after a warm or cold answer is read again, because the second message may be the one with the detail. The match is strict on purpose: a missed duplicate costs one extra ping, a wrong match would hide a real lead. |
| Not a lead, but someone has to act (someone who says they're already a client, a GDPR request) | Routed to `operations` and posted to Slack, so it doesn't sit unseen in a file. |
| Model picks "hot" but routes it nowhere | Every hot or warm lead goes to sales whatever the model picked, and the row is flagged so the slip is visible. |
| Empty, null or missing fields | Every field is turned into text before anything else runs. If one row still hits an error, that row becomes `needs_review` and the rest of the batch carries on. |
| API key wrong, no credit left, or wrong model name | The run stops on the first lead with a clear message, instead of marking all of them `needs_review`. Rows already done are saved. |
| Stranger types `<!channel>` or a disguised link | Text from the form is escaped before it goes to Slack, so it shows up as plain text. |
| Spam (#3) | Filtered by rules before the AI call, so it costs nothing. |
| Slack is down | Retries once, then saves the message to `results/slack_failed.txt` (kept between runs) and records it in the results. |

## What it could get wrong

- Company size and country are whatever the person typed. A small company can type 201-500 and look hot.
- It can't tell if someone really is a client. It only reads the message, so "existing client" means the person says so. In real use a CRM lookup by email would decide that.
- #10 ("pricing?") is warm because the model guessed from the domain globexcloud.com that it's a tech company. That's a guess, and the reason says so. A person should check it.
- Duplicates are only caught inside one batch. A resend next week would be a new lead. In real use the CRM should dedupe the contact against existing ones by email or phone.
- The duplicate rule is strict, so "Katrin Vogel" at k.vogel@ and "K. Vogel" at katrin.vogel@ are treated as two people (edge case #117). Sales gets a second ping for the same person. I chose that over merging two real colleagues.
- Someone who sends the same injection ten times gets ten AI calls and ten "needs a person" pings. Fine at contact-form volume. At scale it wants a rate limit per email.
- The injection keyword check only catches obvious English phrasing and a pasted JSON answer. The German one in the edge set got past the keywords, and the model still ignored it. So the model is the main guard and the keywords are a backup.
- The reply drafts can sound confident about things the agency doesn't do. They're drafts for that reason: nothing gets sent without a person reading it.
- It sends form data (names, emails, messages) to Anthropic's API, and during an outage to OpenRouter and OpenAI. For real use that needs to be covered in the privacy policy and the data processing agreements, or the backup stays off.

## What it costs

Measured from real token counts, not estimated. `compare_models.py` ran each model 3 times on both sets (your 12 and my 17), with the same prompt. Raw results are in `comparison/`.

| Model | Your 12, all runs | My 17: categories / routes | Triage per 100 submissions | Per reply draft | Seconds per lead |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | 12/12 | 17/17 / 16/17 | $0.02 | $0.0003 | 1.8 |
| **Claude Sonnet 5.5 (default)** | 12/12 | 17/17 / 17/17 | **$0.34** | $0.005 | 2.6 |
| Claude Opus 5.5 | 12/12 | 17/17 / 17/17 | $0.66 | $0.012 | 2.8 |

I picked Sonnet. All three agreed with your 5 labels and got every category right in every run, so on these examples accuracy doesn't separate them. Cost barely separates them either: Sonnet costs about 30 cents more than Haiku per 100 submissions, and 100 is a lot of messages for a contact form. One hot lead sorted as cold costs far more than that. So I'd rather pay for the stronger model on the judgement calls a few examples can't show, like a thin message from the right company. Sonnet also routed the backlink spam right, which Haiku missed every time. Opus costs twice as much as Sonnet and scored the same, so it adds nothing here.

If volume ever made the bill matter, Haiku is one line in `.env` and scored the same on your 12. Spam and duplicates skip the AI, so the actual bill is a bit lower than these numbers.

**The backup**, measured the same way with `--simulate-outage` (every answer comes from the backup):

| Backup model | Your 12, 3 runs | My 17, 3 runs | Triage per 100 | Per reply draft | Seconds per lead |
|---|---|---|---|---|---|
| **OpenAI GPT-5.6 Luna (default backup)** | 12/12 every run | 17/17 every run | **$0.02** | $0.0004 | 2.3 |
| Google Gemini 3.8 Flash | 12/12 every run | 17/17 every run | $0.21 | $0.007 | 7.3 |
| Claude Haiku 5.5 on Amazon's or Google's servers | categories 12/12, routes 11/12 once | categories 17/17, routes 16/17 once | $0.02 | $0.0004 | 2.6 |

GPT-5.6 Luna is the default backup: as accurate as Gemini here, ten times cheaper and three times faster. The third row is a different idea: Amazon and Google also run Claude on their own servers, so an outage of Anthropic's own API doesn't take those copies down. It protects against less than a different company does, so it's an option (`BACKUP_MODEL=anthropic/claude-haiku-5.5`), not the default.

## The next step I built: a first-reply draft for every hot lead

When a lead is hot, Claude writes a short first reply in the lead's own language (so #8 gets one in Bulgarian, with an English summary underneath for whoever reads Slack). It names their actual problem, says in one sentence how the agency usually approaches it, and asks for a 20-minute call with two time slots for the salesperson to fill in. No prices, no promises, no signature. It goes into the same Slack message as the alert. A person edits it and sends it.

Why this over the alternatives:

- **The slow part after the alert is the first reply.** The alert tells sales a lead exists. Writing a good first reply takes time, more so when the lead writes in a language nobody on the team speaks. The draft turns that into reading and editing.
- **The CRM handoff is what I'd build next**, and in production it's the bigger piece: create the contact, open a deal in the right pipeline stage, assign an owner with a follow-up task, and send the lead an instant "we got your message, someone will get back to you shortly". I didn't build it here because it depends on your CRM, your pipeline stages and who owns which leads. Built against a made-up CRM it would show the wiring, not whether it fits how your sales team works. The draft still earns its place on top of it: the instant message buys time, the draft is the actual answer.
- **Research on hot leads** is the step after the CRM handoff: an AI pass that looks up the person and the company (LinkedIn profile, a short summary of each, recent news) and adds it to the Slack post as call prep. It only runs on hot leads, so the cost stays small, but it can pull up the wrong person with the same name, so every finding needs its link.
- **Enrichment** (filling company size and funding from a data provider) would make the triage more accurate, but it adds a paid tool and its own data quality problems.
- **Sending the drafted reply automatically** saves a few more minutes, but one wrong email to a real prospect costs more than the minutes it saves. The instant "we got it" message is different: it's the same safe text every time. The real reply always goes through a person.

## What I'd want to know before running it on real leads

- How fast sales replies to form leads today, and who owns them. That tells us if the draft saves real time or just adds noise.
- A few hundred past submissions with what happened to them (became a client, ignored, spam). That set is the test that counts, and it would show whether Haiku would be enough.
- Where the form already sends data: which CRM, which Slack channel, who gets pinged.
- How many submissions a month and how many are real leads, to size the cost and the alert volume.
- The agency's tone in first replies, ideally three or four emails sales was happy with, so the drafts sound like the team.
- Privacy: is sending form data to an AI provider covered, and how long should results be kept.
