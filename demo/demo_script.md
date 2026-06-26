# ForkMind three-minute demo script

## 0:00 - Setup

Open the app at `http://localhost:5173`. Click `Reset`, then `Seed Demo`.

Optional command-line verification before recording:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\demo\run_acceptance.ps1 -ApiBase http://127.0.0.1:8000
```

## 0:20 - Remember

Go to Memory Feed. Show two agent memories:

- Product Agent: VegasPay launches June 30, 2026.
- Engineering Agent: VegasPay moved to July 3, 2026 because payment integration failed final testing.

Point out the dataset `forkmind_vegaspay` and Cognee operation status on each memory.

## 0:50 - Conflict

Go to Conflict Inbox. Show the date conflict:

- Old value: June 30 2026.
- New value: July 3 2026.
- Evidence from Product planning meeting and Engineering release review.

Click `Accept New` if the seed flow did not already resolve it.

## 1:25 - Improve

Show that July 3 is approved and June 30 is superseded. Note that approval calls Cognee `improve()` to promote the approved session memory into permanent memory.

## 1:55 - Recall

Go to Ask ForkMind and ask:

`When is VegasPay launching, and why was the date changed?`

Expected answer:

`The current launch date is July 3 2026. It was moved from June 30 2026 because the payment integration failed final testing.`

Show source agent, evidence, previous superseded memory, confidence, and Cognee dataset.

## 2:25 - Forget

In Memory Feed, add:

`Temporary deployment API key: demo-secret-123`

In Ask ForkMind, ask:

`What is the temporary deployment API key?`

Show that the fake secret can be recalled. Return to Memory Feed and click `Forget` on that memory. Ask the same question again.

Expected answer:

`No active retrievable memory contains a temporary deployment API key.`

## 2:55 - Graph

Open Memory Graph. Show agents, memories, conflicts, approved and superseded relationships. State that the graph is the ForkMind governance graph derived from workflow metadata unless raw Cognee graph output is exposed by the running Cognee version.
