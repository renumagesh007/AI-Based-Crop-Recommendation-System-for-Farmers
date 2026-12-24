document.addEventListener("DOMContentLoaded", function () {
    const sidebarToggle = document.getElementById("sidebarToggleBtn");
    const sidebar = document.getElementById("agriSidebar");
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener("click", function () {
            sidebar.classList.toggle("show");
        });
    }
});

/**
 * Helper to populate form inputs from saved latest Soil or Weather records
 */
function fillInputsFromDataset(datasetObj) {
    Object.entries(datasetObj).forEach(([fieldId, value]) => {
        const el = document.getElementById(fieldId);
        if (el && value !== null && value !== undefined && value !== "") {
            el.value = value;
        }
    });
}

/**
 * Leaf image live preview before upload
 */
function previewLeafImage(input) {
    const previewImg = document.getElementById("leafPreviewImg");
    const placeholder = document.getElementById("leafPreviewPlaceholder");
    if (!input.files || !input.files[0] || !previewImg) return;
    const reader = new FileReader();
    reader.onload = function (e) {
        previewImg.src = e.target.result;
        previewImg.classList.remove("d-none");
        if (placeholder) placeholder.classList.add("d-none");
    };
    reader.readAsDataURL(input.files[0]);
}

/**
 * Bilingual Voice Assistant + Chatbot Controller
 */
window.AgriAssistant = {
    speakText: function (text, lang) {
        if (!("speechSynthesis" in window)) return;
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = lang === "ta" ? "ta-IN" : "en-US";
        utterance.rate = 0.96;
        window.speechSynthesis.speak(utterance);
    },

    startVoiceRecognition: function (lang, onResult, onStatus) {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRecognition) {
            onStatus("Voice recognition is not supported in this browser. Please type your question below.");
            return;
        }
        const recognition = new SpeechRecognition();
        recognition.lang = lang === "ta" ? "ta-IN" : "en-US";
        recognition.interimResults = false;
        recognition.maxAlternatives = 1;

        onStatus(lang === "ta" ? "கேட்கிறது... பேசுங்கள்" : "Listening... please speak");
        recognition.onresult = function (event) {
            const transcript = event.results[0][0].transcript;
            onResult(transcript);
            onStatus("");
        };
        recognition.onerror = function (event) {
            onStatus("Voice input fallback active (" + event.error + "). You can type your question.");
        };
        recognition.onend = function () {
            // Keep UI clean
        };
        recognition.start();
    }
};
