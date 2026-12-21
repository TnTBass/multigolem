$ErrorActionPreference = 'Stop'

$testRoot = Join-Path ([System.IO.Path]::GetTempPath()) ('multigolem-modrinth-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $testRoot | Out-Null
$previousToken = $env:MODRINTH_TOKEN

try {
    $env:MODRINTH_TOKEN = 'test-placeholder'
    New-Item -ItemType Directory (Join-Path $testRoot 'scripts'), (Join-Path $testRoot 'docs') | Out-Null
    Copy-Item (Join-Path $PSScriptRoot 'upload-modrinth.ps1') (Join-Path $testRoot 'scripts')
    Copy-Item (Join-Path $PSScriptRoot '../docs/modrinth-listing.md') (Join-Path $testRoot 'docs')
    Set-Content (Join-Path $testRoot 'test.jar') 'fixture'
    Set-Content (Join-Path $testRoot 'notes.md') '- Fabric release notes.'

    $calls = [System.Collections.Generic.List[string]]::new()
    $version = '0.8.2+mc26.3'

    function Invoke-RestMethod {
        param($Uri, $Headers, $Method = 'GET', $ContentType, $Body)

        if ($Uri -eq 'https://api.modrinth.com/v2/project/multigolem') {
            $calls.Add("$Method project")
            if ($Method -eq 'GET') { return @{ id = 'fixture-id' } }
            if ($Method -eq 'PATCH') { return }
        }
        if ($Method -eq 'GET' -and $Uri -eq 'https://api.modrinth.com/v2/project/fixture-id/version') {
            $calls.Add('GET versions')
            if ($lookupFails) { throw 'Mocked version lookup failure' }
            return $projectVersions
        }
        throw "Unexpected Modrinth request: $Method $Uri"
    }

    function Invoke-TestCurl {
        if ($args[2] -ne 'POST' -or $args[3] -ne 'https://api.modrinth.com/v2/version') {
            throw "Unexpected curl arguments: $args"
        }
        $calls.Add('POST version')
        $metadata = Get-Content -Raw (Join-Path $testRoot 'build/modrinth-upload/modrinth-version-data.json') | ConvertFrom-Json
        if ($metadata.version_number -ne $version -or ($metadata.loaders -join ',') -ne 'fabric' -or
            $metadata.changelog -ne '- Fabric release notes.') {
            throw 'Upload did not preserve the selected version, loader, and notes.'
        }
        $global:LASTEXITCODE = 0
        return '{"id":"new-version","status":"listed"}'
    }

    function Assert-Calls($expected) {
        $actual = $calls -join ', '
        if ($actual -ne $expected) {
            throw "Expected calls [$expected], got [$actual]."
        }
        $calls.Clear()
    }

    Set-Alias -Name curl -Value Invoke-TestCurl
    Set-Alias -Name curl.exe -Value Invoke-TestCurl
    $uploader = Join-Path $testRoot 'scripts/upload-modrinth.ps1'
    $uploadArgs = @{
        Loader = 'fabric'; Version = $version
        JarPath = 'test.jar'; ChangelogPath = 'notes.md'
    }

    $lookupFails = $false
    $projectVersions = @(
        @{ id = 'other-loader'; version_number = $version; loaders = @('neoforge') }
        @{ id = 'other-version'; version_number = '0.8.1+mc26.3'; loaders = @('fabric') }
    )
    & $uploader @uploadArgs -SkipDescriptionSync | Out-Null
    Assert-Calls 'GET project, GET versions, POST version'

    & $uploader @uploadArgs | Out-Null
    Assert-Calls 'GET project, GET versions, PATCH project, POST version'

    $projectVersions += @{ id = 'same-version-loader'; version_number = $version; loaders = @('fabric') }
    & $uploader @uploadArgs -SkipDescriptionSync | Out-Null
    Assert-Calls 'GET project, GET versions'

    & $uploader @uploadArgs -SyncDescriptionOnly | Out-Null
    Assert-Calls 'GET project, PATCH project'

    $lookupFails = $true
    try {
        & $uploader @uploadArgs -SkipDescriptionSync | Out-Null
        throw 'Expected the uploader to stop when version lookup fails.'
    } catch {
        if ($_.Exception.Message -ne 'Mocked version lookup failure') { throw }
    }
    Assert-Calls 'GET project, GET versions'
    Write-Host 'Modrinth description sync, duplicate detection, and lookup failure checks passed.'
} finally {
    $env:MODRINTH_TOKEN = $previousToken
    Remove-Item -Recurse -LiteralPath $testRoot
}
