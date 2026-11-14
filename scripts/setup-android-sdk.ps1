# Install Android command-line tools and the SDK packages required by this project.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup-android-sdk.ps1
param(
    [string]$SdkRoot = $(if ($env:ANDROID_HOME) { $env:ANDROID_HOME } elseif ($env:ANDROID_SDK_ROOT) { $env:ANDROID_SDK_ROOT } else { Join-Path $env:LOCALAPPDATA "Android\Sdk" }),
    [string]$CommandLineToolsUrl = "https://dl.google.com/android/repository/commandlinetools-win-11076708_latest.zip"
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

# sdkmanager needs a valid JAVA_HOME; the environment value may point to the wrong folder
$jdkCandidates = @()
if ($env:JAVA_HOME) {
    $jdkCandidates += $env:JAVA_HOME
    $jdkCandidates += (Split-Path $env:JAVA_HOME -Parent)
}
$jdkCandidates += "D:\.java21"
$jdkCandidates += (Join-Path $env:LOCALAPPDATA "Programs\Android Studio\jbr")
$jdkCandidates += "C:\Program Files\Android\Android Studio\jbr"
$jdk = $jdkCandidates | Where-Object { $_ -and (Test-Path (Join-Path $_ "bin\java.exe")) } | Select-Object -First 1
if (-not $jdk) { throw "No JDK found. Install JDK 21 or Android Studio first." }
$env:JAVA_HOME = $jdk

$sdkManager = Join-Path $SdkRoot "cmdline-tools\latest\bin\sdkmanager.bat"

if (-not (Test-Path $sdkManager)) {
    Write-Host "Downloading Android command-line tools..."
    New-Item -ItemType Directory -Force -Path $SdkRoot | Out-Null
    $zip = Join-Path $env:TEMP "android-commandlinetools.zip"
    $extract = Join-Path $env:TEMP "android-commandlinetools"
    if (Test-Path $extract) { Remove-Item $extract -Recurse -Force }
    if (-not (Test-Path $zip) -or (Get-Item $zip).Length -lt 50MB) {
        Invoke-WebRequest -Uri $CommandLineToolsUrl -OutFile $zip -UseBasicParsing
    }
    Expand-Archive -Path $zip -DestinationPath $extract -Force

    $source = Join-Path $extract "cmdline-tools"
    $target = Join-Path $SdkRoot "cmdline-tools\latest"
    if (Test-Path $target) { Remove-Item $target -Recurse -Force }
    New-Item -ItemType Directory -Force -Path (Split-Path $target -Parent) | Out-Null
    Move-Item -Path $source -Destination $target
}

Write-Host "Accepting SDK licenses..."
$answers = 1..60 | ForEach-Object { "y" }
$answers | & $sdkManager --licenses | Out-Null

Write-Host "Installing platform-tools, platform 36 and build-tools 36.0.0..."
& $sdkManager "platform-tools" "platforms;android-36" "build-tools;36.0.0"

[Environment]::SetEnvironmentVariable("ANDROID_HOME", $SdkRoot, "User")
[Environment]::SetEnvironmentVariable("ANDROID_SDK_ROOT", $SdkRoot, "User")

$platformTools = Join-Path $SdkRoot "platform-tools"
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($userPath -notlike "*$platformTools*") {
    [Environment]::SetEnvironmentVariable("Path", "$userPath;$platformTools", "User")
}

$localProperties = Join-Path (Split-Path $PSScriptRoot -Parent) "android\local.properties"
"sdk.dir=$($SdkRoot -replace '\\', '/')" | Set-Content -Path $localProperties -Encoding ASCII

Write-Host ""
Write-Host "Android SDK ready: $SdkRoot"
Write-Host "local.properties: $localProperties"
Write-Host "adb: $(Join-Path $platformTools 'adb.exe')"
