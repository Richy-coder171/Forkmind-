# Codex Cognee Plugin setup

This setup is for Codex development memory only. It helps Codex remember ForkMind development context across Codex sessions. It does not replace the Cognee integration inside the ForkMind application.

Keep these datasets separate:

- Codex development dataset: `forkmind-codex-development`
- ForkMind application dataset: `forkmind-vegas-pay`

Important current-code note: ForkMind currently derives the VegasPay application dataset as `forkmind_vegaspay`. If the final application dataset must be exactly `forkmind-vegas-pay`, change that after the hackathon officially starts.

## Checked today

- `codex --version` works: `codex-cli 0.142.2`.
- `codex features list` works.
- `hooks` is listed as stable and enabled.
- `codex plugin --help` works.
- `codex plugin marketplace add --help` works.
- `codex plugin add --help` works.

No plugin marketplace was added today. No plugin was installed today. No API key was stored in a file.

## Commands to run after confirmation

```powershell
codex features enable hooks
codex plugin marketplace add topoteretes/cognee-integrations --ref main
codex plugin add cognee@cognee
```

## PowerShell launch environment

Use these environment variables for Codex development memory only:

```powershell
$env:COGNEE_PLUGIN_DATASET = "forkmind-codex-development"
$env:COGNEE_SESSION_ID = "forkmind-development"
$env:LLM_API_KEY = "YOUR_KEY"
codex
```

Do not store a real API key in this repository. Do not point Codex development memory at the ForkMind application dataset.

## Separation rule

- Codex Cognee Plugin memory: remembers development context for this coding assistant.
- ForkMind application Cognee memory: stores and recalls application memories for the ForkMind product workflow.
- These two memory systems must use separate datasets so development notes cannot pollute the demo/application memory graph.

