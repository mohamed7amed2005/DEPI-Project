/**
 * results.js — Results Dashboard Controller
 * Bound exclusively to templates/results.html
 * Reads ?id=<record_id> from the URL and fetches /api/result/<id>
 */

document.addEventListener('DOMContentLoaded', async () => {
    // Only run on the results page
    if (!document.getElementById('results-risk-circle')) return;

    const params   = new URLSearchParams(window.location.search);
    const recordId = params.get('id');

    if (!recordId) {
        showError('No result ID provided. Please complete the assessment first.');
        return;
    }

    let currentRecord = null;

    try {
        const response = await fetch(`/api/result/${recordId}`);
        if (!response.ok) {
            const err = await response.json();
            showError(err.error || 'Result not found.');
            return;
        }
        currentRecord = await response.json();

        // Save to sessionStorage so the chat page can use it as AI context
        try {
            sessionStorage.setItem('diabetes_ai_last_result', JSON.stringify(currentRecord));
        } catch (_) {}

        renderResults(currentRecord);
        initSidebarChat(currentRecord);
    } catch (e) {
        showError('Failed to load results. Please check your connection.');
    }

    // PDF download button — pass current language
    document.getElementById('results-pdf-btn')?.addEventListener('click', () => {
        const lang = document.documentElement.lang === 'ar' ? 'ar' : 'en';
        window.location.href = `/api/report?id=${recordId}&lang=${lang}`;
    });
});


function renderResults(record) {
    // --- 1. Risk Gauge ---
    const prob = record.probability ?? 0;
    const pct  = Math.round(prob * 100);
    const isHigh = record.risk_group === 'High' || prob >= 0.5;

    const percentEl = document.getElementById('results-risk-percent');
    const circleEl  = document.getElementById('results-risk-circle');
    const badgeEl   = document.getElementById('results-risk-badge');

    if (percentEl) percentEl.textContent = `${pct}%`;

    if (circleEl) {
        // Animate after short delay for visual effect
        setTimeout(() => {
            circleEl.style.strokeDashoffset = String(440 - 440 * prob);
            circleEl.style.stroke = isHigh ? '#ba1a1a' : '#006c49';
        }, 200);
    }

    const isAr = document.documentElement.lang === 'ar';
    if (badgeEl) {
        badgeEl.textContent         = isHigh ? (isAr ? 'خطر مرتفع' : 'High Risk') : (isAr ? 'خطر منخفض' : 'Low Risk');
        badgeEl.style.backgroundColor = isHigh ? '#ba1a1a' : '#006c49';
    }

    // --- 2. BMI ---
    const bmi     = parseFloat(record.bmi ?? 0);
    const bmiCat  = record.bmi_category ?? 'N/A';
    const heightM = (record.height ?? 170) / 100;

    const bmiValEl  = document.getElementById('results-bmi-val');
    const bmiCatEl  = document.getElementById('results-bmi-category');
    const bmiRangeEl = document.getElementById('results-bmi-range');

    if (bmiValEl)  bmiValEl.textContent  = bmi.toFixed(2);
    if (bmiCatEl) {
        // Translate BMI category if Arabic
        let catText = bmiCat;
        if (isAr) {
            const arCats = {
                'Underweight':   'تحت الوزن الطبيعي',
                'Normal Weight': 'وزن طبيعي',
                'Overweight':    'وزن زائد',
                'Obese':         'سمنة'
            };
            catText = arCats[bmiCat] || bmiCat;
        }
        bmiCatEl.textContent = catText;
        const catColors = {
            'Underweight':   '#e28743',
            'Normal Weight': '#006c49',
            'Overweight':    '#fd7e14',
        };
        bmiCatEl.style.color = catColors[bmiCat] ?? '#ba1a1a';
    }
    if (bmiRangeEl) {
        const minKg = (18.5 * heightM * heightM).toFixed(1);
        const maxKg = (24.9 * heightM * heightM).toFixed(1);
        bmiRangeEl.textContent = `${minKg} – ${maxKg} kg`;
    }

    // --- 3. Calories ---
    const maintEl = document.getElementById('results-calories-maintenance');
    const recEl   = document.getElementById('results-calories-recommended');
    if (maintEl) maintEl.textContent = `${Math.round(record.maintenance_calories ?? 0)} kcal`;
    if (recEl)   recEl.textContent   = `${Math.round(record.recommended_calories ?? 0)} kcal`;

    // --- 4. Recommendations ---
    const recs = record.recommendations ?? {};
    populateList('results-diet-list',      recs.diet      ?? []);
    populateList('results-exercise-list',  recs.exercise  ?? []);
    populateList('results-lifestyle-list', recs.lifestyle ?? []);
}

