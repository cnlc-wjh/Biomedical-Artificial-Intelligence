$ErrorActionPreference = 'Stop'
$base = Split-Path $PSScriptRoot -Parent
$docPath = (Get-ChildItem -LiteralPath $base -Filter 'SVM*.docx' | Select-Object -First 1).FullName
$pdfPath = Join-Path $base '.tmp/svm/report/report-review.pdf'
$auditPath = Join-Path $base '.tmp/svm/report/word-page-review.json'
$word = $null
$document = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $document = $word.Documents.Open($docPath, $false, $true)
    $document.Repaginate()
    $pages = $document.ComputeStatistics(2)
    $pageInfo = @()
    for ($i=1; $i -le $pages; $i++) {
        $start = $document.GoTo(1,1,$i).Start
        $end = if ($i -lt $pages) { $document.GoTo(1,1,($i+1)).Start } else { $document.Content.End }
        $range = $document.Range($start,$end)
        $text = $range.Text
        $pageInfo += [pscustomobject]@{
            page=$i
            characters=$text.Length
            images=$range.InlineShapes.Count
            tables=$range.Tables.Count
            start_text=$text.Substring(0,[Math]::Min(140,$text.Length))
            end_text=$text.Substring([Math]::Max(0,$text.Length-140))
        }
    }
    $document.ExportAsFixedFormat($pdfPath,17)
    [pscustomobject]@{pages=$pages; page_info=$pageInfo; pdf=$pdfPath} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $auditPath -Encoding UTF8
    Write-Output "Exported $pages pages to $pdfPath"
} finally {
    if ($document) { $document.Close(0); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($document) }
    if ($word) { $word.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($word) }
}
