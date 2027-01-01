$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force .tools | Out-Null
New-Item -ItemType File -Force .tools/.gdignore | Out-Null
if (-not $env:AGE_GODOT) {
    $zip = '.tools/godot.zip'
    $sha = 'a7e86c1dcbf8a1846f5f26c3d35a2bdd222459b5fc74c52f13f4422941e38001'
    if (-not (Test-Path $zip) -or (Get-FileHash $zip).Hash -ne $sha) {
        Invoke-WebRequest 'https://github.com/godotengine/godot/releases/download/4.8-stable/Godot_v4.8-stable_win64.exe.zip' -OutFile $zip
    }
    if ((Get-FileHash $zip).Hash -ne $sha) { throw 'SHA256 mismatch' }
    Expand-Archive -Path $zip -DestinationPath .tools -Force
    $env:AGE_GODOT = "$PSScriptRoot\.tools\Godot_v4.8-stable_win64_console.exe"
}
python -m pip install --target .tools/python -r requirements.txt --upgrade
if ($LASTEXITCODE) { throw 'Dependency installation failed' }
& $env:AGE_GODOT --headless --path . --import
if ($LASTEXITCODE) { throw 'Import failed' }
& .\age.cmd test
exit $LASTEXITCODE
