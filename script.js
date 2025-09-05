const BASE_URL = "http://127.0.0.1:5000";

const chatBox = document.getElementById("chat-messages");
const userInput = document.getElementById("userInput");
const sendBtn = document.getElementById("sendBtn");
const languageSelect = document.getElementById("languageSelect");

// Add message to chat box
function addMessage(text, sender) {
  const msgDiv = document.createElement("div");
  msgDiv.classList.add(sender === "user" ? "user-message" : "bot-message");
  msgDiv.innerHTML = text.replace(/\n/g, "<br>");
  chatBox.appendChild(msgDiv);
  chatBox.scrollTop = chatBox.scrollHeight;
}

// Add loading indicator
function addLoadingMessage() {
  const msgDiv = document.createElement("div");
  msgDiv.classList.add("bot-message", "loading");
  msgDiv.id = "loading-message";
  msgDiv.innerHTML = "🤖 Typing...";
  chatBox.appendChild(msgDiv);
  chatBox.scrollTop = chatBox.scrollHeight;
}

// Remove loading
function removeLoadingMessage() {
  const loading = document.getElementById("loading-message");
  if (loading) loading.remove();
}

// Send user message
async function sendMessage() {
  const message = userInput.value.trim();
  const language = languageSelect.value;
  if (!message) return;

  addMessage(message, "user");
  userInput.value = "";
  addLoadingMessage();

  try {
    const res = await fetch(`${BASE_URL}/api/message`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, language })
    });
    removeLoadingMessage();

    if (!res.ok) {
      addMessage(`⚠️ Error: Server responded with status ${res.status}`, "bot");
      return;
    }

    const data = await res.json();
    addMessage(data.reply || "⚠️ No reply received from server.", "bot");

  } catch (err) {
    removeLoadingMessage();
    addMessage("❌ Could not connect to the server. Make sure Flask is running.", "bot");
    console.error("Error:", err);
  }
}

// Event listeners
sendBtn.addEventListener("click", sendMessage);
userInput.addEventListener("keypress", (e) => {
  if (e.key === "Enter") sendMessage();
});
