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
                <b>Benzerlik Skoru:</b> ${result.similarity_score}%<br>
                <b>Telaffuz Güveni:</b> ${result.pronunciation_confidence}%<br>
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
