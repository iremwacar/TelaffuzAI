const words = [
  { level: "Kolay", text: "araba" },
  { level: "Kolay", text: "masa" },
  { level: "Orta", text: "televizyon" },
  { level: "Zor", text: "psikiyatri" }
];

const container = document.getElementById("cards-container");
const resultDiv = document.getElementById("result");
const feedbackP = document.getElementById("feedback");

words.forEach(word => {
  const card = document.createElement("div");
  card.className = "card";
  card.innerHTML = `<h3>${word.text}</h3><p>${word.level}</p><button>Ses Kaydet</button>`;
  
  const btn = card.querySelector("button");
  btn.addEventListener("click", () => recordAndSend(word.text));

  container.appendChild(card);
});

async function recordAndSend(targetWord) {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  const mediaRecorder = new MediaRecorder(stream);
  const chunks = [];

  mediaRecorder.ondataavailable = e => chunks.push(e.data);
  mediaRecorder.onstop = async () => {
    const blob = new Blob(chunks, { type: 'audio/webm' });
    const formData = new FormData();
    formData.append("audio", blob, "recording.webm");
    formData.append("target", targetWord);

    const res = await fetch("http://127.0.0.1:5000/analyze", {
      method: "POST",
      body: formData
    });
    const data = await res.json();
    feedbackP.textContent = `${data.feedback} (%${data.score})`;
    resultDiv.classList.remove("hidden");
  };

  mediaRecorder.start();
  alert("Konuşmaya başlayın...");
  setTimeout(() => mediaRecorder.stop(), 3000);
}