function populateList(id, items) {
    const el = document.getElementById(id);
    if (!el) return;
    el.innerHTML = '';
    const isAr = document.documentElement.lang === 'ar';
    if (!items.length) {
        el.innerHTML = `<li class="text-on-surface-variant dark:text-gray-500 italic">${isAr ? 'لم يتم إنشاء توصيات.' : 'No recommendations generated.'}</li>`;
        return;
    }
    items.forEach(tip => {
        const li      = document.createElement('li');
        li.textContent = tip;
        el.appendChild(li);
    });
}

function showError(message) {
    const main = document.querySelector('main');
    if (main) {
        main.innerHTML = `
            <div class="max-w-container-max mx-auto px-md py-xl flex flex-col items-center justify-center gap-md text-center">
                <span class="material-symbols-outlined text-6xl text-error">error</span>
                <h2 class="font-headline-md text-headline-md font-bold text-on-surface dark:text-white">Results Unavailable</h2>
                <p class="font-body-md text-body-md text-on-surface-variant dark:text-gray-400">${message}</p>
                <a href="/prediction" class="bg-primary text-on-primary px-lg py-3 rounded-xl font-label-md font-bold shadow-lg shadow-primary/20">
                    Start New Assessment
                </a>
            </div>
        `;
    }
}


/**
 * Sliding Chatbot Sidebar Drawer Controller
 */
