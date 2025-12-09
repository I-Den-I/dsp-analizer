import numpy as np
import librosa

def trim_silence(y, top_db=30):
    """
    Обрізає тишу на початку і в кінці файлу (Voice Activity Detection - VAD).
    top_db: Поріг у децибелах нижче пікового значення, що вважається тишею.
            30 dB - стандартне значення для запису голосу в кімнаті.
    """
    # librosa.effects.trim повертає (сигнал, індекс_обрізки)
    # нас цікавить тільки сигнал
    y_trimmed, _ = librosa.effects.trim(y, top_db=top_db)
    return y_trimmed

def normalize_audio(y, headroom=0.9):
    """
    Нормалізує амплітуду сигналу.
    headroom=0.9 гарантує відсутність кліппінгу (Inter-sample peaks).
    """
    # Перевірка на "порожній" або "тихий" сигнал, щоб не ділити на нуль
    if np.max(np.abs(y)) == 0:
        return y
        
    # Стандартна нормалізація до 1.0
    y_norm = librosa.util.normalize(y)
    
    # Зменшуємо до 90% (запас -1dB)
    return y_norm * headroom