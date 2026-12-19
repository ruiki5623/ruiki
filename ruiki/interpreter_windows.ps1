# One explicit operation. JSON stdin is data, not PowerShell source.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$r = [Console]::In.ReadToEnd() | ConvertFrom-Json
$language = [string]$r.language
# Explicit capability observation only; no focused element, capture, mic or playback.
if ($r.action -eq 'inventory') {
    $result = @{ uia = $null; ocr = $null; stt = $null; tts = $null }
    try { Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes; $result.uia = $true } catch { $result.uia = $false }
    try {
        Add-Type -AssemblyName System.Runtime.WindowsRuntime
        $null = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
        $null = [Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime]
        $lang = [Windows.Globalization.Language]::new($language)
        $result.ocr = [bool]([Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang))
    } catch {}
    try {
        Add-Type -AssemblyName System.Speech
        $result.stt = [bool]([System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers() |
            Where-Object { $_.Culture.Name -eq $language } | Select-Object -First 1)
    } catch {}
    try {
        Add-Type -AssemblyName System.Speech
        $voiceInventory = [System.Speech.Synthesis.SpeechSynthesizer]::new()
        $result.tts = [bool]($voiceInventory.GetInstalledVoices() |
            Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -eq $language } | Select-Object -First 1)
    } catch {} finally { if ($voiceInventory) { $voiceInventory.Dispose() } }
    [Console]::Write(($result | ConvertTo-Json -Compress))
    exit 0
}
if ($r.action -eq 'selection') {
    try {
        Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
        # Bind the focused control to the window captured at activation.
        # Checking only in the parent leaves a race during PowerShell startup.
        if ([long]$r.window -le 0) { exit 3 }
        $target = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]([long]$r.window))
        if (!$target) { exit 3 }
        $node = [System.Windows.Automation.AutomationElement]::FocusedElement
        if (!$node -or $node.Current.IsPassword) { exit 3 }
        $walker = [System.Windows.Automation.TreeWalker]::RawViewWalker
        $ancestor = $node
        for ($i = 0; $ancestor -and $i -lt 64; $i++) {
            if ($target.Equals($ancestor)) { break }
            $ancestor = $walker.GetParent($ancestor)
        }
        if (!$ancestor -or !$target.Equals($ancestor)) { exit 3 }
        $pattern = $node.GetCurrentPattern([System.Windows.Automation.TextPattern]::Pattern)
        $ranges = $pattern.GetSelection()
        if ($ranges.Count -ne 1 -or $node.Current.IsPassword -or
            !$node.Equals([System.Windows.Automation.AutomationElement]::FocusedElement)) { exit 3 }
        $value = $ranges[0].GetText(2049)
        if ($value.Length -gt 2048) { exit 7 }
        if (!$node.Equals([System.Windows.Automation.AutomationElement]::FocusedElement) -or
            [string]::IsNullOrWhiteSpace($value)) { exit 3 }
        [Console]::Write($value)
        exit 0
    } catch { exit 3 }
}
if ($r.action -eq 'listen') {
    try {
        Add-Type -AssemblyName System.Speech
        $engine = [System.Speech.Recognition.SpeechRecognitionEngine]::new([cultureinfo]::GetCultureInfo($language))
        $engine.LoadGrammar([System.Speech.Recognition.DictationGrammar]::new())
        $engine.SetInputToDefaultAudioDevice()
        $result = $engine.Recognize([timespan]::FromSeconds(8))
        if ($result -and $result.Confidence -ge 0.45) { [Console]::Write($result.Text) }
    } catch { exit 5 } finally { if ($engine) { $engine.Dispose() } }
    exit 0
}
if ($r.action -eq 'speak') {
    try {
        Add-Type -AssemblyName System.Speech
        $speaker = [System.Speech.Synthesis.SpeechSynthesizer]::new()
        $voice = $speaker.GetInstalledVoices() | Where-Object {
            $_.Enabled -and $_.VoiceInfo.Culture.Name -eq $language
        } | Select-Object -First 1
        if (!$voice) { exit 6 }
        $speaker.SelectVoice($voice.VoiceInfo.Name)
        $speaker.Speak([string]$r.text)
        [Console]::Write('ok')
    } catch { exit 6 } finally { if ($speaker) { $speaker.Dispose() } }
    exit 0
}
if ($r.action -ne 'region') { exit 1 }

