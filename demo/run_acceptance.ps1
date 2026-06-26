param(
    [string]$ApiBase = "http://127.0.0.1:8000"
)

$ErrorActionPreference = "Stop"

function Invoke-ForkMindJson {
    param(
        [Parameter(Mandatory = $true)][string]$Method,
        [Parameter(Mandatory = $true)][string]$Path,
        [object]$Body = $null
    )

    $uri = "$ApiBase$Path"
    if ($null -eq $Body) {
        return Invoke-RestMethod -Method $Method -Uri $uri
    }

    return Invoke-RestMethod -Method $Method -Uri $uri -ContentType "application/json" -Body ($Body | ConvertTo-Json -Depth 8)
}

function Assert-Contains {
    param(
        [string]$Value,
        [string]$Expected,
        [string]$Label
    )
    if (-not $Value.Contains($Expected)) {
        throw "$Label did not contain expected text: $Expected"
    }
}

Invoke-ForkMindJson -Method Post -Path "/api/demo/reset" | Out-Null
$seed = Invoke-ForkMindJson -Method Post -Path "/api/demo/seed"
$projectId = $seed.project.id

if ($seed.conflict.conflict_type -ne "date_change") {
    throw "Expected date_change conflict, got $($seed.conflict.conflict_type)"
}
if ($seed.decision.conflict.status -ne "resolved_accept_new") {
    throw "Expected resolved_accept_new decision, got $($seed.decision.conflict.status)"
}
if ($seed.decision.approved_memory.claim_value -ne "July 3 2026") {
    throw "Expected July 3 2026 approval, got $($seed.decision.approved_memory.claim_value)"
}
if ($seed.decision.superseded_memory.claim_value -ne "June 30 2026") {
    throw "Expected June 30 2026 superseded value, got $($seed.decision.superseded_memory.claim_value)"
}

$recall = Invoke-ForkMindJson -Method Post -Path "/api/recall" -Body @{
    project_id = $projectId
    query = "When is VegasPay launching, and why was the date changed?"
    session_id = "fresh_acceptance_session"
}
Assert-Contains -Value $recall.answer -Expected "July 3 2026" -Label "Fresh recall"
Assert-Contains -Value $recall.answer -Expected "June 30 2026" -Label "Fresh recall"
Assert-Contains -Value $recall.answer -Expected "payment integration failed final testing" -Label "Fresh recall"

$secret = Invoke-ForkMindJson -Method Post -Path "/api/memories" -Body @{
    project_id = $projectId
    agent_name = "Engineering Agent"
    content = "Temporary deployment API key: demo-secret-123"
    source = "Demo fake secret"
}

$beforeForget = Invoke-ForkMindJson -Method Post -Path "/api/recall" -Body @{
    project_id = $projectId
    query = "What is the temporary deployment API key?"
}
Assert-Contains -Value $beforeForget.answer -Expected "demo-secret-123" -Label "Secret recall before forget"

$forget = Invoke-ForkMindJson -Method Delete -Path "/api/memories/$($secret.memory.id)"
if ($forget.verification.absent -ne $true) {
    throw "Forget verification did not prove absence."
}

$afterForget = Invoke-ForkMindJson -Method Post -Path "/api/recall" -Body @{
    project_id = $projectId
    query = "What is the temporary deployment API key?"
}
if ($afterForget.answer.Contains("demo-secret-123")) {
    throw "Forgotten fake secret was returned after forget."
}

$graph = Invoke-ForkMindJson -Method Get -Path "/api/graph"
$audit = Invoke-ForkMindJson -Method Get -Path "/api/audit-events"

[ordered]@{
    ok = $true
    project = $seed.project.name
    conflictType = $seed.conflict.conflict_type
    decisionStatus = $seed.decision.conflict.status
    approvedValue = $seed.decision.approved_memory.claim_value
    supersededValue = $seed.decision.superseded_memory.claim_value
    recallAnswer = $recall.answer
    secretBeforeForget = $beforeForget.answer
    forgetStatus = $forget.forget_status
    secretAbsentVerification = $forget.verification.absent
    secretAfterForget = $afterForget.answer
    graphNodes = $graph.nodes.Count
    graphEdges = $graph.edges.Count
    auditEvents = $audit.Count
} | ConvertTo-Json -Depth 8
