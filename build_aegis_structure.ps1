param(
    [int]$StartBatch = 2,
    [int]$EndBatch = 10,
    [int]$FoldersPerBatch = 30,
    [int]$FilesPerFolder = 30,
    [string]$AiTag = "ai_core"
)

$vaultRoot = "C:\AEGIS-27\01_AI_Vault"
$indexDir  = "C:\AEGIS-27\00_System_Index"
$indexFile = Join-Path $indexDir "master_index.csv"

New-Item -ItemType Directory -Path $vaultRoot -Force | Out-Null
New-Item -ItemType Directory -Path $indexDir -Force | Out-Null

for ($b = $StartBatch; $b -le $EndBatch; $b++) {
    $batchName = ("b{0:D2}" -f $b)
    $batchPath = Join-Path $vaultRoot $batchName
    New-Item -ItemType Directory -Path $batchPath -Force | Out-Null

    for ($f = 1; $f -le $FoldersPerBatch; $f++) {
        $folderName = ("f{0:D3}" -f $f)
        $folderPath = Join-Path $batchPath $folderName
        New-Item -ItemType Directory -Path $folderPath -Force | Out-Null

        for ($i = 1; $i -le $FilesPerFolder; $i++) {
            $fileName = ("item_{0:D3}.md" -f $i)
            $filePath = Join-Path $folderPath $fileName
            if (-not (Test-Path $filePath)) {
                $content = "# AEGIS-27 Slot`n- Batch: $batchName`n- Folder: $folderName`n- Tag: $AiTag"
                Set-Content -Path $filePath -Value $content -Encoding UTF8
            }
        }
    }
    Write-Output "Completed $batchName ($FoldersPerBatch folders x $FilesPerFolder files)"
}

Get-ChildItem -Path "C:\AEGIS-27" -Recurse -File |
  Where-Object { $_.FullName -notlike "*\00_System_Index\*" } |
  Select-Object @{Name="Timestamp";Expression={(Get-Date).ToString("yyyy-MM-dd HH:mm:ss")}},
                Name,
                Length,
                @{Name="RelativePath";Expression={$_.FullName.Substring(11)}} |
  Export-Csv -Path $indexFile -NoTypeInformation -Encoding UTF8

$totalFolders = (Get-ChildItem "C:\AEGIS-27" -Recurse -Directory).Count
$totalFiles   = (Get-ChildItem "C:\AEGIS-27" -Recurse -File).Count
Write-Output "TOTAL -> Folders: $totalFolders | Files: $totalFiles"
