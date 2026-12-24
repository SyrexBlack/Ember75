# Windows PnP inventory only. No HID reports, reset, mode switching or flashing.
$ErrorActionPreference='Stop'
$groups=Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match '^USB\\VID_0C45&PID_[0-9A-F]{4}\\' } |
    Group-Object -Property { $_.InstanceId.Split('\')[1] }
if (-not $groups) { Write-Output 'No directly enumerated USB device with VID 0C45.' }
foreach ($group in $groups) {
    $label=switch ($group.Name) {
        'VID_0C45&PID_800A' {'S75 Pro application ID. Stock and RC1 have identical descriptors.'}
        'VID_0C45&PID_7140' {'Possible SN32F29x loader. Does not identify the keyboard.'}
        default {'Other 0C45 device. No model inferred.'}
    }
    Write-Output "$($group.Name) x$($group.Count) $label"
}