function Wait-Result($operation, [type]$type) {
    $method = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    } | Select-Object -First 1
    $task = $method.MakeGenericMethod($type).Invoke($null, @($operation))
    return $task.GetAwaiter().GetResult()
}
try {
    Add-Type -AssemblyName System.Windows.Forms,System.Drawing,System.Runtime.WindowsRuntime
    $null = [Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
    $null = [Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
    $null = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
    $null = [Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime]
    $null = [Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime]
    $lang = [Windows.Globalization.Language]::new($language)
    $ocr = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)
    if (!$ocr -and !$r.offline) { exit 4 }

    # Select in the same coordinate system used for CopyFromScreen.
    $bounds = [Windows.Forms.SystemInformation]::VirtualScreen
    $form = [Windows.Forms.Form]::new()
    $form.FormBorderStyle = 'None'
    $form.StartPosition = 'Manual'
    $form.Bounds = $bounds
    $form.BackColor = [Drawing.Color]::Black
    $form.Opacity = 0.28
    $form.TopMost = $true
    $form.ShowInTaskbar = $false
    $form.Cursor = [Windows.Forms.Cursors]::Cross
    $form.KeyPreview = $true
    $script:start = $null
    $script:box = [Drawing.Rectangle]::Empty
    $form.Add_Shown({ $form.Activate() })
    $form.Add_KeyDown({ if ($_.KeyCode -eq 'Escape') { $form.Close() } })
    $form.Add_MouseDown({
        if ($_.Button -ne 'Left') { $form.Close(); return }
        $script:start = $_.Location
    })
    $form.Add_MouseMove({
        if ($null -eq $script:start) { return }
        $script:box = [Drawing.Rectangle]::FromLTRB(
            [Math]::Min($script:start.X,$_.X), [Math]::Min($script:start.Y,$_.Y),
            [Math]::Max($script:start.X,$_.X), [Math]::Max($script:start.Y,$_.Y))
        $form.Invalidate()
    })
    $form.Add_Paint({
        if ($script:box.Width -gt 0) {
            $_.Graphics.FillRectangle([Drawing.Brushes]::White,$script:box)
            $_.Graphics.DrawRectangle([Drawing.Pens]::Cyan,$script:box)
        }
    })
    $form.Add_MouseUp({
        if ($_.Button -eq 'Left' -and $null -ne $script:start) {
            $form.DialogResult = [Windows.Forms.DialogResult]::OK
        }
        $form.Close()
    })
    $decision = $form.ShowDialog()
    $box = $script:box
    if ($decision -ne 'OK' -or $box.Width -lt 5 -or $box.Height -lt 5) { exit 2 }
    if ($box.Width -gt 4096 -or $box.Height -gt 4096 -or $box.Width*$box.Height -gt 9000000) { exit 7 }
    $form.Hide()
    Start-Sleep -Milliseconds 160
    $bitmap = [Drawing.Bitmap]::new($box.Width,$box.Height)
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    $graphics.CopyFromScreen(($bounds.Left+$box.Left),($bounds.Top+$box.Top),0,0,$box.Size)
    $memory = [IO.MemoryStream]::new()
    $bitmap.Save($memory,[Drawing.Imaging.ImageFormat]::Png)
    if (!$ocr -and $r.offline) {
        $output = [Console]::OpenStandardOutput()
        $output.Write($memory.GetBuffer(), 0, [int]$memory.Length)
        $output.Flush()
        exit 0
    }
    $memory.Position = 0
    $stream = [IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($memory)
    $decoder = Wait-Result ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $pixels = Wait-Result ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $result = Wait-Result ($ocr.RecognizeAsync($pixels)) ([Windows.Media.Ocr.OcrResult])
    if ($result.Text.Length -gt 2048) { exit 7 }
    [Console]::Write($result.Text)
} catch { exit 4 } finally {
    foreach ($obj in @($pixels,$stream,$memory,$graphics,$bitmap,$form)) {
        if ($obj -is [IDisposable]) { $obj.Dispose() }
    }
}
