$token = (Select-String -Path .env -Pattern '^TELEGRAM_BOT_TOKEN=').Line.Substring('TELEGRAM_BOT_TOKEN='.Length)
$response = Invoke-RestMethod -Uri "https://api.telegram.org/bot$token/getUpdates"
$response.result | ForEach-Object {
    if ($_.message) {
        $_.message.chat | Select-Object id, type, username, first_name
    }
}
Remove-Variable token