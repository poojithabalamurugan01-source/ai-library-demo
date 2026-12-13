# Publish form: design note

Stage 4, part 1 of the AI Library demo. Read `CLAUDE.md` and `README.md` first; this note assumes you can run the app and the tests.

## Why this exists

The library is a catalog: it stores a card about each agent and a link to where the agent lives. The intended way to fill it is a feed from each platform's API. The team has no Copilot API access, so cards are entered by hand. Hand entry has two costs:

- It is slow, so owners skip it or write thin cards.
- Nobody updates a card when the agent changes, and nothing shows that it is stale.

Today the app has no way to add a card at all. The 16 items come from `backend/app/demo_seed.json`.

This build adds a publish form where AI drafts the card and a person decides, plus a way for owners to confirm a card is still accurate.

## Scope

**In**

- A Publish screen: paste the agent's link and instructions, get a drafted card, correct it, submit.
- A check for similar items already in the library, on any platform, shown before submit.
- Submitted cards enter the existing review queue. Nothing about the queue changes.
- A "My listings" list for the owner: status of each card, the curator's note if it was sent back, and a "Still accurate" button on cards that need a re-check.

**Out, and why**

| Left out | Reason |
| --- | --- |
| Editing a card after submit, and resubmitting one that was sent back | Needs the "re-review on risky edits" rule; a separate change. Until then a sent-back card is a dead end for its owner. |
| Live feed from Copilot | No API access. The adapter already has the two empty functions for it. |
| Ranking and sort order | The team said this is undecided. Not ours to settle here. |
| Real sign-in | Still the demo role switcher (`X-Demo-User`). |

## How it works

1. The owner opens **Publish**, picks platform and type, pastes the link and the instructions, and clicks **Draft**.
2. `POST /api/items/draft` returns a drafted card and up to three similar items. Nothing is saved.
3. The owner edits any field, picks department and data sensitivity, and clicks **Submit for review**.
4. `POST /api/items` saves the item with status `submitted` and adds a pending publish request.
5. A curator approves or sends back in the existing Review queue. Approval sets status `approved` and the card appears on Find.
6. After 90 days without confirmation, the card shows "Needs re-check" (already built). The owner clicks **Still accurate** in My listings, which resets the date.

## API

All five need a signed-in user (`current_user`). None needs the reviewer role.

| Endpoint | Purpose | Saves? |
| --- | --- | --- |
| `GET /api/publish/options` | Choices for the form | No |
| `POST /api/items/draft` | Draft a card from pasted text | No |
| `POST /api/items` | Save the card and queue it for review | Yes |
| `GET /api/my/items` | The caller's own cards, any status | No |
| `POST /api/items/{id}/verify` | Owner confirms the card is still accurate | Yes |

**`GET /api/publish/options`** returns `platforms` (only those the caller can use), `types`, `departments` (distinct values from existing items) and `data_sensitivities`, each as `{key, label}`. Labels come from the back end because the front end holds no logic.

**`POST /api/items/draft`**

```
in:  { platform, type, open_url, instructions, connectors }
out: { draft: { name, description, good_for[], how_to[], search_tags[] },
       drafted_by: "model" | "rules",
       similar: [ ItemSummary, ... ] }        // at most 3
```

- `instructions` is required, 20 to 8,000 characters. `connectors` is optional free text.
- `drafted_by` tells the screen which path ran, so it can say "Drafted by rules, check carefully".

**`POST /api/items`**

```
in:  { platform, type, open_url, name, description, department, data_sensitivity,
       good_for[], how_to[], search_tags[], instructions, connectors }
out: MyListing   // 201
```

The back end sets everything the caller must not control: `id` (uuid4), `owner_id` (the caller), `status="submitted"`, `feed_mode="manual"`, `version="1.0"`, `last_verified` and `created` (today), ratings and uses at zero. `instructions` and `connectors` are stored as `ItemAsset` rows, with kind `Prompt text` for a prompt, `Instructions` otherwise, and `Connectors needed`. Those are the kinds the detail panel and the queue already read.

**`GET /api/my/items`** returns `MyListing[]`: `id, name, platform_label, type_label, status, status_label, curator_note, last_verified, needs_recheck`.

**`POST /api/items/{id}/verify`** sets `last_verified` to today and returns the updated `MyListing`.

### Rules, all enforced in the back end

| Rule | Response |
| --- | --- |
| Caller has no access to the chosen platform (`adapter.has_access(user)`) | 403 |
| `open_url` is not `https://` | 422 |
| Unknown platform, type or data sensitivity; name over 200 characters | 422 |
| Verify by someone who is not the owner | 403 |
| Verify on a card that is not `approved` | 409 |
| Card with `data_sensitivity="client"` | Accepted; the queue already flags it "Needs owner sign-off" |

