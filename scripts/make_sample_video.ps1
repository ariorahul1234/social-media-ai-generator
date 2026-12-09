# Generates samples/sample-cooking-tip.mp4: a 20-second vertical video with on-screen
# text and a synthesized voice-over (Windows SAPI). Used for manual end-to-end testing.
# Requires Windows + FFmpeg on PATH.  Usage:  powershell -File scripts/make_sample_video.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$out = Join-Path $root "samples"
New-Item -ItemType Directory -Force $out | Out-Null
$wav = Join-Path $env:TEMP "smag-voice.wav"

Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$synth.SetOutputToWaveFile($wav)
$synth.Speak("Here are three quick tips for better homemade pasta. First, use semolina flour for a firmer bite. Second, rest the dough for thirty minutes so it is easier to roll. Third, salt the cooking water generously. Try it this weekend and tell me how it goes.")
$synth.Dispose()

$mp4 = Join-Path $out "sample-cooking-tip.mp4"
$font = "fontfile='C\:/Windows/Fonts/arial.ttf'"
$vf = "drawtext=${font}:text='3 PASTA TIPS':fontcolor=white:fontsize=96:x=(w-text_w)/2:y=h*0.35," +
      "drawtext=${font}:text='semolina - rest - salt':fontcolor=yellow:fontsize=56:x=(w-text_w)/2:y=h*0.5"
ffmpeg -y -v error -f lavfi -i "color=c=0x8a4b2a:s=720x1280:r=24" -i $wav -vf $vf -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest $mp4
$code = $LASTEXITCODE
Remove-Item $wav
if ($code -ne 0) { throw "ffmpeg failed with exit code $code" }
Write-Host "Created $mp4"
