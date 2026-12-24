param([string]$Zig="zig")
$ErrorActionPreference="Stop"
$Zig=(Get-Command $Zig -CommandType Application).Source
if ((& $Zig version) -ne '0.14.1') { throw 'Expected Zig 0.14.1' }
Push-Location $PSScriptRoot
$Temp=Join-Path ([System.IO.Path]::GetTempPath()) ('AulaPanel-'+[Guid]::NewGuid().ToString("N"))
try {
    New-Item -ItemType Directory -Path $Temp | Out-Null
    $Elf=Join-Path $Temp "panel.elf"
    $Raw=Join-Path $Temp "panel.raw"
    & $Zig cc -target thumb-freestanding-eabi -mcpu=cortex_m0 -Oz -std=c11 -Wall -Wextra -Werror -fno-stack-protector -nostdlib -ffreestanding -fno-builtin "-Wl,-T,panel.ld" "-Wl,-e,poll" panel.c -o $Elf
    if($LASTEXITCODE){throw 'ARM compile failed'}
    & $Zig objcopy -O binary $Elf $Raw
    if($LASTEXITCODE){throw 'objcopy failed'}
    $First=Join-Path $Temp "early.raw"
    & $Zig cc -target thumb-freestanding-eabi -mcpu=cortex_m0 -Oz -std=c11 -Wall -Wextra -Werror -fno-stack-protector -nostdlib -ffreestanding -fno-builtin "-Wl,-T,early.ld" "-Wl,-e,early" early.c -o $Elf
    if($LASTEXITCODE){throw 'early compile failed'}
    & $Zig objcopy -O binary $Elf $First
    if($LASTEXITCODE){throw 'early objcopy failed'}
    python -B image.py build $Raw $First
    if($LASTEXITCODE){throw 'Image assembly failed'}
} finally {
    if ($First -and (Test-Path -LiteralPath $First)) {Remove-Item -LiteralPath $First}
    if ($Elf -and (Test-Path -LiteralPath $Elf)) {Remove-Item -LiteralPath $Elf}
    if ($Raw -and (Test-Path -LiteralPath $Raw)) {Remove-Item -LiteralPath $Raw}
    if (Test-Path -LiteralPath $Temp) {Remove-Item -LiteralPath $Temp}
    Pop-Location
}
