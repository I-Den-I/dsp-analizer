document.addEventListener('DOMContentLoaded', () => {
    // --- ОСНОВНІ ЕЛЕМЕНТИ ---
    const fileInput = document.getElementById('audioFile');
    const processBtn = document.getElementById('processBtn');
    const recordBtn = document.getElementById('recordBtn');
    const stopBtn = document.getElementById('stopBtn');
    
    // Графіки (Images)
    const imgInWave = document.getElementById('imgInWave');
    const imgInSpec = document.getElementById('imgInSpec');
    const imgOutWave = document.getElementById('imgOutWave');
    const imgOutSpec = document.getElementById('imgOutSpec');
    // НОВИЙ ГРАФІК
    const imgComparison = document.getElementById('imgComparison');
    
    // Живий Canvas
    const liveCanvas = document.getElementById('liveCanvas');

    // --- ЕЛЕМЕНТИ НАЛАШТУВАНЬ (Слайдери) ---
    const alphaRange = document.getElementById('alphaRange');
    const lowCutRange = document.getElementById('lowCutRange');
    const highCutRange = document.getElementById('highCutRange');
    
    const valAlpha = document.getElementById('valAlpha');
    const valLow = document.getElementById('valLow');
    const valHigh = document.getElementById('valHigh');

    let mediaRecorder;
    let audioChunks = [];
    let liveVisualizerFrame;
    let audioContext;

    // ==========================================
    // 1. ЛОГІКА НАЛАШТУВАНЬ
    // ==========================================
    
    alphaRange.addEventListener('input', (e) => valAlpha.innerText = e.target.value);
    lowCutRange.addEventListener('input', (e) => valLow.innerText = e.target.value);
    highCutRange.addEventListener('input', (e) => valHigh.innerText = e.target.value);

    const presets = {
        'presetLight': { alpha: 1.0, low: 100, high: 7000 },
        'presetStandard': { alpha: 2.0, low: 300, high: 3400 },
        'presetAggressive': { alpha: 3.5, low: 400, high: 3000 },
        'presetRadio': { alpha: 4.0, low: 500, high: 2500 }
    };

    document.querySelectorAll('input[name="preset"]').forEach(radio => {
        radio.addEventListener('change', (e) => {
            const p = presets[e.target.id];
            if (p) {
                alphaRange.value = p.alpha;
                lowCutRange.value = p.low;
                highCutRange.value = p.high;
                valAlpha.innerText = p.alpha;
                valLow.innerText = p.low;
                valHigh.innerText = p.high;
            }
        });
    });

    // ==========================================
    // 2. БАЗОВИЙ ФУНКЦІОНАЛ
    // ==========================================

    fileInput.addEventListener('change', () => {
        const file = fileInput.files[0];
        if (file) {
            const url = URL.createObjectURL(file);
            document.getElementById('audioInput').src = url;
            document.getElementById('recordingStatus').classList.add('d-none');
        }
    });

    window.openModal = function(imgElement) {
        if (!imgElement.src || imgElement.src === window.location.href) return;
        const modal = new bootstrap.Modal(document.getElementById('imageModal'));
        const modalImg = document.getElementById('modalImage');
        const downloadLink = document.getElementById('downloadLink');
        
        modalImg.src = imgElement.src;
        downloadLink.href = imgElement.src;
        modal.show();
    }

    recordBtn.addEventListener('click', async () => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            mediaRecorder = new MediaRecorder(stream);
            audioChunks = [];

            liveCanvas.classList.remove('d-none');
            imgInWave.classList.add('d-none');

            startLiveVisualizer(stream);

            mediaRecorder.ondataavailable = e => audioChunks.push(e.data);
            mediaRecorder.onstop = () => {
                cancelAnimationFrame(liveVisualizerFrame);
                if(audioContext) audioContext.close();
                
                const blob = new Blob(audioChunks, { type: 'audio/webm' });
                const file = new File([blob], "rec.webm", { type: "audio/webm" });
                
                const dt = new DataTransfer();
                dt.items.add(file);
                fileInput.files = dt.files;

                document.getElementById('audioInput').src = URL.createObjectURL(file);
                stream.getTracks().forEach(t => t.stop());
            };

            mediaRecorder.start();
            recordBtn.disabled = true;
            stopBtn.disabled = false;
            document.getElementById('recordingStatus').classList.remove('d-none');
        } catch (err) {
            console.error(err);
            alert("Помилка доступу до мікрофона!");
        }
    });

    stopBtn.addEventListener('click', () => {
        if(mediaRecorder) mediaRecorder.stop();
        recordBtn.disabled = false;
        stopBtn.disabled = true;
        document.getElementById('recordingStatus').classList.add('d-none');
    });

    // ==========================================
    // 3. ВІДПРАВКА НА СЕРВЕР
    // ==========================================
    document.getElementById('uploadForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        if (!fileInput.files[0]) return alert("Оберіть файл!");

        const btn = processBtn;
        const dlBtn = document.getElementById('downloadAudioBtn');
        const originalText = document.getElementById('btnText').innerText;
        
        // Скидаємо UI
        dlBtn.classList.add('d-none'); 
        document.getElementById('noiseSection').classList.add('d-none');
        if(imgComparison) imgComparison.classList.add('d-none'); // Ховаємо старий графік

        const imgSnr = document.getElementById('imgSnr');
        if(imgSnr) imgSnr.classList.add('d-none');

        btn.disabled = true;
        document.getElementById('btnText').innerText = "Обробка...";
        document.getElementById('btnSpinner').classList.remove('d-none');
        document.getElementById('errorAlert').classList.add('d-none');

        const formData = new FormData();
        formData.append('file', fileInput.files[0]);
        formData.append('denoise_alpha', alphaRange.value);
        formData.append('low_cut', lowCutRange.value);
        formData.append('high_cut', highCutRange.value);

        try {
            const res = await fetch('/api/process', { method: 'POST', body: formData });
            const data = await res.json();

            if (data.error) throw new Error(data.error);

            // 1. Аудіо
            document.getElementById('audioOutput').src = data.audio;

            // 2. Логіка "Шум"
            const noiseAudio = document.getElementById('audioNoise');
            const noiseSection = document.getElementById('noiseSection');
            const playNoiseBtn = document.getElementById('playNoiseBtn');

            if (data.audio_noise) {
                noiseAudio.src = data.audio_noise;
                noiseSection.classList.remove('d-none');
                playNoiseBtn.innerHTML = '<i class="bi bi-headphones"></i> Прослухати шум';
                playNoiseBtn.classList.remove('btn-danger');
                playNoiseBtn.classList.add('btn-outline-secondary');

                playNoiseBtn.onclick = () => {
                    if (noiseAudio.paused) {
                        noiseAudio.play();
                        playNoiseBtn.innerHTML = '<i class="bi bi-stop-fill"></i> Зупинити шум';
                        playNoiseBtn.classList.remove('btn-outline-secondary');
                        playNoiseBtn.classList.add('btn-danger');
                    } else {
                        noiseAudio.pause();
                        noiseAudio.currentTime = 0;
                        playNoiseBtn.innerHTML = '<i class="bi bi-headphones"></i> Прослухати шум';
                        playNoiseBtn.classList.remove('btn-danger');
                        playNoiseBtn.classList.add('btn-outline-secondary');
                    }
                };
                noiseAudio.onended = () => {
                    playNoiseBtn.innerHTML = '<i class="bi bi-headphones"></i> Прослухати шум';
                    playNoiseBtn.classList.remove('btn-danger');
                    playNoiseBtn.classList.add('btn-outline-secondary');
                };
            }

            // 3. Кнопка завантаження
            dlBtn.href = data.audio;
            dlBtn.classList.remove('d-none');

            // 4. Графіки основні
            liveCanvas.classList.add('d-none');
            imgInWave.classList.remove('d-none');
            imgInWave.src = data.plots.input_wave;
            imgInSpec.src = data.plots.input_spec;
            imgOutWave.src = data.plots.output_wave;
            imgOutSpec.src = data.plots.output_spec;

            // 5. ГРАФІК ПОРІВНЯННЯ (НОВЕ)
            if (data.plots.comparison && imgComparison) {
                imgComparison.src = data.plots.comparison;
                imgComparison.classList.remove('d-none');
            }

            const imgSnr = document.getElementById('imgSnr');
            if (data.plots.snr && imgSnr) {
                imgSnr.src = data.plots.snr;
                imgSnr.classList.remove('d-none');
            }

            // 6. Статистика
            const sIn = data.metrics.input;
            const sOut = data.metrics.output;
            document.getElementById('statsInputText').innerHTML = 
                `SNR: ${sIn.snr} dB | Центроїд: ${sIn.spectral_centroid} Hz`;
            document.getElementById('statsOutputText').innerHTML = 
                `SNR: ${sOut.snr} dB | Центроїд: ${sOut.spectral_centroid} Hz`;

        } catch (err) {
            document.getElementById('errorAlert').innerText = err.message;
            document.getElementById('errorAlert').classList.remove('d-none');
        } finally {
            btn.disabled = false;
            document.getElementById('btnText').innerText = originalText;
            document.getElementById('btnSpinner').classList.add('d-none');
        }
    });

    // --- Visualizer & Themes (без змін) ---
    function startLiveVisualizer(stream) {
        audioContext = new AudioContext();
        const src = audioContext.createMediaStreamSource(stream);
        const analyzer = audioContext.createAnalyser();
        analyzer.fftSize = 2048;
        src.connect(analyzer);
        const dataArray = new Uint8Array(analyzer.frequencyBinCount);
        const ctx = liveCanvas.getContext('2d');
        const w = liveCanvas.width;
        const h = liveCanvas.height;
        function draw() {
            liveVisualizerFrame = requestAnimationFrame(draw);
            analyzer.getByteTimeDomainData(dataArray);
            const isDark = !document.body.classList.contains('light-theme');
            ctx.fillStyle = isDark ? '#ffffff' : '#f8f9fa'; 
            ctx.fillRect(0, 0, w, h);
            ctx.lineWidth = 2;
            ctx.strokeStyle = '#dc3545';
            ctx.beginPath();
            const sliceWidth = w * 1.0 / analyzer.frequencyBinCount;
            let x = 0;
            for(let i = 0; i < analyzer.frequencyBinCount; i++) {
                const v = dataArray[i] / 128.0;
                const y = v * h/2;
                i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
                x += sliceWidth;
            }
            ctx.stroke();
        }
        draw();
    }

    const themeToggleBtn = document.getElementById('themeToggle');
    const themeIcon = document.getElementById('themeIcon');
    const body = document.body;
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'light') {
        body.classList.add('light-theme');
        themeIcon.classList.replace('bi-sun-fill', 'bi-moon-stars-fill');
        themeIcon.style.color = '#333';
    }
    themeToggleBtn.addEventListener('click', () => {
        body.classList.toggle('light-theme');
        if (body.classList.contains('light-theme')) {
            localStorage.setItem('theme', 'light');
            themeIcon.classList.replace('bi-sun-fill', 'bi-moon-stars-fill');
            themeIcon.style.color = '#333'; 
        } else {
            localStorage.setItem('theme', 'dark');
            themeIcon.classList.replace('bi-moon-stars-fill', 'bi-sun-fill');
            themeIcon.style.color = '#fff';
        }
    });
});