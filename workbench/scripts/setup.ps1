param([string]$Python = "python", [switch]$WithAcp)
$ErrorActionPreference = "Stop"
$projectDir = (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path
Push-Location $projectDir
try {
    $revision = "be4ba4755bf1b52220f25e13b2293b5956590070"
    $remote = "https://github.com/aiming-lab/AutoResearchClaw.git"
    $checkout = ".local/upstream"
    if (!(Test-Path -LiteralPath $checkout)) {
        New-Item -ItemType Directory -Force -Path .local | Out-Null
        git init $checkout
        if ($LASTEXITCODE) { throw "Git initialization failed" }
        git -C $checkout remote add origin $remote
        if ($LASTEXITCODE) { throw "Could not set upstream remote" }
    }
    $origin = git -C $checkout remote get-url origin
    if ($LASTEXITCODE -or $origin -ne $remote) { throw "Unexpected source remote in .local/upstream" }
    $null = git -C $checkout rev-parse --verify -q HEAD
    if ($LASTEXITCODE) {
        git -C $checkout fetch --depth 1 origin $revision
        if ($LASTEXITCODE) { throw "Pinned revision could not be fetched" }
        git -C $checkout checkout --detach FETCH_HEAD
        if ($LASTEXITCODE) { throw "Pinned revision could not be checked out" }
    }
    $actual = git -C $checkout rev-parse HEAD
    if ($LASTEXITCODE -or $actual -ne $revision) { throw "Existing upstream directory does not match the pinned revision" }
    $changed = git -C $checkout status --porcelain --untracked-files=normal
    if ($LASTEXITCODE -or $changed) { throw "The upstream checkout contains local changes" }
    $venvPython = ".local/workbench-venv/Scripts/python.exe"
    if (!(Test-Path -LiteralPath $venvPython)) {
        & $Python -m venv .local/workbench-venv
        if ($LASTEXITCODE) { throw "Create an isolated Python 3.12 environment with -Python <interpreter>" }
    }
    & $venvPython -c "import pathlib,sys; assert sys.version_info[:2]==(3,12) and pathlib.Path(sys.prefix).resolve()==pathlib.Path('.local/workbench-venv').resolve()"
    if ($LASTEXITCODE) { throw "This lock was verified with project-local CPython 3.12" }
    & $venvPython -m pip --disable-pip-version-check --retries 0 install -r workbench/requirements.lock.txt
    if ($LASTEXITCODE) { throw "Locked dependency installation failed" }
    & $venvPython -m pip --disable-pip-version-check --retries 0 install --no-deps -e $checkout
    if ($LASTEXITCODE) { throw "Upstream installation failed" }
    & $venvPython -m pip check
    if ($LASTEXITCODE) { throw "Dependency check failed" }
    & .local/workbench-venv/Scripts/researchclaw.exe validate --config workbench/config/config.researchclaw.yaml
    if ($LASTEXITCODE) { throw "Config validation failed" }
    if ($WithAcp) {
        $toolDir = ".local/acp-tools"
        New-Item -ItemType Directory -Force -Path $toolDir | Out-Null
        Copy-Item -LiteralPath workbench/config/acp/package.json, workbench/config/acp/pnpm-lock.yaml -Destination $toolDir
        pnpm --dir $toolDir --config.fetch-retries=0 install --frozen-lockfile --ignore-scripts --no-optional
        if ($LASTEXITCODE) { throw "Local ACP installation failed" }
        & "$toolDir/node_modules/.bin/acpx.cmd" --version
        if ($LASTEXITCODE) { throw "acpx CLI check failed" }
    }
} finally {
    Pop-Location
}