function initSidebarChat(record) {
    const sidebar = document.getElementById('chat-sidebar');
    const backdrop = document.getElementById('chat-sidebar-backdrop');
    const openBtn = document.getElementById('results-chat-btn');
    const closeBtn = document.getElementById('close-chat-sidebar');
    
    const chatForm = document.getElementById('sidebar-chat-form');
    const chatInput = document.getElementById('sidebar-chat-input');
    const messagesContainer = document.getElementById('sidebar-chat-messages');
    
    const isAr = document.documentElement.lang === 'ar';
    let chatHistory = [];

    // --- Sidebar Animation Actions ---
    function openSidebar() {
        sidebar.classList.remove('translate-x-full');
        backdrop.classList.remove('hidden');
        setTimeout(() => {
            backdrop.classList.add('opacity-100');
        }, 10);
        
        // Auto scroll to bottom
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    function closeSidebar() {
        sidebar.classList.add('translate-x-full');
        backdrop.classList.remove('opacity-100');
        setTimeout(() => {
            backdrop.classList.add('hidden');
        }, 300);
    }

    openBtn?.addEventListener('click', openSidebar);
    closeBtn?.addEventListener('click', closeSidebar);
    backdrop?.addEventListener('click', closeSidebar);

    // --- Initing Chat Messages ---
    function appendMessage(sender, text, isMarkdown = false) {
        const wrapper = document.createElement('div');
        wrapper.className = `flex ${sender === 'user' ? 'justify-end' : 'justify-start'} w-full animate-fade-in`;

        const bubble = document.createElement('div');
        bubble.className = `max-w-[85%] rounded-2xl px-md py-sm text-sm shadow-md leading-relaxed ${
            sender === 'user' 
                ? 'bg-primary text-on-primary rounded-tr-none' 
                : 'bg-surface-variant text-on-surface-variant rounded-tl-none border border-outline-variant/10'
        }`;

        if (isMarkdown) {
            // Very basic HTML converter for lists/newlines to keep design tidy
            let formatted = text
                .replace(/\n/g, '<br/>')
                .replace(/\*\*(.*?)\*\*/g, '<b>$1</b>')
                .replace(/-\s(.*?)<br\/>/g, '• $1<br/>');
            bubble.innerHTML = formatted;
        } else {
            bubble.textContent = text;
        }

        wrapper.appendChild(bubble);
        messagesContainer.appendChild(wrapper);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    // Welcoming text
    const probPct = Math.round((record.probability ?? 0) * 100);
    const weightKg = record.weight ?? 'N/A';
    const welcomeText = isAr
        ? `مرحباً! أنا د. ديابيتس، مساعدك الذكي. لقد قمت بمراجعة بياناتك الحيوية (مستوى خطر الإصابة بالسكري: ${probPct}%، الوزن: ${weightKg} كجم). كيف يمكنني تعديل نظامك الغذائي أو نشاطك الرياضي وتفصيل الخطة لتناسب يومك بشكل أفضل؟`
        : `Hello! I am Dr. DiabetesAI, your smart assistant. I have reviewed your clinical assessment profile (Diabetes risk probability: ${probPct}%, Weight: ${weightKg} kg). How can I adapt or customize your diet and fitness guidance to suit you better?`;

    appendMessage('assistant', welcomeText);

    // --- Submitting Messages ---
    chatForm?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const userMsg = chatInput.value.trim();
        if (!userMsg) return;

        chatInput.value = '';
        appendMessage('user', userMsg);

        // Add user message to local history
        chatHistory.push({"role": "user", "content": userMsg});

        // Add loading bubble indicator
        const loadingWrapper = document.createElement('div');
        loadingWrapper.className = "flex justify-start w-full animate-pulse";
        loadingWrapper.id = "sidebar-loading-bubble";
        loadingWrapper.innerHTML = `
            <div class="bg-surface-variant text-on-surface-variant rounded-2xl rounded-tl-none px-md py-sm text-xs border border-outline-variant/10 italic">
                ${isAr ? 'دكتور ديابيتس يكتب...' : 'Dr. Diabetes is typing...'}
            </div>
        `;
        messagesContainer.appendChild(loadingWrapper);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;

        try {
            const chatRes = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: userMsg,
                    history: chatHistory.slice(0, -1), // Send previous messages
                    context: record // Send patient context
                })
            });

            // Remove loading bubble
            document.getElementById('sidebar-loading-bubble')?.remove();

            if (!chatRes.ok) {
                appendMessage('assistant', isAr ? 'عذراً، حدث خطأ أثناء الاتصال بالخادم.' : 'Sorry, a server error occurred.');
                return;
            }

            const data = await chatRes.json();
            const reply = data.answer || '';

            // Add response to history
            chatHistory.push({"role": "assistant", "content": reply});

            // Parse for <PLAN_UPDATE> tag block
            const updateMatch = reply.match(/<PLAN_UPDATE>([\s\S]*?)<\/PLAN_UPDATE>/);
            let cleanedReply = reply;

            if (updateMatch) {
                cleanedReply = reply.replace(/<PLAN_UPDATE>[\s\S]*?<\/PLAN_UPDATE>/, '').trim();
                try {
                    const parsedJson = JSON.parse(updateMatch[1].trim());
                    
                    // Trigger UI recommendation updates with beautiful fade transition
                    updateRecommendationsUI(parsedJson);

                    // Sync changes to Flask database
                    await fetch(`/api/result/${record.id}/update_recs`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(parsedJson)
                    });
                } catch (jsonErr) {
                    console.error("JSON parsing error inside PLAN_UPDATE tags:", jsonErr);
                }
            }

            appendMessage('assistant', cleanedReply, true);

        } catch (err) {
            document.getElementById('sidebar-loading-bubble')?.remove();
            appendMessage('assistant', isAr ? 'عذراً، انقطع الاتصال بالخادم.' : 'Connection error. Please try again.');
        }
    });

    // --- Suggestion chips actions ---
    document.querySelectorAll('.sidebar-suggestion-chip').forEach(chip => {
        chip.addEventListener('click', () => {
            // Put chip text in input and submit it automatically
            const text = chip.querySelector(isAr ? '.ar-text' : '.en-text')?.textContent || chip.textContent.trim();
            chatInput.value = text;
            chatForm.dispatchEvent(new Event('submit'));
        });
    });

    function updateRecommendationsUI(newRecs) {
        const dietList = document.getElementById('results-diet-list');
        const exerList = document.getElementById('results-exercise-list');
        const lifeList = document.getElementById('results-lifestyle-list');

        function animateUpdate(el, items) {
            if (!el) return;
            el.classList.add('transition-all', 'duration-500', 'opacity-0', '-translate-y-2');
            setTimeout(() => {
                el.innerHTML = '';
                if (items && items.length) {
                    items.forEach(tip => {
                        const li = document.createElement('li');
                        li.textContent = tip;
                        el.appendChild(li);
                    });
                } else {
                    el.innerHTML = `<li class="text-on-surface-variant dark:text-gray-500 italic">${isAr ? 'لم يتم إنشاء توصيات.' : 'No recommendations generated.'}</li>`;
                }
                el.classList.remove('opacity-0', '-translate-y-2');
                el.classList.add('opacity-100', 'translate-y-0');
            }, 500);
        }

        if (newRecs.diet) animateUpdate(dietList, newRecs.diet);
        if (newRecs.exercise) animateUpdate(exerList, newRecs.exercise);
        if (newRecs.lifestyle) animateUpdate(lifeList, newRecs.lifestyle);
    }
}
