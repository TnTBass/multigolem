param(
    [string] $Slug = "multigolem",
    [ValidateSet("fabric", "neoforge")]
    [string] $Loader = "fabric",
    [string] $Version = "",
    [string] $JarPath = "",
    [string] $ChangelogPath = "",
    [switch] $SyncDescriptionOnly,
    [switch] $SkipDescriptionSync
)

$ErrorActionPreference = "Stop"

$token = $env:MODRINTH_TOKEN
if ([string]::IsNullOrWhiteSpace($token)) {
    throw "MODRINTH_TOKEN is not set."
}

$root = Split-Path -Parent $PSScriptRoot
if ([string]::IsNullOrWhiteSpace($Version)) {
    $gradleProperties = Get-Content -LiteralPath (Join-Path $root "gradle.properties")
    $Version = ($gradleProperties | Where-Object { $_ -like "mod_version=*" } | Select-Object -First 1) -replace "^mod_version=", ""
}

if ([string]::IsNullOrWhiteSpace($Version)) {
    if (!$SyncDescriptionOnly) {
        throw "Version was not provided and could not be read from gradle.properties."
    }
}

if ([string]::IsNullOrWhiteSpace($JarPath)) {
    $JarPath = "$Loader/build/libs/multigolem-$Loader-$Version.jar"
}

$minecraftVersion = $Version -replace "^.*\+mc", ""
$displayVersion = $Version -replace "\+mc.*$", ""
$uploadDir = Join-Path $root "build/modrinth-upload"
$versionDataPath = Join-Path $uploadDir "modrinth-version-data.json"
New-Item -ItemType Directory -Force -Path $uploadDir | Out-Null
$curl = if ($IsWindows) { "curl.exe" } else { "curl" }

function Get-Changelog {
    param(
        [string] $Version,
        [string] $Path
    )

    if (![string]::IsNullOrWhiteSpace($Path)) {
        $resolvedPath = Join-Path $root $Path
        if (Test-Path -LiteralPath $resolvedPath) {
            $content = ((Get-Content -Raw -LiteralPath $resolvedPath) ?? "").Trim()
            if (![string]::IsNullOrWhiteSpace($content)) {
                return $content
            }
        }
    }

    $lines = Get-Content -LiteralPath (Join-Path $root "CHANGELOG.md")
    $capturing = $false
    $captured = New-Object System.Collections.Generic.List[string]
    $escapedVersion = [regex]::Escape($Version)
    $sectionPattern = "^##\s+$escapedVersion(\s+[-–—]\s+.*)?$"
    foreach ($line in $lines) {
        if ($line -match $sectionPattern) {
            $capturing = $true
            continue
        }

        if ($capturing -and $line -like "## *") {
            break
        }

        if ($capturing) {
            $captured.Add($line)
        }
    }

    $changelog = ($captured -join "`n").Trim()
    if ([string]::IsNullOrWhiteSpace($changelog)) {
        return "MultiGolem $Version"
    }

    return $changelog
}

# Resolve the slug to a base62 project ID — the version creation endpoint
# does not accept slugs containing characters outside base62 (e.g. '-').
$headers = @{
    "Authorization" = $token
    "User-Agent" = "TnTBass/multigolem Modrinth upload"
    "Accept" = "application/json"
}
$project = Invoke-RestMethod `
    -Uri "https://api.modrinth.com/v2/project/$Slug" `
    -Headers $headers
if ($null -eq $project -or [string]::IsNullOrWhiteSpace($project.id)) {
    throw "Could not resolve Modrinth project '$Slug' to an ID. Check that the project exists and the slug is correct."
}
$projectId = $project.id

if (!$SyncDescriptionOnly) {
    $projectVersions = Invoke-RestMethod `
        -Uri "https://api.modrinth.com/v2/project/$projectId/version" `
        -Headers $headers
    foreach ($existingVersion in $projectVersions) {
        if ($existingVersion.version_number -ceq $Version -and $existingVersion.loaders -contains $Loader) {
            Write-Host "MultiGolem $Version already exists on Modrinth for $Loader (version $($existingVersion.id))."
            return
        }
    }
}

