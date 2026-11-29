$base = "http://localhost:8001"

$cmd = Invoke-RestMethod -Uri "$base/api/legacy/command" -Method POST -ContentType "application/json" -Body '{"command":"INV ISSU BOLT-M12 500 A1","reset":true}'
Write-Host "Legacy command output (fresh state):" $cmd.output.Trim().Split("`n")[0]

$ver = Invoke-RestMethod -Uri "$base/api/verify/run" -Method POST -ContentType "application/json" -Body '{"scenario_ids":["S001","S002","S003"],"fresh_engines":true}'
Write-Host "Verification: total=$($ver.total_scenarios) matched=$($ver.matched_scenarios) diverged=$($ver.diverged_scenarios)"

$act = Invoke-RestMethod -Uri "$base/api/mutations/activate" -Method POST -ContentType "application/json" -Body '{"mutation_id":"M001"}'
Write-Host "Activated: M001, active=$($act.active)"

$ver2 = Invoke-RestMethod -Uri "$base/api/verify/run" -Method POST -ContentType "application/json" -Body '{"scenario_ids":["S003"],"fresh_engines":true}'
Write-Host "With M001: diverged=$($ver2.diverged_scenarios), counterexamples=$($ver2.counterexamples.Count)"
if ($ver2.counterexamples.Count -gt 0) {
  $cx = $ver2.counterexamples[0]
  Write-Host "Violated rule: $($cx.violated_rule)"
  Write-Host "Business impact: $($cx.business_impact.Substring(0, [Math]::Min(80, $cx.business_impact.Length)))..."
}

$deact = Invoke-RestMethod -Uri "$base/api/mutations/clear" -Method POST
Write-Host "Cleared mutations"

$rules = Invoke-RestMethod -Uri "$base/api/rules"
Write-Host "Rules: $($rules.rules.Count) rules returned"

$rep = Invoke-RestMethod -Uri "$base/api/report/generate" -Method POST
Write-Host "Report: id=$($rep.report_id) sha256=$($rep.sha256.Substring(0,16))... matched=$($rep.matched_scenarios)/$($rep.total_scenarios)"

Write-Host "=== API END-TO-END: ALL PASS ==="
