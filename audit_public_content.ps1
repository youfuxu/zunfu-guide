param(
  [string]$Root = (Split-Path -Parent $MyInvocation.MyCommand.Path)
)

$scanPaths = @(
  (Join-Path $Root 'content'),
  (Join-Path $Root 'posts'),
  (Join-Path $Root 'index.html'),
  (Join-Path $Root 'rili.html'),
  (Join-Path $Root 'zhushou.html'),
  (Join-Path $Root 'zhongyuan.html'),
  (Join-Path $Root 'miaohui.html'),
  (Join-Path $Root 'liyi.html')
)
$files = @()
foreach ($scanPath in $scanPaths) {
  if (Test-Path -LiteralPath $scanPath -PathType Container) {
    $files += Get-ChildItem -LiteralPath $scanPath -File -Include *.md,*.html
  } elseif (Test-Path -LiteralPath $scanPath -PathType Leaf) {
    $files += Get-Item -LiteralPath $scanPath
  }
}

$forbidden = @(
  'aXods8oMr_',
  '2,000',
  '30,000',
  '全台皆可配送',
  '全省配合',
  '現貨都有',
  '現貨齊全',
  '廟會出陣',
  '出陣',
  '陣頭',
  '舞台車',
  '謝平安',
  '尾牙',
  '量大優惠',
  '量大可享',
  '答應你的交期',
  '調不到貨',
  '配送到府',
  '價格請來電'
)
$sizePattern = '(?:[0-9一二三四五六七八九十]+)\s*尺|[0-9]+[×x][0-9]+'
$failures = @()
$officialLineCount = 0
$officialPhoneCount = 0

foreach ($file in $files) {
  $content = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8
  if ($content -match '@269ogrwo') { $officialLineCount++ }
  if ($content -match '0981-118-308' -and $content -match '0912-753-700') { $officialPhoneCount++ }
  foreach ($term in $forbidden) {
    if ($content -match [regex]::Escape($term)) {
      $failures += "$($file.FullName): 禁用字串「$term」"
    }
  }
  if ($content -match $sizePattern) {
    $failures += "$($file.FullName): 發現未確認的數字尺寸"
  }
}

$cssPath = Join-Path $Root 'assets\style.css'
$css = Get-Content -LiteralPath $cssPath -Raw -Encoding UTF8
foreach ($small in @('font-size:14px','font-size:15px','font-size:16px','font-size:16.5px','font-size:17px','font-size:18px','font-size:19px')) {
  if ($css.Contains($small)) { $failures += "${cssPath}: 仍有小於 20px 的公開字級 $small" }
}
$build = Get-Content -LiteralPath (Join-Path $Root 'build.py') -Raw -Encoding UTF8
if ($build -match 'font-size:\s*1[4-9]px') { $failures += 'build.py: 仍有小於 20px 的 inline 字級' }

Write-Output "掃描檔案：$($files.Count)"
Write-Output "官方 LINE 出現於：$officialLineCount 個檔案"
Write-Output "官方電話同時出現於：$officialPhoneCount 個檔案"
if ($failures.Count -gt 0) {
  Write-Error (($failures | Sort-Object -Unique) -join [Environment]::NewLine)
  exit 1
}
Write-Output 'PUBLIC_CONTENT_AUDIT=PASS'