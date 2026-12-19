# Compile with the official Zig 0.13.0 Windows distribution.
[CmdletBinding()]
param([string]$Zig = 'zig.exe')

$ErrorActionPreference = 'Stop'
$exe = (Get-Command $Zig -CommandType Application).Source
$include = Join-Path (Split-Path $exe) 'lib\libc\include\any-windows-any'
if (!(Test-Path -LiteralPath "$include\windows.h")) {
    throw 'Use the full Zig distribution and pass its zig.exe path via -Zig.'
}
$build = Join-Path $PSScriptRoot 'build'
New-Item -ItemType Directory -Force -Path $build | Out-Null
$base = Join-Path $build 'MrMzMkr_StillLife_Pictures_Centered'
& $exe cc -target x86-windows-gnu -isystem $include -std=c11 -Wall -Wextra -Werror -Os `
    -shared -nostdlib -fno-stack-protector '-Wl,--entry,DllMain@12' -s `
    "$PSScriptRoot\src\viewfinder.c" -lkernel32 -o "$base.dll"
if ($LASTEXITCODE -ne 0) { throw 'Legacy build failed' }
Copy-Item -LiteralPath "$base.dll" -Destination "$base.asi" -Force
Get-FileHash -LiteralPath "$base.asi"
