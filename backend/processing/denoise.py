import numpy as np
import librosa

def spectral_denoise(y, sr, n_fft=2048, hop_length=512, alpha=2.0, percentile=15):
    """
    alpha: Коефіцієнт агресивності (1.0 - м'яко, 3.0+ - жорстко).
    percentile: Який відсоток звуку вважати шумом (10-50).
    """
    stft = librosa.stft(y, n_fft=n_fft, hop_length=hop_length)
    magnitude, phase = librosa.magphase(stft)

    # Noise Fingerprint (адаптивний)
    noise_sample_frames = int(0.3 * sr / hop_length)
    
    # Якщо є пауза на початку - беремо її, якщо ні - використовуємо загальну статистику
    if noise_sample_frames < magnitude.shape[1]:
        noise_profile = np.mean(magnitude[:, :noise_sample_frames], axis=1, keepdims=True)
    else:
        noise_profile = np.percentile(magnitude, percentile, axis=1, keepdims=True)

    # Розрахунок порогу з урахуванням Alpha
    threshold = noise_profile * alpha

    # М'яка маска
    mask = 1 / (1 + np.exp(-10 * (magnitude - threshold) / (threshold + 1e-10)))
    
    # Змішування (Dry/Wet)
    magnitude_clean = magnitude * mask + magnitude * (1 - mask) * 0.02 

    stft_clean = magnitude_clean * phase
    y_clean = librosa.istft(stft_clean, hop_length=hop_length)

    return y_clean