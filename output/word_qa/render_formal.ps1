$ErrorActionPreference = 'Stop'
$reportPath = (Get-ChildItem -LiteralPath (Split-Path $PSScriptRoot) -Filter '*.docx' | Where-Object { -not $_.Name.StartsWith('~$') } | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
$renderPath = Join-Path $PSScriptRoot 'formal-preview.pdf'
$wordTask = $null
$reportDoc = $null
try {
    $wordTask = New-Object -ComObject Word.Application
    $wordTask.Visible = $false
    $wordTask.DisplayAlerts = 0
    $reportDoc = $wordTask.Documents.Open($reportPath, $false, $true)
    $reportDoc.ExportAsFixedFormat($renderPath, 17)
    Write-Output $renderPath
} finally {
    if ($null -ne $reportDoc) { $reportDoc.Close(0) }
    if ($null -ne $wordTask) { $wordTask.Quit() }
}
