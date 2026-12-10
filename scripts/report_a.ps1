$ErrorActionPreference = 'Stop'
$base = Split-Path $PSScriptRoot -Parent
$out = Join-Path $base '.tmp/svm/report'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$culture = [Globalization.CultureInfo]::InvariantCulture
$features = @('pelvic_incidence', 'degree_spondylolisthesis')
$train = @(Import-Csv (Join-Path $base 'data/student/train.csv'))
$validation = @(Import-Csv (Join-Path $base 'data/student/validation.csv'))
$summary = @()
foreach ($set in @(@{name='train'; rows=$train}, @{name='validation'; rows=$validation})) {
    $rows = $set.rows
    $missing = 0
    foreach ($row in $rows) {
        foreach ($field in @('sample_id', 'pelvic_incidence', 'degree_spondylolisthesis', 'abnormal')) {
            if ([string]::IsNullOrWhiteSpace($row.$field)) { $missing++ }
        }
        foreach ($field in $features) { [void][double]::Parse($row.$field, $culture) }
        if ($row.abnormal -notin @('0','1')) { throw 'Unexpected label' }
    }
    $summary += [pscustomobject]@{
        dataset=$set.name; n=$rows.Count
        normal=@($rows | Where-Object abnormal -eq '0').Count
        abnormal=@($rows | Where-Object abnormal -eq '1').Count
        missing_cells=$missing
        duplicate_ids=$rows.Count-@($rows.sample_id | Sort-Object -Unique).Count
        duplicate_feature_pairs=$rows.Count-@($rows | ForEach-Object { "$($_.pelvic_incidence),$($_.degree_spondylolisthesis)" } | Sort-Object -Unique).Count
    }
}
$ranges = foreach ($cls in @('0','1')) {
    foreach ($field in $features) {
        $values = @($train | Where-Object abnormal -eq $cls | ForEach-Object { [double]::Parse($_.$field, $culture) } | Sort-Object)
        [pscustomobject]@{class=$cls; feature=$field; n=$values.Count; min=$values[0]; max=$values[-1]}
    }
}
$overlap = @($validation | Where-Object { $_.sample_id -in $train.sample_id }).Count
$extremes = @($train | Sort-Object { [double]::Parse($_.degree_spondylolisthesis,$culture) } | Select-Object -Last 3)
$hashes = @(Get-FileHash (Join-Path $base 'data/student/train.csv'),(Join-Path $base 'data/student/validation.csv') -Algorithm SHA256 | Select-Object Path,Hash)
$result = [ordered]@{summary=$summary; train_class_ranges=@($ranges); train_validation_id_overlap=$overlap; largest_spondylolisthesis=$extremes; hashes=$hashes; runtime=$PSVersionTable.PSVersion.ToString()}
$result | ConvertTo-Json -Depth 7 | Set-Content (Join-Path $out 'a-audit.json') -Encoding UTF8
$summary | Export-Csv (Join-Path $out 'a-structure.csv') -NoTypeInformation -Encoding UTF8
$ranges | Export-Csv (Join-Path $out 'a-ranges.csv') -NoTypeInformation -Encoding UTF8

Add-Type -AssemblyName System.Drawing
$bitmap = [Drawing.Bitmap]::new(1500,650)
$g = [Drawing.Graphics]::FromImage($bitmap)
$g.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.Clear([Drawing.Color]::White)
$font = [Drawing.Font]::new('Arial',11)
$titleFont = [Drawing.Font]::new('Arial',14)
$black = [Drawing.Brushes]::Black
$axisPen = [Drawing.Pen]::new([Drawing.Color]::FromArgb(80,80,80),1)
$gridPen = [Drawing.Pen]::new([Drawing.Color]::FromArgb(230,230,230),1)
$normalBrush = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(190,8,124,119))
$abnormalBrush = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(190,183,93,36))
$panels = @(@{left=90; ymin=-20; ymax=440; title='A. All 186 training records (full extent)'}, @{left=840; ymin=-15; ymax=60; title='B. Detail view: same data; y <= 60'})
foreach ($panel in $panels) {
    $left = $panel.left; $top=80; $width=580; $height=460
    $ymin=$panel.ymin; $ymax=$panel.ymax
    $g.DrawString($panel.title,$titleFont,$black,[single]$left,25)
    foreach ($x in @(20,40,60,80,100,120)) {
        $px=$left+($x-20)/110*$width
        $g.DrawLine($gridPen,[single]$px,$top,[single]$px,($top+$height))
        $g.DrawString("$x",$font,$black,[single]($px-10),[single]($top+$height+8))
    }
    $ticks = if ($ymax -gt 100) { @(0,100,200,300,400) } else { @(-10,0,10,20,30,40,50,60) }
    foreach ($y in $ticks) {
        $py=$top+$height-($y-$ymin)/($ymax-$ymin)*$height
        $g.DrawLine($gridPen,$left,[single]$py,($left+$width),[single]$py)
        $g.DrawString("$y",$font,$black,[single]($left-40),[single]($py-8))
    }
    $g.DrawRectangle($axisPen,$left,$top,$width,$height)
    $outside=0
    foreach ($row in $train) {
        $x=[double]::Parse($row.pelvic_incidence,$culture)
        $y=[double]::Parse($row.degree_spondylolisthesis,$culture)
        if ($x -lt 20 -or $x -gt 130 -or $y -lt $ymin -or $y -gt $ymax) { $outside++; continue }
        $px=$left+($x-20)/110*$width; $py=$top+$height-($y-$ymin)/($ymax-$ymin)*$height
        if ($row.abnormal -eq '0') {
            $g.FillEllipse($normalBrush,[single]($px-4),[single]($py-4),8,8)
        } else {
            [Drawing.PointF[]]$points=@([Drawing.PointF]::new($px,$py-5),[Drawing.PointF]::new($px-5,$py+4),[Drawing.PointF]::new($px+5,$py+4))
            $g.FillPolygon($abnormalBrush,$points)
        }
        if ($y -gt 300) { $g.DrawString($row.sample_id,$font,$black,[single]($px+8),[single]($py-6)) }
    }
    $g.DrawString('Pelvic incidence (source scale)',$font,$black,[single]($left+135),575)
    $g.DrawString("NO: teal circles; AB: orange triangles. Outside view: $outside",$font,$black,[single]$left,615)
}
$g.TranslateTransform(20,470)
$g.RotateTransform(-90)
$g.DrawString('Degree of spondylolisthesis (source scale)',$font,$black,0,0)
$g.ResetTransform()
$bitmap.Save((Join-Path $out 'a-training-scatter.png'),[Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bitmap.Dispose()
$font.Dispose(); $titleFont.Dispose(); $axisPen.Dispose(); $gridPen.Dispose(); $normalBrush.Dispose(); $abnormalBrush.Dispose()
$result | ConvertTo-Json -Depth 7
