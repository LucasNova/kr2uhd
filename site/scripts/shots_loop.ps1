# Takes a picture of the test game's window every few seconds while it runs out of sight
# (python tools/engine/autotest/autotest.py play <test>), and notes which screen of the tape
# the game was on. Pictures: <out>\NNN.png, list: <out>\index.tsv (file, screen mark, seconds on it).
#   powershell -File site/scripts/shots_loop.ps1 <out folder> [seconds between pictures]
param([string]$Out, [double]$Every = 1.5, [switch]$Always)  # -Always: also when the log has no tape marks (the original game)
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System; using System.Runtime.InteropServices;
public class SiteShot {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  public struct RECT { public int L, T, R, B; }
}
'@
[SiteShot]::SetProcessDPIAware() | Out-Null
New-Item -ItemType Directory -Force $Out | Out-Null
$log = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'SpaceRangersHD\########.log'
$p = $null
for ($i = 0; $i -lt 120 -and -not $p; $i++) { Start-Sleep -Milliseconds 500; $p = Get-Process Rangers -ErrorAction SilentlyContinue | Select-Object -First 1 }
if (-not $p) { 'the game did not start'; exit 1 }
$n = 0; $mark = ''; $since = Get-Date
while (-not $p.HasExited) {
  $p.Refresh(); $h = $p.MainWindowHandle
  if ($h -ne [IntPtr]::Zero) {
    $now = ''
    try {
      $fs = [IO.File]::Open($log, 'Open', 'Read', 'ReadWrite'); $sr = New-Object IO.StreamReader($fs, [Text.Encoding]::GetEncoding(1251))
      $lines = $sr.ReadToEnd() -split "`n" | Where-Object { $_ -match 'UHD tape: loop' }; $sr.Close(); $fs.Close()
      if ($lines) { $now = "$(@($lines).Count) " + (@($lines)[-1] -replace '.*UHD tape: loop ', '').Trim() }
    } catch {}
    if ($now -ne $mark) { $mark = $now; $since = Get-Date }
    $r = New-Object SiteShot+RECT; [SiteShot]::GetClientRect($h, [ref]$r) | Out-Null
    if ($r.R -gt 0 -and ($mark -or $Always)) {
      $bmp = New-Object System.Drawing.Bitmap $r.R, $r.B; $g = [System.Drawing.Graphics]::FromImage($bmp)
      $dc = $g.GetHdc(); [SiteShot]::PrintWindow($h, $dc, 2) | Out-Null; $g.ReleaseHdc($dc); $g.Dispose()
      $name = '{0:000}.png' -f $n
      $bmp.Save((Join-Path $Out $name), [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
      Add-Content (Join-Path $Out 'index.tsv') ("{0}`t{1}`t{2:0.0}`t{3}x{4}" -f $name, $mark, ((Get-Date) - $since).TotalSeconds, $r.R, $r.B)
      $n++
    }
  }
  Start-Sleep -Milliseconds ([int]($Every * 1000))
}
"pictures: $n"
