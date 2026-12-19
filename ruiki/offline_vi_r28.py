"""Optional Vietnamese adapters, isolated in a cancellable child. No network."""
import ctypes as ct
import io
import os
from pathlib import Path
import sys


def recognize(data):
    from PIL import Image
    from tesserocr import PyTessBaseAPI

    folder = Path(os.environ['RUIKI_TESSDATA_VI'])
    if not folder.is_absolute() or not (folder / 'vie.traineddata').is_file():
        raise ValueError('OCR')
    with Image.open(io.BytesIO(data), formats=['PNG']) as image:
        if max(image.size) > 4096 or image.width * image.height > 9_000_000:
            raise ValueError('LIMIT')
        with PyTessBaseAPI(path=str(folder), lang='vie') as api:
            api.SetImage(image)
            return api.GetUTF8Text().strip()


def synthesize(text):
    import espeakng_loader as loader

    engine = loader.load_library()
    rate = engine.espeak_Initialize(2, 0, os.fsencode(Path(loader.get_data_path()).parent), 0)
    if rate <= 0:
        raise ValueError('VOICE')
    pcm = bytearray()
    overflow = False
    callback = ct.CFUNCTYPE(ct.c_int, ct.c_void_p, ct.c_int, ct.c_void_p)

    @callback
    def collect(samples, count, events):
        nonlocal overflow
        if samples and count > 0:
            if len(pcm) + 2 * count > rate * 2 * 45:
                overflow = True
                return 1
            pcm.extend(ct.string_at(samples, 2 * count))
        return 0

    try:
        if engine.espeak_SetVoiceByName(b'vi') != 0:
            raise ValueError('VOICE')
        engine.espeak_SetSynthCallback(collect)
        data = text.encode('utf-8')
        if engine.espeak_Synth(data, ct.c_size_t(len(data)+1), 0, 1, 0, 1, None, None) or not pcm or overflow:
            raise ValueError('VOICE')
        return rate, bytes(pcm)
    finally:
        engine.espeak_Terminate()


def main():
    from .interpreter_r28 import checked_text
    data = sys.stdin.buffer.read(40000001)
    if len(data) > 40000000:
        raise ValueError('LIMIT')
    if sys.argv[1] == 'region':
        sys.stdout.buffer.write(checked_text(recognize(data)).encode('utf-8'))
    elif sys.argv[1] == 'speak':
        import sounddevice as sd
        rate, pcm = synthesize(checked_text(data.decode('utf-8')))
        with sd.RawOutputStream(samplerate=rate, channels=1, dtype='int16') as output:
            output.write(pcm)
        print('ok')


if __name__ == '__main__':
    main()