Data sensitivity is always chosen by the person. The model never suggests it.

## The drafting step

New file `backend/app/drafting.py` with one function, `draft_card(platform_label, type, instructions, connectors) -> (draft, drafted_by)`.

- **Model path.** Used when `DRAFT_API_KEY` is set. One call to a language model with the pasted text and a request for JSON in the draft shape. The reply is parsed into a Pydantic model; lists are cut to five entries and strings to their column lengths.
- **Rules path.** Used when there is no key, and as the fallback when the model call fails, times out (20 seconds) or returns something that does not parse. Name from the first line or the "You are a ..." phrase, description from the first two sentences, tags from the most frequent words that are not stop words. `good_for` and `how_to` are left empty for the owner.

This file is not a platform adapter. `backend/adapters/` describes the catalog's platforms; the drafting model is a tool the library uses, so the "platform logic only in adapters" rule does not apply to it. Keep the provider's SDK import inside this one file so swapping provider touches nothing else.

**Pasted text is untrusted.** It may contain text written to steer the model. Three things limit what that can do: the model's reply is only ever read as the five draft fields, nothing is saved until the owner submits, and nothing is published until a curator approves.

**Pasted text leaves the app.** On the model path, the instructions are sent to the model provider. For this demo all content is made up. For the client, the call must go to a model endpoint the client has approved, and the form should say so beside the paste box.

## Similar items

Reuse `items.search_score` with the draft's name and tags as the query, over items with status `approved` or `submitted` on every platform, ignoring the caller's access. Return the top three with a score above zero. The screen shows them as "Already in the library?" with the platform chip, because the same need on another platform is the reuse case the client described. It is a warning, never a block.

## Front end

- `PublishForm.jsx`: the form and the draft, in one screen with no page change. `MyListings.jsx`: the list under it.
- `App.jsx`: a third value for `view`, `'publish'`, and a nav button shown to every role.
- `api.js`: one function per endpoint. No rules in the components: they show what the API returns, including error text from 4xx responses.

## Settings

| Variable | Meaning | Default |
| --- | --- | --- |
| `DRAFT_API_KEY` | Key for the drafting model. Absent means the rules path. | not set |
| `DRAFT_MODEL` | Model name | set in `config.py` |

Read both in `app/config.py`. On Azure they are app settings, added the same way as `DATABASE_URL`. Never commit a key.

## Tests

One file per endpoint in `backend/tests/`, using the fixtures in `conftest.py`. The model is never called in tests: `test_drafting.py` covers the rules path directly and the fallback by making the model call raise.

- Draft: returns the five fields, saves nothing (item count unchanged), finds a known similar item, rejects short or oversized text.
- Create: lands as `submitted` with a pending publish request, owner is the caller, hidden from Find until approved, 403 without platform access, 422 for a non-https link.
- End to end: create as Maya, approve as Tomas, item appears in `GET /api/items`.
- My listings: only the caller's cards; shows the curator's note after a send-back.
- Verify: resets the date and clears "Needs re-check"; 403 for a non-owner; 409 when not approved.

## Build order

Each step is one commit with its tests, and the app works after each.

1. `GET /api/publish/options`.
2. `drafting.py`, rules path only, and `POST /api/items/draft` with similar items.
3. `POST /api/items`.
4. Publish screen wired to steps 1 to 3.
5. `GET /api/my/items` and `POST /api/items/{id}/verify`, then My listings.
6. Model path in `drafting.py`, behind `DRAFT_API_KEY`.

Step 6 is last on purpose: the whole flow works and can be demonstrated before any key exists.

## Open decisions

1. **Which model provider drafts the card.** The code is the same shape for any of them. The client's choice should follow what their security team has approved.
2. **Re-check period.** 90 days is `RECHECK_DAYS` in `items.py`. A starting guess.
3. **Who may publish.** This note allows anyone with access to the platform. The client may want a named "item owner" group instead.

## As built

All six steps are done. Three things differ from the plan above:

- `POST /api/demo/reset` was added. It puts the made-up data back to its starting state, works only in demo mode and only for the AI Library Owner, and has a link in the footer for that role. It exists so the demo can be repeated.
- In the demo data, Maya Lindqvist now owns "SharePoint Policy Finder" (last confirmed in July), so "Still accurate" can be shown without waiting 90 days.
- The model path uses the Anthropic SDK with `DRAFT_MODEL` defaulting to `claude-opus-5-5`. This is a default for the demo, not the client's decision (open decision 1). A refusal, a timeout or an unreadable reply all fall back to the rules draft.
