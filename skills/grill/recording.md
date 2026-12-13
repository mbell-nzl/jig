# Recording design decisions

Read this before saving the first answer. For ADRs and the glossary, follow
the project's existing locations and formats. Read any glossary or context
map to find the right home; keep one record for each concept rather than
starting a parallel system. Create a file only when there is something
settled to write.

## Running decisions file

Use the file selected in `SKILL.md`, with the session date and a short topic
slug for the default path. If that file already has entries, follow its
format and numbering. Keep the goal and decision tree here so another session
can see which choices are settled, open or reopened and what depends on what.

For each settled decision, append:

```md
## D3: <decision title>

- Chosen: <the person's choice>
- Why: <the outcome it serves and the trade-off accepted>
- Alternatives: <other options and why they lost>
- Minor items: <defaults settled unless vetoed, if any>
- Evidence: <relevant code, docs or history, if any>
- Related records: <ADR or glossary links, if any>
```

If a choice changes, mark the earlier entry superseded and link the new
entry. Keep its reason visible. Update affected tree entries and minor items
when the person corrects them. A failed write leaves recording unfinished;
resolve it before asking the next decision.

## Architecture decision records (ADRs)

When an architecture choice changes, update its ADR using the project's
convention. If there is no convention, create
`docs/adr/<NNNN>-<topic>.md`, using one above the highest existing number:

```md
# <Decision title>

<One to three sentences: context, the chosen architecture and why.>
```

Add alternatives or consequences only when they explain a trade-off a future
reader needs. Link the running decision. If replacing an earlier ADR, retain
it, mark it superseded and link the new one. Keep intended design distinct
from implemented behaviour; recording a choice does not change the code.

## Glossary

Use the existing glossary, including a `CONTEXT.md` used for that purpose.
Follow its format. If none exists, create `GLOSSARY.md` at the project root
when the first term is settled:

```md
# <Project or context name>

## Language

**<Preferred term>**: <One or two sentences defining the concept.>
_Avoid_: <conflicting or ambiguous alternatives, if any>
```

Use canonical names and show relationships through other defined terms.
Keep implementation details in the decision records. Resolve a conflict or
overloaded word with the person before changing its definition.
