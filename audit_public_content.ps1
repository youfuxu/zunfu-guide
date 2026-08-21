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
  (Join-Path $Root 'liyi.html'),
  (Join-Path $Root 'inquiry.html'),
  (Join-Path $Root 'b2b.html')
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

$publicHtml = @($files | Where-Object { $_.Extension -ieq '.html' })
$expectedBase = 'https://zun-fu.com'
foreach ($file in $publicHtml) {
  $html = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8
  $canonicalMatches = [regex]::Matches($html, '<link(?=[^>]*\brel\s*=\s*["'']canonical["''])[^>]*\bhref\s*=\s*["'']([^"'']+)["'']', 'IgnoreCase')
  if ($canonicalMatches.Count -ne 1) {
    $failures += "$($file.FullName): canonical 數量應為 1，實際為 $($canonicalMatches.Count)"
  } elseif ($canonicalMatches[0].Groups[1].Value -notmatch ('^' + [regex]::Escape($expectedBase) + '(/|$)')) {
    $failures += "$($file.FullName): canonical 未使用內容站主網域"
  }
}
$robotsPath = Join-Path $Root 'robots.txt'
if (!(Test-Path -LiteralPath $robotsPath)) {
  $failures += 'robots.txt: 檔案不存在'
} elseif ((Get-Content -LiteralPath $robotsPath -Raw -Encoding UTF8) -notmatch ('(?im)^Sitemap:\s*' + [regex]::Escape($expectedBase) + '/sitemap\.xml')) {
  $failures += 'robots.txt: 未宣告內容站 sitemap'
}
$sitemapPath = Join-Path $Root 'sitemap.xml'
if (!(Test-Path -LiteralPath $sitemapPath)) {
  $failures += 'sitemap.xml: 檔案不存在'
} else {
  try {
    [xml]$sitemap = Get-Content -LiteralPath $sitemapPath -Raw -Encoding UTF8
    $locs = @($sitemap.urlset.url.loc)
    if ($locs.Count -ne $publicHtml.Count) {
      $failures += "sitemap.xml: URL 數量 $($locs.Count)，應與公開 HTML $($publicHtml.Count) 相同"
    }
    if (@($locs | Where-Object { $_ -notmatch ('^' + [regex]::Escape($expectedBase) + '/') }).Count -gt 0) {
      $failures += 'sitemap.xml: 存在非內容站主網域 URL'
    }
  } catch {
    $failures += "sitemap.xml: XML 無法解析（$($_.Exception.Message)）"
  }
}
$publicHoursPendingPattern = '週一至週六\s+08:00|週一～週六\s+08:00|全年無休'
foreach ($file in $publicHtml) {
  $html = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8
  if ($html -match $publicHoursPendingPattern) {
    $failures += "$($file.FullName): PUBLIC_HOURS_PENDING，業主確認前不得公開固定營業時間"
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
Write-Output 'LOCAL_SEO_AUDIT=PASS'
Write-Output 'PUBLIC_CONTENT_AUDIT=PASS'
