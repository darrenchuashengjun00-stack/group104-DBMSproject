param($Python='python',$Run='results', $Script='benchmark.py')
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
$form=New-Object System.Windows.Forms.Form
$form.Text='SEG2102 | Live recovery benchmark'
$form.ClientSize=New-Object Drawing.Size(1030,765)
$label=New-Object System.Windows.Forms.Label
$label.Dock='Fill'
$label.Padding=14
$label.BackColor='#112637'
$label.ForeColor='White'
$label.Font=New-Object Drawing.Font('Consolas',12)
$form.Controls.Add($label)
$label.Text="> python -u $Script $Run"+"`n"
$form.Show()
try {
& $Python -u $Script $Run | ForEach-Object {
$label.Text += $_+[Environment]::NewLine
$form.Refresh()
[System.Windows.Forms.Application]::DoEvents()
Write-Output $_
if($_ -match 'Trial 3|PASS:'){
$bmp=New-Object Drawing.Bitmap($form.Width,$form.Height)
$form.DrawToBitmap($bmp,$form.ClientRectangle)
$bmp.Save((Join-Path (Resolve-Path $Run) "execution-$($label.Text.Length).png"),[Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
}
}
if($LASTEXITCODE){throw 'Benchmark failed'}
$label.Text | Set-Content "$Run/transcript.txt"
} finally {$form.Dispose()}

