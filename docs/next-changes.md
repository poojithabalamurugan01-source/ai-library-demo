# AI Library: changes still to make

Written 13 December 2026. The app is live and works as it is. Nothing here is needed for the demo to run. Each change is independent, so they can be done in any order or skipped.

| # | Change | Effort | Needs from you | Risk to the demo |
| --- | --- | --- | --- | --- |
| 1 | Connect the card drafting to a real language model | 15 minutes | A Console account, a little credit, a key added on Azure | Low: falls back to the rules draft |
| 2 | "Pick your agent" publishing for platforms with an API, with one real agent | About 2 hours | A real agent created in a developer account, its key on Azure | Medium: new screen path |
| 3 | Sort and rank the list by ratings and use | About 1.5 hours | A decision on the formula | Low to medium: changes the order of the main list |
| 4 | In-app page instead of the placeholder page when opening a demo agent | 30 minutes | Nothing | Low |
| 5 | Styling pass | 1 hour | Your taste on the result | Low |
| 6 | Smaller fixes and clean-up | See below | See below | Low |

If time is short, the order I would do them in is 4, 1, 5, then 2, then 3.

## 1. Connect the drafting to a real language model

**Today.** "Draft the card" uses simple rules: it lifts a name and the first two sentences, and leaves "Good for" and "How to use it" empty. The model path is written and tested against a stand-in, but it has never called a real model.

**The change.** No code. Three steps on your side:

1. Create an account at the Claude Console (the developer platform, separate from the Claude subscription, which cannot be used for this). Add a small amount of prepaid credit and leave auto-reload off, so spending is capped at what you loaded.
2. Create an API key there.
3. On the Azure web app, add an app setting `DRAFT_API_KEY` with the key as its value. Optionally add `DRAFT_MODEL` set to `claude-haiku-5-5` to make each draft cost a fraction of a cent. The default is `claude-opus-5-5`, at roughly one or two cents a draft.

**How to tell it worked.** Draft a card on the live site. The yellow note changes from "Drafted by simple rules" to "Drafted by AI", and "Good for" and "How to use it" are filled in.

**Check before the demo.** Run three or four drafts with different instructions and read them. If a call fails or takes over 20 seconds, the form quietly uses the rules draft, so a wrong key shows up as the rules note, not as an error.

**Never** paste the key into chat or into code.

## 2. "Pick your agent" publishing, with one real agent

**Today.** Every platform uses the paste form, and every card is a "Manual listing". Each platform's adapter file has two empty functions, `list_items` and `fetch_item`, reserved for this.

**The change.** For a platform that has an API, the Publish form's first step becomes "choose your agent" instead of "paste what you built".

- The API tells the form which platforms have a live feed. `GET /api/publish/options` gains a field per platform, for example `source: "live"` or `"manual"`.
- New endpoint `GET /api/publish/agents?platform=claude` returns the agents the adapter's `list_items` finds: id, name, description, instructions, link.
- On the form, choosing a live platform shows that list. Picking one fills in the link and instructions and goes straight to the draft step. Choosing M365 Copilot shows today's paste form unchanged.
- Cards saved this way get `feed_mode = "live"`, show "Live feed" on the detail page, and are never tagged "Needs re-check".
- Department, data sensitivity, the similar-items warning and curator approval stay exactly as they are.

**Where the code goes.** The platform call goes only in `backend/adapters/claude.py`. The key is read in `config.py` from an app setting, for example `CLAUDE_FEED_API_KEY`. Tests use a stand-in for the platform, as the drafting tests do.

**Needs from you.** A developer account with one or two real agents created in it, and its key added on Azure.

**Limits to say out loud.**

- One key sees every agent in the account, not "my agents". Showing only the caller's own agents needs each person's sign-in passed through to the platform.
- A real agent's link opens only for people with access to that account. Keep the made-up catalog and add the real agent alongside it, so the interviewers do not land on a sign-in page.
- Whether ChatGPT offers the same kind of list for custom GPTs is not checked. Verify before promising it. If it does not, ChatGPT stays on the paste form like Copilot.
- An alternative design is to pull every agent in automatically and let the curator choose which to feature. That is the client's decision.

## 3. Sorting and ranking by ratings and use

**Done on 13 December 2026, in its simplest form.** `GET /api/items` takes `sort` (`relevance`, `rating`, `most_used`, `newest`) and the list has a sort control. Ratings use a Bayesian average: each item counts as if it also had 10 ratings at the library average. The default order is best match, then curator picks, then a blended score (Bayesian rating plus one point per tenfold increase in use). Not built: the boost for new items and the penalty for cards that need a re-check. The weights are a starting point for the client to adjust.

**Today.** The list is ordered by how well an item matches the search, then curator's picks, then number of uses. There is no sort control.

**You decided on 12 December not to build this**, because the client said they were still working it out. It is listed here so it is ready if that changes.

**The change, in two parts.**

- **A sort control.** `GET /api/items` gains `sort`, with values such as `relevance` (default), `rating`, `most_used` and `newest`. The Find panel gets a row of pills for it. All ordering stays in the back end.
- **A blended score for the default order.** A single number per item made of:
  - the rating, pulled toward the library average when an item has few ratings, so one 5-star review does not beat fifty 4.6-star reviews;
  - use, counted on a scale that flattens out, so a heavily used item does not bury everything else;
  - a small boost for new items, so they can be found at all;
  - a penalty for cards that need a re-check.

**Needs from you.** The weights are a judgement call. Start with a simple version, show the client the order it produces on their own data, and adjust. Do not present the formula as settled.

**Tests.** One test per sort value, and one showing an item with a single 5-star rating ranks below a well-reviewed item.

## 4. In-app page when opening a demo agent

**Done on 13 December 2026.** Made-up items open `/?opening=<id>`, a page inside the library.

**Today.** Clicking "Open" on a made-up agent opens `example.com`, a public placeholder page with text in several languages. It looks broken in a demo.

**The change.** Point the demo items' links at a page inside the app that says where the item would open, for example "This is where Contract Clause Checker would open in M365 Copilot", with its name and platform. Real cards with real links are unaffected.

## 5. Styling pass

Requested on 13 December and not started. Scope: spacing, type sizes and card styling on Find, the detail page, the review queue and the Publish screen. No change to behaviour, wording or layout structure. Check each screen in the browser afterwards, on a laptop-sized window, since that is what the demo will use.

## 6. Smaller fixes and clean-up

**In the app**

- **Reset returned nothing once.** The first "Reset demo data" call on the live site came back empty and did nothing. The next three worked in under a second. Cause not found. Worth reproducing after the site has been asleep.
- **"All" appears as a department** in the Publish form's list, because one seed item uses it. Remove it from the choices.
- **A sent-back card cannot be edited and resubmitted.** The owner sees the curator's note in My listings but has to submit a new card. Left out of the first version on purpose.
- **Say on the form that pasted text is sent to a model provider** once change 1 is on. The design note calls for this beside the paste box.
- **Real sign-in.** The demo role switcher stands in for Entra ID sign-in. Out of scope for the demo.

**Before the demo**

- Click through the live site once yourself, including the Publish tab. It was tested through the API on the live site and in the browser only on your laptop.
- Open the site a few minutes early. The free plan and free database go to sleep, and the first load can take 15 to 20 seconds or more.
- Reset the demo data just before presenting, as the AI Library Owner.

**After the demo**

- In Azure, check Cost analysis shows $0.00, then delete the `rg-ai-library-demo` resource group in your personal account to remove everything.
- Delete the leftover `rg-ai-library-demo` resource group in the work account.
- If you keep the app, reset the publish profile, since its contents were shared in a chat.
