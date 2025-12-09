import numpy as np
import soundfile as sf
import os

def generate_synthetic_voice(duration, sr):
    """
    Генерує сигнал, схожий на гласні звуки людини (гармонічний ряд).
    Це краще для тесту, ніж чистий синус.
    """
    t = np.linspace(0, duration, int(sr * duration))
    
    # Основна частота (чоловічий голос ~110-120 Гц)
    f0 = 120
    
    # Гармоніки (форманти), що імітують тембр
    voice = 0.6 * np.sin(2 * np.pi * f0 * t) + \
            0.4 * np.sin(2 * np.pi * (f0 * 2) * t) + \
            0.3 * np.sin(2 * np.pi * (f0 * 3) * t) + \
            0.1 * np.sin(2 * np.pi * (f0 * 5) * t)
            
    # Амплітудна модуляція (імітація пауз між словами)
    # Людина говорить складами, тому робимо "хвилі" гучності
    modulation = 0.5 * (1 + np.sin(2 * np.pi * 1.5 * t)) # 1.5 слів на секунду
    voice = voice * modulation
    
    return t, voice

def save_wav(filename, data, sr):
    # Нормалізація перед збереженням, щоб не було кліппінгу
    max_val = np.max(np.abs(data))
    if max_val > 0:
        data = data / max_val * 0.9
    sf.write(filename, data, sr)
    print(f"✅ Створено: {filename}")

# --- ГОЛОВНА ЛОГІКА ---
sr = 22050
duration = 5 # секунд

# 1. Створення "чистого" сигналу
print("Генеруємо синтетичний голос...")
t, clean_voice = generate_synthetic_voice(duration, sr)

# Збережемо і чистий варіант для порівняння (опціонально)
save_wav('test_clean.wav', clean_voice, sr)

# --- СЦЕНАРІЙ 1: Гул мережі (Mains Hum) ---
# Низькочастотний гул (50 Гц), як від поганого кабелю або вітру
hum_noise = 0.4 * np.sin(2 * np.pi * 50 * t) 
case_hum = clean_voice + hum_noise
save_wav('test_case_1_hum.wav', case_hum, sr)

# --- СЦЕНАРІЙ 2: Шипіння (White Noise) ---
# Класичний шум, як на старій касеті або радіо
white_noise = 0.15 * np.random.normal(0, 1, len(t))
case_hiss = clean_voice + white_noise
save_wav('test_case_2_hiss.wav', case_hiss, sr)

# --- СЦЕНАРІЙ 3: Високочастотний писк (Coil Whine) ---
# Писк 6000 Гц. Його дуже легко прибрати фільтром High Cut
whine_noise = 0.2 * np.sin(2 * np.pi * 6000 * t)
case_whine = clean_voice + whine_noise
save_wav('test_case_3_whine.wav', case_whine, sr)

print("\n🎉 Готово! У вас є 3 файли для тестів.")