# Cloud Gaming Platform - Windows VM Setup Script
# This script automates the installation and configuration of streaming services on a Windows 10/11 VM.

# 1. Install Parsec
Write-Host "Installing Parsec..."
$parsecUrl = "https://builds.parsec.app/package/parsec-windows.exe"
Invoke-WebRequest -Uri $parsecUrl -OutFile "$env:TEMP\parsec-setup.exe"
Start-Process -FilePath "$env:TEMP\parsec-setup.exe" -ArgumentList "/S" -Wait

# 2. Install Sunshine (GameStream Alternative)
Write-Host "Installing Sunshine..."
$sunshineUrl = "https://github.com/LizardByte/Sunshine/releases/latest/download/sunshine-windows-installer.exe"
Invoke-WebRequest -Uri $sunshineUrl -OutFile "$env:TEMP\sunshine-setup.exe"
Start-Process -FilePath "$env:TEMP\sunshine-setup.exe" -ArgumentList "/S" -Wait

# 3. Configure Windows for High Performance Gaming
Write-Host "Optimizing for low-latency..."
PowerCfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c # High Performance
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\GameConfigStore" /v "GameDVR_Enabled" /t REG_DWORD /d 0 /f
reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows\GameDVR" /v "AllowGameDVR" /t REG_DWORD /d 0 /f

# 4. Open Firewall Ports
Write-Host "Opening firewall ports..."
# Parsec
New-NetFirewallRule -DisplayName "Parsec UDP" -Direction Inbound -Protocol UDP -LocalPort 8000-8040 -Action Allow
# Sunshine
New-NetFirewallRule -DisplayName "Sunshine TCP" -Direction Inbound -Protocol TCP -LocalPort 47984,47989,48010 -Action Allow
New-NetFirewallRule -DisplayName "Sunshine UDP" -Direction Inbound -Protocol UDP -LocalPort 47998-48000,48002,48010 -Action Allow

# 5. Disable Sleep
Set-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\Power" -Name "CsEnabled" -Value 0
powercfg /x -timeout-ac-0 # Disable monitor timeout
powercfg /x -disk-timeout-ac-0 # Disable disk timeout
powercfg /x -standby-timeout-ac-0 # Disable standby

Write-Host "Setup complete. Please reboot the VM."
