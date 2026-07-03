/**
 * chat.js — AI Chat Controller (chat.html only)
 * Connects to POST /api/chat with optional prediction context for personalisation.
 * AgentRouter-powered, doctor-like responses, bilingual.
 */

const chatHistory = [];

document.addEventListener('DOMContentLoaded', () => {
    const form      = document.getElementById('chat-form');
    const input     = document.getElementById('chat-input');
    const sendBtn   = document.getElementById('chat-send-btn');
    const clearBtn  = document.getElementById('chat-clear-btn');
    const messagesEl = document.getElementById('chat-messages');

    if (!form) return;

    // Load last prediction context from sessionStorage (set by results.js after assessment)
    let predictionContext = null;
    try {
        const stored = sessionStorage.getItem('diabetes_ai_last_result');
        if (stored) predictionContext = JSON.parse(stored);
    } catch (_) {}

    // Initial welcome message
    appendMessage(messagesEl,
        "Hello! I'm **Dr. DiabetesAI**, your personal health assistant. " +
        (predictionContext
            ? `I can see your latest assessment results — feel free to ask me about your **${predictionContext.risk_group} risk** profile, diet plan, or exercise recommendations.`
            : "I'm ready to help you with diabetes prevention, nutrition, and lifestyle guidance.") +
        "\n\nWhat would you like to discuss today?",
        'assistant'
    );

    // ── Auto-resize textarea ──
    input.addEventListener('input', () => {
        input.style.height = 'auto';
        input.style.height = Math.min(input.scrollHeight, 140) + 'px';
    });

    // ── Submit on Enter (Shift+Enter = newline) ──
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            form.requestSubmit();
        }
    });

    // ── Suggestion chips ──
    document.querySelectorAll('.suggestion-chip').forEach(btn => {
        btn.addEventListener('click', () => {
            const text = btn.dataset.en || btn.dataset.ar || btn.textContent.trim();
            input.value = text;
            input.dispatchEvent(new Event('input'));
            input.focus();
            // Hide suggestions after first use
            document.getElementById('chat-suggestions')?.classList.add('hidden');
        });
    });

    // ── Clear chat ──
    clearBtn?.addEventListener('click', () => {
        chatHistory.length = 0;
        messagesEl.innerHTML = '';
        appendMessage(messagesEl,
            "Chat cleared. I'm here whenever you're ready — just type your question.",
            'assistant'
        );
        document.getElementById('chat-suggestions')?.classList.remove('hidden');
    });

    // ── Form submit ──
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const message = input.value.trim();
        if (!message) return;

        document.getElementById('chat-suggestions')?.classList.add('hidden');

        appendMessage(messagesEl, message, 'user');
        input.value = '';
        input.style.height = 'auto';
        sendBtn.disabled = true;

        const typingId = appendTyping(messagesEl);

        try {
            const res = await fetch('/api/chat', {
                method:  'POST',
                headers: { 'Content-Type': 'application/json' },
                body:    JSON.stringify({
                    message,
                    history: chatHistory.slice(-10),
                    context: predictionContext   // may be null — backend handles gracefully
                })
            });

            removeTyping(typingId);
            const data = await res.json();
            const answer = data.answer || 'Sorry, I could not generate a response.';

            appendMessage(messagesEl, answer, 'assistant');

            chatHistory.push({ role: 'user',      content: message });
            chatHistory.push({ role: 'assistant', content: answer  });

        } catch (_) {
            removeTyping(typingId);
            appendMessage(messagesEl,
                'Connection error. Please check your network and try again.',
                'assistant'
            );
        } finally {
            sendBtn.disabled = false;
            input.focus();
        }
    });
});


// ── Helpers ──────────────────────────────────────────────────────────────────

function appendMessage(container, text, role) {
    const isAssistant = role === 'assistant';

    const row = document.createElement('div');
    row.className = `flex items-start gap-2.5 ${isAssistant ? '' : 'flex-row-reverse'}`;

    // Avatar
    const av = document.createElement('div');
    av.className = `w-8 h-8 rounded-xl flex items-center justify-center flex-shrink-0 mt-1 ${
        isAssistant ? 'bg-primary/10 dark:bg-primary-fixed/10' : 'bg-secondary/10 dark:bg-secondary-fixed/10'
    }`;
    av.innerHTML = `<span class="material-symbols-outlined text-[17px] ${
        isAssistant ? 'text-primary dark:text-primary-fixed' : 'text-secondary dark:text-secondary-fixed'
    }" style="font-variation-settings:'FILL' 1;">${isAssistant ? 'smart_toy' : 'person'}</span>`;

    // Bubble
    const bubble = document.createElement('div');
    bubble.className = isAssistant ? 'chat-bubble-assistant' : 'chat-bubble-user';

    // Render basic markdown: **bold**, line breaks
    const html = text
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/\n/g, '<br>');
    bubble.innerHTML = html;

    row.appendChild(av);
    row.appendChild(bubble);
    container.appendChild(row);
    container.scrollTo({ top: container.scrollHeight, behavior: 'smooth' });
}

function appendTyping(container) {
    const id  = 'typing-' + Date.now();
    const row = document.createElement('div');
    row.id    = id;
    row.className = 'flex items-start gap-2.5';
    row.innerHTML = `
        <div class="w-8 h-8 rounded-xl bg-primary/10 dark:bg-primary-fixed/10 flex items-center justify-center flex-shrink-0 mt-1">
            <span class="material-symbols-outlined text-[17px] text-primary dark:text-primary-fixed" style="font-variation-settings:'FILL' 1;">smart_toy</span>
        </div>
        <div class="chat-bubble-assistant flex items-center gap-1.5 !py-4">
            <span class="w-2 h-2 rounded-full bg-primary/50 animate-bounce" style="animation-delay:0ms"></span>
            <span class="w-2 h-2 rounded-full bg-primary/50 animate-bounce" style="animation-delay:120ms"></span>
            <span class="w-2 h-2 rounded-full bg-primary/50 animate-bounce" style="animation-delay:240ms"></span>
        </div>`;
    container.appendChild(row);
    container.scrollTo({ top: container.scrollHeight, behavior: 'smooth' });
    return id;
}

function removeTyping(id) {
    document.getElementById(id)?.remove();
}
