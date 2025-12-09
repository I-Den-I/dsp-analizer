import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import librosa
import librosa.display
import numpy as np
import io
import base64

plt.style.use('dark_background')

def fig_to_base64(fig):
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=100, facecolor=fig.get_facecolor(), bbox_inches='tight')
    buf.seek(0)
    plt.close(fig)
    return f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode('utf-8')}"

def create_plot(data, sr, plot_type='waveform', title='Signal'):
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.set_facecolor('#1e1e1e')
    fig.patch.set_facecolor('#1e1e1e')

    if plot_type == 'waveform':
        librosa.display.waveshow(data, sr=sr, alpha=0.8, color='#00dbde', ax=ax)
        ax.set_xlabel('Time (s)', color='gray')
        ax.set_ylabel('Amplitude', color='gray')
        
    elif plot_type == 'spectrum':
        D = librosa.amplitude_to_db(np.abs(librosa.stft(data)), ref=np.max)
        img = librosa.display.specshow(D, sr=sr, x_axis='time', y_axis='log', ax=ax, cmap='magma')
        cbar = fig.colorbar(img, ax=ax, format='%+2.0f dB')
        cbar.ax.yaxis.set_tick_params(color='white')
        cbar.outline.set_edgecolor('gray')
        plt.setp(plt.getp(cbar.ax.axes, 'yticklabels'), color='gray')
        ax.set_xlabel('Time (s)', color='gray')
        ax.set_ylabel('Frequency (Hz)', color='gray')

    ax.set_title(title, color='white', fontsize=12)
    ax.tick_params(axis='x', colors='gray')
    ax.tick_params(axis='y', colors='gray')
    ax.grid(True, alpha=0.2, color='white', linestyle='--')
    
    return fig_to_base64(fig)

# --- НОВА ФУНКЦІЯ: Порівняння спектрів (АЧХ) ---
def create_frequency_comparison(y_in, y_out, sr):
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.set_facecolor('#1e1e1e')
    fig.patch.set_facecolor('#1e1e1e')

    # Розрахунок спектру (PSD - Power Spectral Density)
    # Використовуємо welch або просто усреднений FFT
    n_fft = 2048
    D_in = np.abs(librosa.stft(y_in, n_fft=n_fft))
    D_out = np.abs(librosa.stft(y_out, n_fft=n_fft))
    
    # Середнє значення по часу (щоб отримати лінію частот)
    mag_in = np.mean(D_in, axis=1)
    mag_out = np.mean(D_out, axis=1)
    
    # Перевід в dB
    db_in = librosa.amplitude_to_db(mag_in, ref=np.max)
    db_out = librosa.amplitude_to_db(mag_out, ref=np.max)
    
    # Частотна вісь
    freqs = librosa.fft_frequencies(sr=sr, n_fft=n_fft)

    # Малюємо
    ax.plot(freqs, db_in, label='Вхідний (шум)', color='#ff4444', alpha=0.7, linewidth=1.5)
    ax.plot(freqs, db_out, label='Вихідний (чистий)', color='#00dbde', alpha=0.9, linewidth=1.5)
    
    ax.set_xscale('log') # Логарифмічна шкала частот (як чує вухо)
    ax.set_xlim(20, sr/2) # Від 20 Гц до Найквіста
    ax.set_ylim(top=0)
    
    ax.set_title("Порівняння частотного спектру (АЧХ)", color='white')
    ax.set_xlabel("Frequency (Hz) - Log Scale", color='gray')
    ax.set_ylabel("Magnitude (dB)", color='gray')
    ax.legend(facecolor='#1e1e1e', labelcolor='white')
    ax.grid(True, alpha=0.2, which='both')
    ax.tick_params(colors='gray')

    return fig_to_base64(fig)

def create_snr_plot(snr_in, snr_out):
    """
    Малює стовпчикову діаграму порівняння SNR (Signal-to-Noise Ratio).
    """
    fig, ax = plt.subplots(figsize=(6, 4))
    
    # Кольори фону
    ax.set_facecolor('#1e1e1e')
    fig.patch.set_facecolor('#1e1e1e')
    
    # Дані
    # Якщо SNR занадто малий (наприклад -100), ставимо 0 для краси графіка
    val_in = max(0, snr_in)
    val_out = max(0, snr_out)
    
    values = [val_in, val_out]
    labels = ['Вхідний', 'Вихідний']
    colors = ['#ff4444', '#00dbde'] # Червоний (Шум) -> Блакитний (Чисто)
    
    # Малюємо стовпчики
    bars = ax.bar(labels, values, color=colors, width=0.5, zorder=3)
    
    # Додаємо підписи значень над стовпчиками
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                f'{height:.1f} dB',
                ha='center', va='bottom', color='white', fontweight='bold', fontsize=11)
    
    # Налаштування осей
    ax.set_title('Якість сигналу (SNR)', color='white', pad=20)
    ax.set_ylabel('dB', color='gray')
    ax.tick_params(colors='gray', axis='x', labelsize=11)
    ax.tick_params(colors='gray', axis='y')
    
    # Сітка тільки по горизонталі
    ax.grid(axis='y', alpha=0.1, color='white', linestyle='--', zorder=0)
    
    # Прибираємо рамки зверху і справа
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['bottom'].set_color('#444')
    ax.spines['left'].set_color('#444')

    # Розширюємо межі по Y, щоб вліз текст
    ax.set_ylim(0, max(values) * 1.25 + 1) 
    
    return fig_to_base64(fig)