const conversation = document.querySelector("[data-conversation]");
const messageHistory = conversation.querySelector(".inquiry-history");
const thread = conversation.querySelector(".inquiry-thread");
const composer = conversation.querySelector(".inquiry-composer");
const message = composer.elements.namedItem("message");
const sendButton = composer.querySelector('button[type="submit"]');
const error = composer.querySelector(".inquiry-error");
let refreshController = null;
let sending = false;

function scrollToLatest() {
    messageHistory.scrollTop = messageHistory.scrollHeight;
}

function appendMessages(html, scroll = false) {
    if (!html.trim()) {
        return;
    }
    const nearBottom = messageHistory.scrollHeight - messageHistory.scrollTop - messageHistory.clientHeight < 48;
    thread.insertAdjacentHTML("beforeend", html);
    if (scroll || nearBottom) {
        scrollToLatest();
    }
}

async function requestMessages(options = {}) {
    const url = new URL(composer.action);
    const lastMessage = thread.lastElementChild;
    if (lastMessage) {
        url.searchParams.set("after", lastMessage.dataset.messageId);
    }
    const response = await fetch(url, {
        ...options,
        headers: { Accept: "application/json" },
    });
    if (response.redirected) {
        window.location.assign(response.url);
        return "";
    }
    if (!response.headers.get("Content-Type")?.includes("application/json")) {
        throw new Error("The conversation could not be loaded.");
    }
    const result = await response.json();
    if (!response.ok) {
        throw new Error(result.error);
    }
    return result.html;
}

async function refreshMessages() {
    if (sending || refreshController || document.hidden) {
        return;
    }
    const controller = new AbortController();
    refreshController = controller;
    try {
        const html = await requestMessages({ signal: controller.signal });
        if (!controller.signal.aborted) {
            appendMessages(html);
        }
    } catch {
        // The next refresh can recover a temporary connection failure.
    } finally {
        refreshController = null;
    }
}

composer.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (sending) {
        return;
    }
    sending = true;
    refreshController?.abort();
    sendButton.disabled = true;
    message.readOnly = true;
    error.textContent = "";
    try {
        const html = await requestMessages({ method: "POST", body: new FormData(composer) });
        appendMessages(html, true);
        message.value = "";
    } catch (problem) {
        error.textContent = problem.message || "The message could not be sent.";
    } finally {
        sending = false;
        sendButton.disabled = false;
        message.readOnly = false;
        message.focus();
    }
});

message.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        composer.requestSubmit();
    }
});

scrollToLatest();
window.setInterval(refreshMessages, 3000);
document.addEventListener("visibilitychange", refreshMessages);
