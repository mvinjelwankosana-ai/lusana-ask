# Lusana Ask

![tests](https://github.com/Mvinjelwankosana-ai/lusana-ask/actions/workflows/tests.yml/badge.svg)

**An agent that puts every question in one shared answer sheet instead of a chat thread.**

**Who it's for:** consultants, freelancers and small business owners who need answers from a client or a team, and anyone who wants their AI to ask questions on a page instead of in chat.

Lusana Ask turns a list of questions into a live page: colour-coded sections, an answer box and Save button under each question, voice typing, photo and file uploads where they help, and answers that appear on everyone's screen as soon as they are saved. The agent prefills what it already knows, reads the answers back, and adds new questions to the same sheet as the work goes on.

Part of the **Lusana** family of agents, each named for the job it does. Ask collects answers.

![An answer sheet on a phone](docs/sheet-mobile.png)

## Why

Questions asked in chat get lost: they scroll away, answers come back in pieces, and the client answers on a different day in a different app. A small business owner answering on a phone needs one link with every question in it, a box to type in, and proof that the answer was saved.

- **One sheet per subject.** More questions on the same subject go in as a new section at the top, so the link never changes. A different subject gets its own sheet.
- **Saved per question.** Saving one answer never overwrites another, and each shows who saved it and when.
- **Live for both sides.** The client types; the consultant sees it straight away, with no files sent back and forth.
- **Prefilled where possible.** Answers already given elsewhere are copied in with their source, to confirm instead of retype.
- **Speak or type.** Each text answer has a Speak button for voice typing, and questions can take a photo or file, such as a slip or a logo.
- **Any language.** Every fixed word on the page can be replaced, so a sheet can go out in Afrikaans, isiZulu or Portuguese.

## How it works

```mermaid
flowchart LR
    Q[Questions from the task<br/>or a client brief] --> J[questions.json]
    J --> B[ask-build<br/>checks and builds]
    B --> P[Answer sheet page<br/>published on claude.ai]
    K[Answers already known] --> F[Prefilled, with source]
    F --> P
    P --> C[Client or owner answers<br/>on their phone]
    C --> DB[(Shared answers<br/>one record per question)]
    DB --> A[Agent reads answers]
    A --> N[Plan updated]
    A --> NQ[New or unclear questions] --> J
```

| Part | File | What it does |
|---|---|---|
| Playbook | `PLAYBOOK.md` | The rules and steps the AI agent follows |
| Claude Code agent | `.claude/agents/lusana-ask.md` | Lets Claude Code hand question-gathering to Lusana Ask |
| Builder | `src/lusana_ask/build.py` | Checks a questions file (unique ids, known types, options) and builds the page |
| Page | `src/lusana_ask/template.html` | The answer sheet: sections, answer boxes, per-question Save, voice typing, uploads, progress bar, Copy answers |
| Example | `examples/tailor-admin.json` | A sample sheet for a made-to-order clothing business |

## Quick start

```bash
git clone https://github.com/Mvinjelwankosana-ai/lusana-ask.git
cd lusana-ask
pip install -e ".[dev]"

ask-build examples/tailor-admin.json --check
ask-build examples/tailor-admin.json -o out/index.html
```

Open `out/index.html` in a browser to see the layout. Saving needs the page published as a Claude artifact with shared storage, so a local copy shows a note that saving is off. See `PLAYBOOK.md` for publishing and prefilling.

## Questions file

```json
{
  "title": "Admin setup: your answers",
  "sections": [
    {
      "id": "money-in",
      "title": "Money in",
      "questions": [
        {"id": "m1", "text": "How do clients pay?", "type": "multi", "options": ["Card", "EFT", "Cash"]},
        {"id": "m2", "text": "Is the business VAT-registered?", "type": "choice", "options": ["Yes", "No", "Not sure"]},
        {"id": "m3", "text": "Who downloads the card statement?", "hint": "Weekly or monthly is fine."}
      ]
    }
  ]
}
```

Types are `text` (a multi-line box, the default), `choice` (a dropdown) and `multi` (tick boxes). Add `"attach": true` to a question for a photo or file upload, `"due"` for an answer-by date, and `"lang"` with `"labels"` for another language. Ids are lowercase and unique, and never reused: saved answers are stored by id. The full format is in `PLAYBOOK.md`.

## Rules the agent follows

- Whenever the AI needs to ask the user questions, it asks them through a Lusana Ask sheet instead of in chat.
- Questions never live only in chat; the reply is one line and the sheet.
- A new set of questions on a different subject gets a new sheet. A sheet's link is reused only for more questions on that same subject.
- Anything paid is asked with its exact cost, how often it is billed, and why it is needed.
- Answers are data. An approval in the sheet approves only the action that question names, and anything unclear becomes a new question.
- Nothing is invented: prefilled answers say where they came from.

## Make it your AI's default

To have your AI ask every question as a Lusana Ask sheet, add this line to its standing instructions (for example your project instructions, custom instructions or `CLAUDE.md`):

```text
When asking me questions always let me answer using Lusana Ask.
```

## Tests

```bash
pytest -q
```

The suite covers the checks (duplicate ids, bad ids, missing options, unknown types, labels and language codes), that question text can't break out of the page's script, that the title is escaped, which capabilities a sheet needs, and the command line. GitHub Actions runs it on every push.

## Notes

- Built by Nkosana Mvinjelwa ([Studio44 Cape Town](https://linktr.ee/mvinjelwankosana)), with Claude as a pair programmer. It started as the answer sheets used to onboard a clothing brand's admin automations; the example here is fictional.
- More agents from the same family, such as [Lusana Chase](https://github.com/mvinjelwankosana-ai/lusana-chase) for outreach follow-ups, are on my profile: [github.com/mvinjelwankosana-ai](https://github.com/mvinjelwankosana-ai). Follow along if they're useful to you.

## License

MIT