if (!$SkipDescriptionSync) {
    # Sync the project description from docs/modrinth-listing.md.
    $listingDoc = Join-Path $root "docs/modrinth-listing.md"
    if (Test-Path -LiteralPath $listingDoc) {
        $listingContent = (Get-Content -Raw -LiteralPath $listingDoc) -replace "`r`n", "`n"
        $descMatch = [regex]::Match($listingContent, '## Project Description\n+````markdown\n([\s\S]*?)````')
        if ($descMatch.Success) {
            $descBody = $descMatch.Groups[1].Value.TrimEnd()
            $descPayload = [System.Text.Encoding]::UTF8.GetBytes((@{ body = $descBody } | ConvertTo-Json -Depth 2))
            try {
                Invoke-RestMethod `
                    -Uri "https://api.modrinth.com/v2/project/$Slug" `
                    -Method PATCH `
                    -Headers $headers `
                    -ContentType "application/json" `
                    -Body $descPayload | Out-Null
                Write-Host "[MultiGolem] Synced Modrinth project description from docs/modrinth-listing.md."
            } catch {
                Write-Warning "[MultiGolem] Failed to sync Modrinth project description: $_"
            }
        } else {
            Write-Warning "[MultiGolem] Could not find '## Project Description' block in docs/modrinth-listing.md — description not synced."
        }
    } else {
        Write-Warning "[MultiGolem] docs/modrinth-listing.md not found — Modrinth project description was not synced."
    }
}

if ($SyncDescriptionOnly) {
    [pscustomobject]@{
        ProjectSlug = $Slug
        ProjectUrl = "https://modrinth.com/mod/$Slug"
        DescriptionSynced = $true
    } | ConvertTo-Json -Depth 4
    return
}

$dependencies = @()
if ($Loader -eq "fabric") {
    $dependencies += @{
        project_id = "P7dR8mSH"
        version_id = $null
        file_name = $null
        dependency_type = "required"
    }
}

$versionData = @{
    name = "MultiGolem $displayVersion for Minecraft $minecraftVersion"
    version_number = $Version
    changelog = Get-Changelog -Version $Version -Path $ChangelogPath
    dependencies = $dependencies
    game_versions = @($minecraftVersion)
    version_type = "release"
    loaders = @($Loader)
    featured = $true
    status = "listed"
    project_id = $projectId
    file_parts = @("file")
    primary_file = "file"
} | ConvertTo-Json -Depth 10
$versionData | Set-Content -LiteralPath $versionDataPath -Encoding UTF8

$jar = Get-Item -LiteralPath (Join-Path $root $JarPath)

$versionResponse = & $curl -sS `
    -X POST "https://api.modrinth.com/v2/version" `
    -H "Authorization: $token" `
    -H "User-Agent: TnTBass/multigolem Modrinth upload" `
    -H "Accept: application/json" `
    -F "data=<$versionDataPath;type=application/json" `
    -F "file=@$($jar.FullName)"

if ($LASTEXITCODE -ne 0) {
    throw "curl failed while creating Modrinth version."
}

$modrinthVersion = $versionResponse | ConvertFrom-Json
if ($modrinthVersion.error) {
    throw "Modrinth version creation failed: $($modrinthVersion.error): $($modrinthVersion.description)"
}

[pscustomobject]@{
    ProjectSlug = $Slug
    ProjectUrl = "https://modrinth.com/mod/$Slug"
    VersionId = $modrinthVersion.id
    VersionNumber = $modrinthVersion.version_number
    VersionStatus = $modrinthVersion.status
    VersionUrl = "https://modrinth.com/mod/$Slug/version/$($modrinthVersion.id)"
} | ConvertTo-Json -Depth 4
