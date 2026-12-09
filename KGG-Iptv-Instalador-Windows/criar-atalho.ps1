param([string]$Pyw,[string]$Script,[string]$Dir,[string]$Icon,[string]$Name)
$ErrorActionPreference = 'Stop'
$ws = New-Object -ComObject WScript.Shell
$targets = @(
  (Join-Path ([Environment]::GetFolderPath('Desktop')) "$Name.lnk"),
  (Join-Path ([Environment]::GetFolderPath('Programs')) "$Name.lnk")
)
foreach ($t in $targets) {
  $s = $ws.CreateShortcut($t)
  $s.TargetPath = $Pyw
  $s.Arguments = '"' + $Script + '"'
  $s.WorkingDirectory = $Dir
  $s.IconLocation = $Icon
  $s.Description = $Name
  $s.Save()
}
