param(
    [int]$StartBatch = 37,
    [int]$EndBatch = 41,
    [int]$FoldersPerBatch = 100,
    [int]$FilesPerFolder = 30
)

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$vaultRoot = "C:\AEGIS-27\01_AI_Vault"
$indexFile = "C:\AEGIS-27\00_System_Index\master_index.csv"
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

[System.IO.Directory]::CreateDirectory($vaultRoot) | Out-Null
[System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($indexFile)) | Out-Null

if (-not [System.IO.File]::Exists($indexFile)) {
    [System.IO.File]::WriteAllText($indexFile, "Timestamp,Name,Length,RelativePath`r`n", $utf8NoBom)
}

$sb = New-Object System.Text.StringBuilder 65536
$nowStr = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
$addedFiles = 0
$addedFolders = 0

for ($b = $StartBatch; $b -le $EndBatch; $b++) {
    $batchName = ("b{0:D2}" -f $b)
    $batchPath = [System.IO.Path]::Combine($vaultRoot, $batchName)
    [System.IO.Directory]::CreateDirectory($batchPath) | Out-Null
    $addedFolders++

    for ($f = 1; $f -le $FoldersPerBatch; $f++) {
        $folderName = ("f{0:D3}" -f $f)
        $folderPath = [System.IO.Path]::Combine($batchPath, $folderName)
        [System.IO.Directory]::CreateDirectory($folderPath) | Out-Null
        $addedFolders++

        for ($i = 1; $i -le $FilesPerFolder; $i++) {
            $fileName = ("item_{0:D3}.md" -f $i)
            $filePath = [System.IO.Path]::Combine($folderPath, $fileName)
            $content = "# AEGIS-27 Slot`n- Batch: $batchName`n- Folder: $folderName`n- File: $fileName"

            [System.IO.File]::WriteAllText($filePath, $content, $utf8NoBom)
            $byteLen = ([System.Text.Encoding]::UTF8.GetByteCount($content))
            $relPath = "01_AI_Vault\$batchName\$folderName\$fileName"

            [void]$sb.AppendLine("$nowStr,$fileName,$byteLen,$relPath")
            $addedFiles++
        }
    }

    if ($sb.Length -gt 0) {
        [System.IO.File]::AppendAllText($indexFile, $sb.ToString(), $utf8NoBom)
        [void]$sb.Clear()
    }
    Write-Output "Fast-completed $batchName ($FoldersPerBatch folders x $FilesPerFolder files)"
}

$sw.Stop()
Write-Output ("DONE in {0:N2} sec | Added Folders: {1} | Added Files: {2}" -f $sw.Elapsed.TotalSeconds, $addedFolders, $addedFiles)
