#requires -Version 5.1
param([string]$Script = '', [switch]$NoOpen)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$branch = 'team/assets'
function Check-Git {
    if ($LASTEXITCODE -ne 0) { throw "Git a echoue ($LASTEXITCODE)." }
}
$current = & git -C $root branch --show-current
Check-Git
if ($current -ne $branch) { throw "Branche requise: $branch" }
$dirty = & git -C $root status --porcelain
Check-Git
if ($dirty) { throw 'Arbre de travail non propre. Aucun pull ni build effectue.' }
# Feedback commits may remain local while new workshop scripts arrive.
# Replay them without publishing them or creating merge commits.
& git -C $root fetch origin $branch
Check-Git
& git -C $root rebase FETCH_HEAD
if ($LASTEXITCODE -ne 0) {
    & git -C $root rebase --abort
    throw 'Rebase impossible: conflit Git. Les retours locaux sont conserves; aucun build effectue.'
}
$source = & git -C $root rev-parse HEAD
Check-Git
$exe = Join-Path $root 'vendor\blender\blender.exe'
if (!(Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Blender portable absent.' }
$scripts = Join-Path $root 'atelier\scripts'
$returns = Join-Path $root 'feedback\atelier'
if (!$Script) {
    $pending = @(Get-ChildItem -LiteralPath $scripts -Filter '*.py' -File | Where-Object {
        !(Test-Path -LiteralPath (Join-Path $returns ($_.BaseName + '\report.json')))
    })
    if ($pending.Count -eq 0) { Write-Host 'Aucun nouveau script.'; exit 0 }
    if ($pending.Count -ne 1) {
        $pending | ForEach-Object { Write-Host $_.BaseName }
        throw 'Plusieurs scripts en attente: indiquer le nom a pull_build_capture.'
    }
    $Script = $pending[0].BaseName
}
if ($Script.EndsWith('.py')) { $Script = $Script.Substring(0,$Script.Length-3) }
if ($Script -cnotmatch '^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$') { throw 'Identifiant de script invalide.' }
$scriptPath = Join-Path $scripts ($Script + '.py')
if (!(Test-Path -LiteralPath $scriptPath -PathType Leaf)) { throw 'Script introuvable.' }
& git -C $root ls-files --error-unmatch -- "atelier/scripts/$Script.py"
Check-Git
$feedback = Join-Path $returns $Script
if (Test-Path -LiteralPath (Join-Path $feedback 'report.json')) { throw 'Retour deja present. Utiliser un nouvel identifiant de revision.' }
$out = Join-Path $root ("outputs\atelier\" + $Script)
# An interrupted legacy launch can leave Blender alive. Do not race it.
$active = @(Get-CimInstance Win32_Process -Filter "Name = 'blender.exe'" | Where-Object {
    $_.CommandLine -and $_.CommandLine -like '*atelier_build.py*' -and $_.CommandLine -like "*$Script.py*"
})
if ($active.Count -gt 0) { throw 'Build Blender encore actif pour ce script. Ne pas lancer une seconde instance.' }
if (Test-Path -LiteralPath $out) {
    $recovery = Join-Path $root 'local\atelier-recovery'
    New-Item -ItemType Directory -Force -Path $recovery | Out-Null
    $saved = Join-Path $recovery ($Script + '-' + [guid]::NewGuid().ToString('N'))
    Move-Item -LiteralPath $out -Destination $saved
    Write-Host "Sortie interrompue conservee: $saved"
}
New-Item -ItemType Directory -Force -Path $out,$feedback | Out-Null
$runner = Join-Path $root 'src\atelier_build.py'
$log = Join-Path $out 'build.log'
$hash = (Get-FileHash -LiteralPath $scriptPath -Algorithm SHA256).Hash.ToLowerInvariant()
Write-Host "Execution locale approuvee: $Script.py | SHA256 $hash"
# Windows PowerShell 5.1 treats native stderr under *> as error records.
# Redirect at the process level; only the actual exit status decides success.
$stderr = Join-Path $out 'build.stderr.log'
$arguments = '--background --factory-startup --python-exit-code 1 --python "' + $runner + '" -- "' + $scriptPath + '" "' + $out + '" "' + $source + '"'
$process = Start-Process -FilePath $exe -ArgumentList $arguments -WorkingDirectory $root -RedirectStandardOutput $log -RedirectStandardError $stderr -NoNewWindow -Wait -PassThru
$code = $process.ExitCode
$report = Join-Path $out 'report.json'
if (!(Test-Path -LiteralPath $report)) {
    [ordered]@{schema=1;id=$Script;status='error';exit_code=$code;source_commit=$source;script_sha256=$hash;message='Blender termine sans rapport; consulter build.log et build.stderr.log locaux.'} |
        ConvertTo-Json | Set-Content -LiteralPath $report -Encoding UTF8
}
Copy-Item -LiteralPath $report -Destination $feedback
Get-ChildItem -LiteralPath $out -File -Filter '*.jpg' | ForEach-Object {
    if ($_.Length -lt 2000000) { Copy-Item -LiteralPath $_.FullName -Destination $feedback }
    else { Write-Warning "Image non publiee (>2 Mo): $($_.Name)" }
}
& git -C $root add -- "feedback/atelier/$Script"
Check-Git
& git -C $root commit -m $Script
Check-Git
Write-Host "Retour commite localement: $Script. Pour le transmettre: git push"
$blend = Join-Path $out ($Script + '.blend')
if ($code -eq 0 -and !$NoOpen -and (Test-Path -LiteralPath $blend)) {
    Start-Process -FilePath $exe -ArgumentList ('"' + $blend + '"')
}
if ($code -ne 0) { Write-Warning "Build en echec; rapport commite, log: $log"; exit 1 }
