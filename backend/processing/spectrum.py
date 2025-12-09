import numpy as np
import librosa

def calculate_snr(y):
    """
    Оцінює Signal-to-Noise Ratio (SNR) "наосліп".
    Припускаємо, що найтихіші 10% сигналу - це шум, а решта - сигнал.
    """
    # Розрахунок енергії (RMS) по фреймах
    rms = librosa.feature.rms(y=y)[0]
    
    # Сортуємо енергію фреймів
    sorted_rms = np.sort(rms)
    
    # Беремо 10% найтихіших фреймів як "профіль шуму"
    noise_len = int(len(sorted_rms) * 0.1)
    if noise_len == 0: noise_len = 1
    
    noise_profile = sorted_rms[:noise_len]
    signal_profile = sorted_rms[noise_len:]
    
    # Середня потужність
    noise_power = np.mean(noise_profile ** 2)
    signal_power = np.mean(signal_profile ** 2)
    
    if noise_power < 1e-10: 
        return 100.0 # Ідеальна тиша (уникнення ділення на нуль)

    # Формула SNR у децибелах
    snr = 10 * np.log10(signal_power / noise_power)
    return float(snr)

def get_spectrum_stats(y, sr):
    """
    Повертає розширену статистику сигналу.
    """
    # 1. Пікова частота (Dominant Frequency)
    # Використовуємо rfft (для дійсних чисел), це в 2 рази швидше
    fft_mag = np.abs(np.fft.rfft(y))
    freqs = np.fft.rfftfreq(len(y), 1/sr)
    peak_freq_idx = np.argmax(fft_mag)
    peak_freq = freqs[peak_freq_idx]

    # 2. Спектральний центроїд ("Яскравість" звуку)
    centroid = librosa.feature.spectral_centroid(y=y, sr=sr).mean()

    # 3. SNR (Якість сигналу)
    snr_val = calculate_snr(y)

    return {
        "peak_frequency": float(round(peak_freq, 2)),
        "spectral_centroid": float(round(centroid, 2)),
        "snr": float(round(snr_val, 2))
    }