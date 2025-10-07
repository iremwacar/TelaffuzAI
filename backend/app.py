from flask import Flask, request, jsonify
import whisper
import os
import uuid
from difflib import SequenceMatcher
from g2pkk import G2p

app = Flask(__name__)
model = whisper.load_model("base")
g2p = G2p()


# -------------------------
# Yardımcı Fonksiyonlar
# -------------------------
def get_phonemes(text):
    text = text.lower().strip()
    phonemes = g2p(text)
    return [p for p in phonemes if p.isalpha()]

def similarity(a, b):
    return round(SequenceMatcher(None, a.lower(), b.lower()).ratio() * 100, 2)

def phoneme_difference(target_phonemes, user_phonemes):
    diffs = []
    for i, t in enumerate(target_phonemes):
        if i < len(user_phonemes):
            if t != user_phonemes[i]:
                diffs.append(t)
        else:
            diffs.append(t)
    return diffs


# -------------------------
# Ana Sayfa (Frontend)
# -------------------------
@app.route("/", methods=["GET"])
def home():
    return """
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <title>Konuşma Terapisi Asistanı 🎤</title>
        <style>
            body {
                font-family: 'Segoe UI', sans-serif;
                background: #f7f9fc;
                text-align: center;
                padding: 40px;
            }
            h1 {
                color: #2d2d2d;
            }
            .card {
                background: white;
                width: 400px;
                margin: 40px auto;
                padding: 20px;
                border-radius: 16px;
                box-shadow: 0 4px 12px rgba(0,0,0,0.1);
            }
            button {
                background: #4a90e2;
                border: none;
                color: white;
                padding: 10px 20px;
                margin: 10px;
                border-radius: 10px;
                cursor: pointer;
                font-size: 16px;
            }
            button:disabled {
                background: #aaa;
                cursor: not-allowed;
            }
            .result {
                margin-top: 20px;
                background: #eef3fb;
                padding: 10px;
                border-radius: 8px;
            }
        </style>
    </head>
    <body>
        <h1>🗣️ Konuşma Terapisi Asistanı</h1>
        <div class="card">
            <p><b>Hedef Kelime:</b></p>
            <input id="target" type="text" value="merhaba" style="font-size:16px; padding:5px; border-radius:6px; border:1px solid #ccc;">
            <br><br>
            <button id="recordBtn">🎙️ Kaydı Başlat</button>
            <button id="stopBtn" disabled>⏹️ Kaydı Durdur</button>
            <br><br>
            <audio id="audioPlayer" controls style="display:none;"></audio>
            <div class="result" id="resultBox"></div>
        </div>

        <script>
        let mediaRecorder;
        let audioChunks = [];
        const recordBtn = document.getElementById('recordBtn');
        const stopBtn = document.getElementById('stopBtn');
        const audioPlayer = document.getElementById('audioPlayer');
        const resultBox = document.getElementById('resultBox');

        recordBtn.onclick = async () => {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            mediaRecorder = new MediaRecorder(stream);
            audioChunks = [];

            mediaRecorder.ondataavailable = event => {
                audioChunks.push(event.data);
            };
            mediaRecorder.onstop = async () => {
                const audioBlob = new Blob(audioChunks, { type: 'audio/wav' });
                const audioUrl = URL.createObjectURL(audioBlob);
                audioPlayer.src = audioUrl;
                audioPlayer.style.display = 'block';

                // Ses dosyasını Flask'a gönder
                const formData = new FormData();
                formData.append('audio', audioBlob, 'recording.wav');
                formData.append('target', document.getElementById('target').value);

                resultBox.innerHTML = "⏳ Analiz ediliyor...";
                const response = await fetch('/analyze', {
                    method: 'POST',
                    body: formData
                });
                const result = await response.json();

                if (result.error) {
                    resultBox.innerHTML = "❌ Hata: " + result.error;
                } else {
                    resultBox.innerHTML = `
                        <b>Dediğin:</b> ${result.said}<br>
                        <b>Puan:</b> ${result.score}%<br>
                        <b>Geri Bildirim:</b> ${result.feedback}
                    `;
                }
            };

            mediaRecorder.start();
            recordBtn.disabled = true;
            stopBtn.disabled = false;
        };

        stopBtn.onclick = () => {
            mediaRecorder.stop();
            recordBtn.disabled = false;
            stopBtn.disabled = true;
        };
        </script>
    </body>
    </html>
    """


# -------------------------
# Ses Analizi Endpoint
# -------------------------
@app.route("/analyze", methods=["POST"])
def analyze():
    try:
        if "audio" not in request.files or "target" not in request.form:
            return jsonify({"error": "Eksik veri: 'audio' ve 'target' gereklidir."}), 400

        audio_file = request.files["audio"]
        target_word = request.form["target"].strip().lower()

        os.makedirs("temp", exist_ok=True)
        file_id = str(uuid.uuid4())
        temp_path = os.path.join("temp", f"{file_id}.wav")
        audio_file.save(temp_path)

        # Whisper transkripsiyonu
        result = model.transcribe(temp_path, language="tr")
        said_text = result["text"].strip().lower()

        # Skor ve fonem analizi
        score = similarity(said_text, target_word)
        target_phonemes = get_phonemes(target_word)
        user_phonemes = get_phonemes(said_text)
        diff = phoneme_difference(target_phonemes, user_phonemes)

        if diff:
            wrongs = ", ".join(set(diff))
            feedback = f"'{said_text}' dedin. '{wrongs}' seslerini doğru telaffuz etmedin."
        else:
            feedback = "Harika, tüm sesleri doğru söyledin! 🎉"

        return jsonify({
            "said": said_text,
            "score": score,
            "feedback": feedback
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if 'temp_path' in locals() and os.path.exists(temp_path):
            os.remove(temp_path)


if __name__ == "__main__":
    app.run(debug=True)
