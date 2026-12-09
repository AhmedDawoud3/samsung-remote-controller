param([string]$Url)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$icon = New-Object Windows.Forms.NotifyIcon
$icon.Icon = [Drawing.SystemIcons]::Application
$icon.Text = 'TV Remote'
$icon.Visible = $true
$menu = New-Object Windows.Forms.ContextMenuStrip
$menu.Items.Add($Url).Enabled = $false
$menu.Items.Add('Open remote').add_Click({ Start-Process $Url })
$menu.Items.Add('Quit').add_Click({ $icon.Visible = $false; [Windows.Forms.Application]::Exit() })
$icon.ContextMenuStrip = $menu
[Windows.Forms.Application]::Run()
