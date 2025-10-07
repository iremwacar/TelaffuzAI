from flask import Flask, request, jsonify, render_template
from faster_whisper import WhisperModel
from difflib import SequenceMatcher
from g2pkk import G2p
import os
import uuid

# -----------------------
# Frontend klasör yolları
# -----------------------
template_dir = os.path.join(os.getcwd(), "../frontend/templates")
static_dir   = os.path.join(os.getcwd(), "../frontend/static")

app = Flask(
    __name__,
    template_folder=template_dir,
    static_folder=static_dir
)

# -----------------------
# Modeller ve Fonksiyonlar
# -----------------------
model = WhisperModel("base", device="cpu")
g2p = G2p()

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

# -----------------------
# Ana Sayfa
# -----------------------
@app.route("/", methods=["GET"])
def home():
    return render_template("index.html")

# -----------------------
# /analyze Endpoint
# -----------------------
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

        # Faster-Whisper transkripsiyonu
        segments, _ = model.transcribe(temp_path, language="tr")
        said_text = " ".join([seg.text for seg in segments]).strip().lower()

        # Confidence hesaplama (segment bazlı log olasılık ortalaması)
        segment_scores = [getattr(seg, "avg_logprob", 0) for seg in segments]
        confidence = round((sum(segment_scores) / len(segment_scores) + 1) * 50, 2) if segment_scores else 0

        # Benzerlik ve fonem analizi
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
            "similarity_score": score,
            "pronunciation_confidence": confidence,
            "feedback": feedback
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if 'temp_path' in locals() and os.path.exists(temp_path):
            os.remove(temp_path)

if __name__ == "__main__":
    app.run(debug=True)
