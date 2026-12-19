# Reads one drawing per line ("x,y x,y;x,y ..."), prints the recognizer's (1055 Turkish, 1033 English) alternates as an ASCII JSON list.
param([int]$Lang = 1055)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName 'Microsoft.Ink, Version=6.1.0.0, Culture=neutral, PublicKeyToken=31bf3856ad364e35'
Add-Type -AssemblyName System.Drawing
$rec = $null
foreach ($r in (New-Object Microsoft.Ink.Recognizers)) { if ($r.Languages -contains $Lang) { $rec = $r; break } }
if (-not $rec) { exit 1 }
[Console]::Out.WriteLine('HAZIR'); [Console]::Out.Flush()
while ($null -ne ($line = [Console]::In.ReadLine())) {
  $out = @()
  try {
    $ink = New-Object Microsoft.Ink.Ink
    foreach ($s in $line.Split(';')) {
      $pts = New-Object System.Collections.Generic.List[System.Drawing.Point]
      foreach ($p in $s.Split(' ')) { $a = $p.Split(','); $pts.Add((New-Object System.Drawing.Point ([int]$a[0]), ([int]$a[1]))) }
      [void]$ink.CreateStroke($pts.ToArray())
    }
    $ctx = $rec.CreateRecognizerContext(); $ctx.Strokes = $ink.Strokes; $ctx.EndInkInput()
    $st = [Microsoft.Ink.RecognitionStatus]::NoError; $res = $ctx.Recognize([ref]$st)
    if ($res) {
      foreach ($alt in $res.GetAlternatesFromSelection()) {
        $o = New-Object System.Text.StringBuilder
        foreach ($ch in $alt.ToString().ToCharArray()) { [void]$o.Append('\u' + ([int]$ch).ToString('x4')) }
        $out += '"' + $o.ToString() + '"'
      }
    }
    $ctx.Dispose(); $ink.Dispose()
  } catch { $out = @() }
  [Console]::Out.WriteLine('[' + ($out -join ',') + ']'); [Console]::Out.Flush()
}
