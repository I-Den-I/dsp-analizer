from flask import Flask, request, send_file, jsonify
import io
import soundfile as sf
import os
import sys
import base64
import numpy as np
import librosa  # Додали для fix_length

# --- ШЛЯХИ ---
current_dir = os.path.dirname(os.path.abspath(__file__)) # Папка backend
root_dir = os.path.dirname(current_dir) # Папка Code (на рівень вище)

# Додаємо шлях, щоб Python бачив папку processing
sys.path.append(current_dir)

# --- ІМПОРТИ МОДУЛІВ ---
from processing.loader import load_audio_file
from processing.denoise import spectral_denoise
from processing.filters import bandpass_filter
from processing.reconstruct import normalize_audio, trim_silence
from processing.visualization import create_plot, create_frequency_comparison, create_snr_plot
from processing.spectrum import get_spectrum_stats

# Вказуємо Flask, що шаблони (HTML) лежать у root_dir
app = Flask(__name__, 
            template_folder=root_dir, 
            static_folder=root_dir,
            static_url_path='')

@app.route('/')
def index():
    return send_file(os.path.join(root_dir, 'index.html'))

@app.route('/api/process', methods=['POST'])
def process_audio():
    if "file" not in request.files:
        return jsonify({"error": "Файл не отримано"}), 400

    file = request.files['file']

    # 1. ОТРИМАННЯ НАЛАШТУВАНЬ
    try:
        denoise_alpha = float(request.form.get('denoise_alpha', 2.0))
        low_cut = float(request.form.get('low_cut', 300.0))
        high_cut = float(request.form.get('high_cut', 3400.0))
    except ValueError:
        return jsonify({"error": "Некоректні параметри"}), 400
    
    # 2. ЗАВАНТАЖЕННЯ
    data, sr = load_audio_file(file)
    if data is None:
        return jsonify({"error": "Помилка читання файлу"}), 400

    # Графіки ВХІДНОГО сигналу
    plot_in_wave = create_plot(data, sr, 'waveform', 'Вхідний сигнал')
    plot_in_spec = create_plot(data, sr, 'spectrum', 'Вхідний спектр')

    # 3. ОБРОБКА
    
    # А: Шумозаглушення
    denoised_data = spectral_denoise(data, sr, alpha=denoise_alpha)
    
    # Б: Фільтрація
    filtered_data = bandpass_filter(denoised_data, fs=sr, lowcut=low_cut, highcut=high_cut)
    
    # --- ЛОГІКА ВИДІЛЕННЯ ШУМУ (Killer Feature) ---
    # Вирівнюємо довжину обробленого сигналу під оригінал (щоб уникнути помилок розмірності)
    filtered_fixed = librosa.util.fix_length(filtered_data, size=len(data))
    # Шум = Оригінал - Оброблений (до обрізки тиші)
    noise_signal = data - filtered_fixed
    
    # В: Обрізка тиші (VAD)
    trimmed_data = trim_silence(filtered_data, top_db=30)
    trimmed_noise = trim_silence(noise_signal, top_db=30)
    
    # Г: Нормалізація
    final_data = normalize_audio(trimmed_data)
    # Нормалізуємо шум, щоб його було чути при прослуховуванні
    final_noise = normalize_audio(trimmed_noise) 

    # Графіки ВИХІДНОГО сигналу
    plot_out_wave = create_plot(final_data, sr, 'waveform', 'Очищений сигнал')
    plot_out_spec = create_plot(final_data, sr, 'spectrum', 'Очищений спектр')

    # --- НОВИЙ ГРАФІК: Порівняння спектрів (АЧХ) ---
    # Порівнюємо оригінал і фінальний результат (обрізаємо до спільної довжини)
    min_len = min(len(data), len(final_data))
    plot_comparison = create_frequency_comparison(data[:min_len], final_data[:min_len], sr)

    # 4. ЕКСПОРТ АУДІО
    def encode_audio(audio_data):
        out_wav = io.BytesIO()
        if len(audio_data.shape) > 1:
            audio_data = audio_data.flatten()
        # Стерео (Dual Mono)
        stereo_data = np.vstack((audio_data, audio_data)).T
        sf.write(out_wav, stereo_data, sr, format="WAV", subtype='PCM_16')
        out_wav.seek(0)
        return base64.b64encode(out_wav.read()).decode('utf-8')

    audio_clean_b64 = encode_audio(final_data)
    audio_noise_b64 = encode_audio(final_noise)

    # 5. СТАТИСТИКА
    stats_input = get_spectrum_stats(data, sr)
    stats_output = get_spectrum_stats(final_data, sr)
    plot_snr = create_snr_plot(stats_input['snr'], stats_output['snr'])
    return jsonify({
        "audio": f"data:audio/wav;base64,{audio_clean_b64}",
        "audio_noise": f"data:audio/wav;base64,{audio_noise_b64}",
        "plots": {
            "input_wave": plot_in_wave,
            "input_spec": plot_in_spec,
            "output_wave": plot_out_wave,
            "output_spec": plot_out_spec,
            "comparison": plot_comparison,
            "snr": plot_snr
        },
        "metrics": {
            "input": stats_input,
            "output": stats_output
        }
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5050, debug=True)