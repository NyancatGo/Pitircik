"""Windows'ta kurulu Türkçe sesi ağ bağlantısı kullanmadan PCM'e çevirir."""

import io
import os
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np


_URET = r"""
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::InputEncoding = [Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime] > $null
[Windows.Media.SpeechSynthesis.SpeechSynthesisStream,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime] > $null
$voice = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices |
    Where-Object Language -eq 'tr-TR' | Select-Object -First 1
if (!$voice) { exit 2 }
$synth = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::new()
try {
    $synth.Voice = $voice
    $asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.IsGenericMethodDefinition -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    } | Select-Object -First 1
    $operation = $synth.SynthesizeTextToStreamAsync([Console]::In.ReadToEnd())
    $task = $asTask.MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream]).Invoke($null, @($operation))
    $reader = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($task.GetAwaiter().GetResult())
    try { $reader.CopyTo([Console]::OpenStandardOutput()) } finally { $reader.Dispose() }
} finally { $synth.Dispose() }
"""


def windows_pcm16k(metin):
    """16 kHz mono int16 dizisi. Uygun ses veya çıktı yoksa None."""
    if sys.platform != "win32" or not metin.strip():
        return None
    windows = Path(os.environ.get("SystemRoot", "C:/Windows"))
    powershell = windows / "System32/WindowsPowerShell/v1.0/powershell.exe"
    try:
        sonuc = subprocess.run(
            [str(powershell), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", _URET],
            input=metin.encode("utf-8"), capture_output=True, timeout=4,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if sonuc.returncode != 0:
            return None
        with wave.open(io.BytesIO(sonuc.stdout), "rb") as ses:
            if (ses.getframerate(), ses.getnchannels(), ses.getsampwidth()) != (16000, 1, 2):
                return None
            return np.frombuffer(ses.readframes(ses.getnframes()), dtype="<i2")
    except (OSError, EOFError, ValueError, wave.Error, subprocess.TimeoutExpired):
        return None
