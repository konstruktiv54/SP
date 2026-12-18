param([string]$Work, [string]$PromptFile, [string]$Out, [switch]$Images)
$utf8 = [Text.UTF8Encoding]::new($false); $OutputEncoding = $utf8; [Console]::OutputEncoding = $utf8
$codex = (Get-Command codex -ErrorAction SilentlyContinue).Source
if (-not $codex) { $codex = Join-Path $env:APPDATA 'npm\codex.cmd' }
$a = @()
if ($Images) { Get-ChildItem $Work -Filter *.png | Sort-Object Name | ForEach-Object { $a += @('-i', $_.FullName) } }
$a += @('-C', $Work, '-s', 'read-only', '-c', 'approval_policy="never"', '-c', 'windows.sandbox="unelevated"', '--ignore-user-config', '--skip-git-repo-check', '--ephemeral', '-o', $Out, '-')
$t0 = Get-Date
[IO.File]::ReadAllText($PromptFile, $utf8) | & $codex exec @a 2>&1 | ForEach-Object { "$_" } | Out-File ($Out + '.log') -Encoding utf8
"{0}: код {1}, {2:N0} с, {3} байт" -f (Split-Path $Out -Leaf), $LASTEXITCODE, ((Get-Date) - $t0).TotalSeconds, $(if (Test-Path $Out) { (Get-Item $Out).Length } else { 0 })
