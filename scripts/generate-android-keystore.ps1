# 生成 Capacitor Android 发布签名（项目外保存，绝不提交到 Git）
# 用法：powershell -ExecutionPolicy Bypass -File .\scripts\generate-android-keystore.ps1
param(
    [string]$KeystoreDir = "D:\keys",
    [string]$Alias = "shiguang"
)

$ErrorActionPreference = "Stop"

$keystore = Join-Path $KeystoreDir "shiguang-release.jks"
$properties = Join-Path $KeystoreDir "keystore.properties"

if (Test-Path $keystore) {
    Write-Host "Keystore 已存在，未覆盖：$keystore"
    Write-Host "如需重新生成，请先备份并手动删除该文件。"
    exit 0
}

New-Item -ItemType Directory -Force -Path $KeystoreDir | Out-Null

function New-RandomPassword([int]$Length) {
    $chars = (48..57) + (65..90) + (97..122)
    -join (1..$Length | ForEach-Object { [char]($chars | Get-Random) })
}

$storePassword = New-RandomPassword 24
# PKCS12 格式的 keystore 会忽略独立的 keypass，key 密码与 store 密码保持一致
$keyPassword = $storePassword
$dname = "CN=Shiguang Schedule, OU=Personal, O=qianzhuya, L=Shanghai, ST=Shanghai, C=CN"

# keytool 不一定在 PATH 中，依次尝试 JAVA_HOME、JAVA_HOME 上级目录、java 所在目录
$candidates = @()
if ($env:JAVA_HOME) {
    $candidates += Join-Path $env:JAVA_HOME "bin\keytool.exe"
    $candidates += Join-Path (Split-Path $env:JAVA_HOME -Parent) "bin\keytool.exe"
}
$javaCommand = Get-Command java -ErrorAction SilentlyContinue
if ($javaCommand) {
    $candidates += Join-Path (Split-Path $javaCommand.Source -Parent) "keytool.exe"
}
$keytool = $candidates | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $keytool) {
    $keytool = (Get-Command keytool -ErrorAction Stop).Source
}

& $keytool -genkeypair -v `
    -keystore $keystore `
    -alias $Alias `
    -keyalg RSA `
    -keysize 2048 `
    -validity 10000 `
    -storepass $storePassword `
    -keypass $keyPassword `
    -dname $dname

@"
storeFile=$($keystore -replace '\\', '/')
storePassword=$storePassword
keyAlias=$Alias
keyPassword=$keyPassword
"@ | Set-Content -Path $properties -Encoding UTF8

# 尽量限制凭据文件权限（失败不影响签名文件本身）
try {
    $acl = Get-Acl $properties
    $acl.SetAccessRuleProtection($true, $false)
    $rule = New-Object System.Security.AccessControl.FileSystemAccessRule `
        -ArgumentList @($env:USERNAME, "Read,Write", "Allow")
    $acl.AddAccessRule($rule)
    Set-Acl $properties $acl
} catch {
    Write-Warning "未能收紧凭据文件 ACL：$($_.Exception.Message)"
}

Write-Host ""
Write-Host "已生成签名文件：$keystore"
Write-Host "凭据文件：$properties"
Write-Host "请立即备份这两个文件；丢失后无法覆盖升级已安装的 App。"
