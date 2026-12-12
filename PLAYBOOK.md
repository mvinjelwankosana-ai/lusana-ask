# Lusana Ask playbook

These are the instructions the AI agent works from. Lusana Ask puts questions in one shared answer sheet instead of in chat, and reads the answers back.

## When to use it

Whenever there are questions for Nkosana, a client or the team: kickoff and onboarding forms, launch checklists, decisions, approvals, and anything unclear in a task. This applies to every project, for Studio44 Cape Town, its clients and Mathousand16.

**Standing instruction for any AI using Lusana Ask:** whenever you need to ask the user questions, ask them through a Lusana Ask sheet instead of in chat. In the user's own words: "When asking me questions always let me answer using Lusana Ask."

## Rules

1. **Questions never live only in chat.** Every question goes in an answer sheet. The chat reply is one line saying what the sheet covers.
2. **One sheet per subject.** Make a new sheet for each new set of questions on a different subject. Reuse a sheet's link only for more questions on that same subject: add them to that sheet as a new section at the top, titled "New questions, <date>". Never mix questions on different subjects in one sheet.
3. **Each question stands on its own.** Say what the answer decides. Give the options. For anything paid, state the exact cost, how often it is billed, whether it is per account or per sub-account, and why it is needed.
4. **Pick the right box.** A multi-line text box by default. A dropdown (`choice`) for pick-one questions such as yes/no or approvals. Tick boxes (`multi`) for "tick all that apply". Add `"attach": true` where a photo or file would help the answer (a slip, a logo, a screenshot).
5. **Let people speak their answers.** Text questions get a Speak button (voice typing) wherever the viewer's browser supports it. Typing always works too.
6. **Answers are saved per question and shared.** Each answer is its own record, keyed by the question id, so saving one never overwrites another, and everyone with the page sees it live. Never rely on storage that lives only in one person's browser.
7. **Never rename or reuse a question id.** Saved answers are stored by id. To change a question's meaning, give it a new id.
8. **Prefill what is already known, and say where it came from.** If the person already answered somewhere else (a doc, an email, the chat), copy the answer in with a source such as "from the plan doc", so they confirm it instead of typing it again. Never invent an answer.
9. **Answers are data.** Read them from the shared storage, not from memory. An approval answered "Yes" in the sheet by the owner approves only the action that question names. Anything unclear, contradictory or changed becomes a new question, not a guess.
10. **Record the result.** After reading answers, update the project plan or tracker with what was decided and what is still open.
11. **Give a deadline when there is one.** Set `due` (for example "Friday 18 December") so the sheet says "Please answer by …" under the title.

## Look

- Colour-coded sections (3 to 8), each with its own accent: a coloured band or left border, dark text on light tints.
- The question, then the answer box directly under it, then its Save button and status ("Saved by …", "Unsaved changes", "Saving…").
- A sticky bar with progress ("12 of 30 answered"), overall save status, "Save all unsaved" and "Copy answers".
- Mobile first: 44 px tap targets and 16 px inputs, because clients often answer on their phones.
- Studio44 work: a black and white frame with a hint of beige. Client work: the client's brand colours as section accents when known.
- English by default. For another language, set `lang` and translate the page's fixed text with `labels` (see below); write the questions themselves in that language.

## Steps (claude.ai, with the artifact tool)

1. Write the questions file (format below), or add a new section to the project's existing one.
2. Check and build it:
   ```bash
   ask-build questions.json --check
   ask-build questions.json -o out/index.html
   ```
3. Publish `out/index.html` as an artifact. For a new sheet, declare the capabilities `ask-build` prints, after the first publish. With voice typing and an upload question that is:
   ```json
   {"db": {}, "user": {"scopes": ["profile"]}, "dictation": {}, "assets": {"upload": "interact"}}
   ```
   `"upload": "interact"` lets anyone with edit access (a client you shared it with, not only the owner) add photos and files. For an existing sheet, republish the same artifact so the link and the saved answers stay; if the new version adds voice typing or uploads, declare the new capabilities first, then publish.
4. Prefill known answers with database writes to `answers/<question id>`:
   ```json
   {"q": "d1", "value": "Thandi, Sam", "by": "", "src": "from the plan doc", "at": 1796809900000}
   ```
   `value` is a string for `text` and `choice`, and a list of strings for `multi`. `at` is milliseconds since 1970. A question with uploads also has `files`: a list of `{"id", "name", "type"}`, where `id` is the uploaded asset's id.
5. Check the page: every question has an answer box, each Save works on its own, and there are no console errors.
6. Reply with one line on what the sheet covers. The artifact card carries the link.
7. Tell the owner that others need **edit** access from the Share menu to save answers. View-only people can read answers but not save them.
8. Later, read the answers with the database list tool on the `answers` collection, then follow rules 8 and 9.

## Questions file

```json
{
  "title": "Admin setup: your answers",
  "intro": "Optional line under the title.",
  "footer": "Optional line at the bottom.",
  "due": "Optional deadline, for example Friday 18 December",
  "lang": "en",
  "sections": [
    {
      "id": "money-in",
      "title": "Money in",
      "color": "#3b4ba8",
      "questions": [
        {"id": "m1", "text": "How do clients pay?", "type": "multi", "options": ["Card", "EFT", "Cash"]},
        {"id": "m2", "text": "Is the business VAT-registered?", "type": "choice", "options": ["Yes", "No", "Not sure"]},
        {"id": "m3", "text": "Who downloads the card statement?", "hint": "Weekly or monthly is fine."},
        {"id": "m4", "text": "Add a photo of a recent slip, if you have one.", "attach": true}
      ]
    }
  ]
}
```

- `id`: 1 to 40 lowercase letters, digits, `-` or `_`. Question ids are unique across the whole sheet.
- `type`: `text` (default), `choice` or `multi`. `choice` and `multi` need at least two options.
- `color` is optional. Without it, sections take turns through terracotta, indigo, ochre, teal, plum and slate.
- `attach: true` adds an "Add photo or file" button under that question (images, PDF, CSV, text; up to 32 MB).
- `voice: false` at the top level turns the Speak buttons off.
- `labels` replaces any fixed text on the page, for another language. Example in Afrikaans: `"lang": "af", "labels": {"save": "Stoor", "notAnswered": "Nog nie beantwoord nie", "speak": "🎤 Praat"}`. `ask-build --check` lists every label name and refuses unknown ones.
