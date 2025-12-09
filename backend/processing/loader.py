import librosa
import numpy as np
import soundfile as sf

def load_audio_file(file_storage, target_sr=22050):
    """
    Завантажує аудіофайл, конвертує в моно та приводить до єдиної частоти дискретизації.
    """
    try:
        # 1. Читання файлу
        # soundfile автоматично нормалізує float значення в діапазон [-1, 1]
        data, sr = sf.read(file_storage, always_2d=False)
        
        # 2. Конвертація Стерео -> Моно (Spatial filtering / Channel reduction)
        if len(data.shape) > 1:
            data = np.mean(data, axis=1)
            
        # 3. Ресемплінг (Resampling) - КРИТИЧНО ВАЖЛИВО
        if sr != target_sr:
            # Використовуємо librosa для якісної інтерполяції
            # Важливо вказати порядок аргументів або імена параметрів
            data = librosa.resample(y=data, orig_sr=sr, target_sr=target_sr)
            sr = target_sr

        # Переконаємось, що тип даних float32 (стандарт для аудіо ML/DSP)
        return data.astype(np.float32), sr
        
    except Exception as e:
        print(f"Error loading audio: {e}")
        return None, None