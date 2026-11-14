# Build a signed release APK using an external keystore, optionally install it.
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build-android-release.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build-android-release.ps1 -Install
param(
    [string]$KeystoreProperties = "D:\keys\keystore.properties",
    [switch]$Install
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path $PSScriptRoot -Parent
$androidDir = Join-Path $projectRoot "android"

if (-not (Test-Path $KeystoreProperties)) {
    throw "Keystore properties not found: $KeystoreProperties. Run scripts\generate-android-keystore.ps1 first."
}
$signing = ConvertFrom-StringData (Get-Content $KeystoreProperties -Raw)

# Resolve a JDK that actually contains bin\java.exe
$jdkCandidates = @()
if ($env:JAVA_HOME) {
    $jdkCandidates += $env:JAVA_HOME
    $jdkCandidates += (Split-Path $env:JAVA_HOME -Parent)
}
$jdkCandidates += "D:\.java21"
$jdkCandidates += (Join-Path $env:LOCALAPPDATA "Programs\Android Studio\jbr")
$jdkCandidates += "C:\Program Files\Android\Android Studio\jbr"
$jdk = $jdkCandidates | Where-Object { $_ -and (Test-Path (Join-Path $_ "bin\java.exe")) } | Select-Object -First 1
if (-not $jdk) { throw "No JDK found. Install JDK 21 or Android Studio." }
$env:JAVA_HOME = $jdk

# Resolve the Android SDK from android/local.properties or default location
$sdk = $env:ANDROID_HOME
$localProperties = Join-Path $androidDir "local.properties"
if (Test-Path $localProperties) {
    $line = Get-Content $localProperties | Where-Object { $_ -like "sdk.dir=*" } | Select-Object -First 1
    if ($line) { $sdk = ($line -replace "^sdk.dir=", "") -replace "/", "\" }
}
if (-not $sdk) { $sdk = Join-Path $env:LOCALAPPDATA "Android\Sdk" }
if (-not (Test-Path $sdk)) { throw "Android SDK not found: $sdk. Run scripts\setup-android-sdk.ps1 first." }
$env:ANDROID_HOME = $sdk
$env:ANDROID_SDK_ROOT = $sdk

Write-Host "JAVA_HOME = $jdk"
Write-Host "ANDROID_HOME = $sdk"

Push-Location $androidDir
try {
    & .\gradlew.bat assembleRelease `
        "-Pandroid.injected.signing.store.file=$($signing.storeFile)" `
        "-Pandroid.injected.signing.store.password=$($signing.storePassword)" `
        "-Pandroid.injected.signing.key.alias=$($signing.keyAlias)" `
        "-Pandroid.injected.signing.key.password=$($signing.keyPassword)"
    if ($LASTEXITCODE -ne 0) { throw "Gradle assembleRelease failed with exit code $LASTEXITCODE" }
} finally {
    Pop-Location
}

$apk = Join-Path $androidDir "app\build\outputs\apk\release\app-release.apk"
if (-not (Test-Path $apk)) { throw "APK not found: $apk" }
$hash = (Get-FileHash $apk -Algorithm SHA256).Hash
Write-Host ""
Write-Host "APK: $apk"
Write-Host "SHA256: $hash"

if ($Install) {
    $adb = Join-Path $sdk "platform-tools\adb.exe"
    if (-not (Test-Path $adb)) { throw "adb not found: $adb" }
    $devices = & $adb devices | Select-String -Pattern "\tdevice$"
    if (-not $devices) { throw "No Android device connected. Enable USB debugging and authorize this computer." }
    & $adb install -r $apk
    if ($LASTEXITCODE -ne 0) { throw "adb install failed with exit code $LASTEXITCODE" }
    Write-Host "Installed successfully."
}
