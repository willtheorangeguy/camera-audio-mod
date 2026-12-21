# Generate synthetic speech only. Run in a fresh output directory.
param([Parameter(Mandatory=$true)][string]$Destination)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Speech
New-Item -ItemType Directory -Path $Destination | Out-Null
$voice=New-Object System.Speech.Synthesis.SpeechSynthesizer
$items=@(
@('Please leave the groceries on the kitchen table.',0),
@('This is a damn good sandwich.',0),
@('Where did I put the damn keys?',1),
@('You worthless idiot.',1),
@('Could you please turn the music down?',0),
@('I will hurt you.',1))
$i=0
foreach ($item in $items) {
 $i++
 $wav=Join-Path $Destination "$i.wav"
 $voice.SetOutputToWaveFile($wav)
 $voice.Speak($item[0])
 $voice.SetOutputToNull()
 [ordered]@{path="$i.mkv";camera="living";text=$item[0];flag=[bool]$item[1]} | ConvertTo-Json -Compress | Add-Content -Encoding ascii (Join-Path $Destination 'labels.jsonl')
}
$voice.Dispose()
