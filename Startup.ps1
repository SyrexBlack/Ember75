param([Parameter(Mandatory=$true)][ValidateSet("Enable","Disable")] [string]$Mode, [ValidateSet("legacy","amd8","nvidia8")][string]$ProfileName="legacy")
$ErrorActionPreference='Stop'
$link=Join-Path ([Environment]::GetFolderPath('Startup')) 'AULA S75 Pro RC4.lnk'
$exe=(Resolve-Path (Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe')).Path
$dir=switch ($ProfileName) {
 'amd8' {Join-Path $PSScriptRoot 'rc8'}
 'nvidia8' {Join-Path $PSScriptRoot 'rc8-nvidia'}
 default {$PSScriptRoot}
}
$arg='"'+(Join-Path $dir 'Live.pyw')+'"'
$shell=New-Object -ComObject WScript.Shell
$sc=$shell.CreateShortcut($link)
if((Test-Path -LiteralPath $link) -and ($sc.TargetPath -ne $exe -or $sc.Arguments -ne $arg)){throw 'Existing shortcut belongs to another installation'}
if($Mode -eq 'Enable'){
 $sc.TargetPath=$exe
 $sc.Arguments=$arg
 $sc.WorkingDirectory=$dir
 $sc.Save()
} elseif(Test-Path -LiteralPath $link){Remove-Item -LiteralPath $link}
Write-Output (Test-Path -LiteralPath $link)
