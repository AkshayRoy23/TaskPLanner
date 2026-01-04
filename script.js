async function send() {
    const input = document.getElementById("input");
    const msg = input.value.trim();
    if (!msg) return;

    input.value = "";

    addMessage(msg, "user");

    const res = await fetch("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: msg })
    });

    const data = await res.json();
    addMessage(data.reply, "ai");
}

function addMessage(text, type) {
    const chat = document.getElementById("chat");
    const msgDiv = document.createElement("div");
    msgDiv.className = `message ${type}`;
    msgDiv.textContent = text;
    chat.appendChild(msgDiv);
    chat.scrollTop = chat.scrollHeight;
}