from scipy.signal import butter, sosfiltfilt  # Змінили імпорт

def bandpass_filter(data, lowcut=300.0, highcut=3400.0, fs=22050, order=5):
    """
    Застосовує смуговий фільтр Баттерворта з нульовим фазовим зсувом.
    Залишає частоти між lowcut та highcut.
    """
    nyq = 0.5 * fs
    low = lowcut / nyq
    high = highcut / nyq
    
    # Захист від виходу за межі Найквіста
    if high >= 1.0: high = 0.99
    if low <= 0.0: low = 0.001 # Додатковий захист знизу
    
    # Створення секцій фільтра другого порядку (SOS)
    sos = butter(order, [low, high], btype='band', output='sos')
    
    # Використовуємо sosfiltfilt замість sosfilt
    # Це прибирає фазові спотворення (затримку сигналу)
    filtered_data = sosfiltfilt(sos, data)
    
    return filtered_data