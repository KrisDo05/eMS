param($old,$new,$parentId)
$ErrorActionPreference = 'Stop'
Wait-Process -Id $parentId -Timeout 60 -ErrorAction SilentlyContinue
$backup = $old + '.bak'
try {
 Copy-Item -LiteralPath $old -Destination $backup -Force
 Copy-Item -LiteralPath $new -Destination $old -Force
 Start-Process -FilePath $old
} catch {
 if (Test-Path -LiteralPath $backup) { Copy-Item -LiteralPath $backup -Destination $old -Force }
 Start-Process -FilePath $old
 throw
}
