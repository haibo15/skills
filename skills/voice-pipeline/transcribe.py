# -*- coding: utf-8 -*-
import sys
from faster_whisper import WhisperModel

audio_path = sys.argv[1]
result_path = sys.argv[2]
model_path = sys.argv[3]

model = WhisperModel(model_path, device='cpu', compute_type='int8')
segments, info = model.transcribe(audio_path, language='zh')
text = ' '.join([seg.text for seg in segments])

with open(result_path, 'w', encoding='utf-8') as f:
    f.write(text)

print(text)
