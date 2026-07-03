/**
 * history.js — Prediction History Controller
 * Bound exclusively to templates/history.html
 * Reads session_id from localStorage and fetches /api/history
 */

document.addEventListener('DOMContentLoaded', async () => {
    // Only run on history page
    const tableBody = document.getElementById('history-table-body');
    if (!tableBody) return;

    // Ensure session ID exists
    if (!localStorage.getItem('diabetes_ai_session_id')) {
        showEmpty();
        return;
    }

    await loadHistory();
});

async function loadHistory() {
    const session_id      = localStorage.getItem('diabetes_ai_session_id') || '';
    const loadingEl       = document.getElementById('history-loading');
    const tableWrapperEl  = document.getElementById('history-table-wrapper');
    const emptyEl         = document.getElementById('history-empty');
    const tableBody       = document.getElementById('history-table-body');

    try {
        const response = await fetch(`/api/history?session_id=${encodeURIComponent(session_id)}`);
        if (!response.ok) {
            showEmpty();
            return;
        }

        const data = await response.json();

        // Hide loader
        loadingEl?.classList.add('hidden');

        if (data.count === 0) {
            showEmpty();
            return;
        }

        // Populate table
        tableBody.innerHTML = '';
        data.history.forEach(row => {
            const tr = buildRow(row);
            tableBody.appendChild(tr);
        });

        tableWrapperEl?.classList.remove('hidden');

    } catch (e) {
        loadingEl?.classList.add('hidden');
        showEmpty();
        console.error('History fetch error:', e);
    }
}

function buildRow(row) {
    const tr = document.createElement('tr');
    tr.className = 'hover:bg-surface-variant/20 dark:hover:bg-white/5 transition-colors cursor-pointer';

    const dateStr = new Date(row.created_at).toLocaleString(undefined, {
        year: 'numeric', month: 'short', day: 'numeric',
        hour: '2-digit', minute: '2-digit'
    });

    const isHigh  = row.risk_group === 'High' || row.probability >= 0.5;
    const badgeBg = isHigh ? '#ba1a1a' : '#006c49';
    const riskLbl = isHigh ? 'High Risk' : 'Low Risk';

    tr.innerHTML = `
        <td class="p-md font-semibold text-on-surface dark:text-white whitespace-nowrap">${dateStr}</td>
        <td class="p-md text-on-surface-variant dark:text-gray-300">${parseFloat(row.bmi).toFixed(2)}</td>
        <td class="p-md text-on-surface-variant dark:text-gray-300">${row.bmi_category}</td>
        <td class="p-md text-on-surface-variant dark:text-gray-300">${Math.round(row.recommended_calories)} kcal</td>
        <td class="p-md">
            <span class="px-3 py-1 rounded-full text-white text-xs font-bold" style="background:${badgeBg};">
                ${riskLbl}
            </span>
        </td>
        <td class="p-md font-mono text-on-surface-variant dark:text-gray-300">${(row.probability * 100).toFixed(1)}%</td>
        <td class="p-md">
            <div class="flex justify-center gap-2">
                <a href="/results?id=${row.id}" class="px-3 py-1.5 bg-primary text-on-primary rounded-lg text-xs font-bold hover:opacity-90 transition-opacity">
                    View
                </a>
                <a href="/api/report?id=${row.id}" target="_blank" class="px-3 py-1.5 border border-outline-variant dark:border-white/20 rounded-lg text-xs font-bold text-on-surface dark:text-white hover:bg-surface-variant/40 dark:hover:bg-white/10 transition-colors">
                    PDF
                </a>
            </div>
        </td>
    `;

    // Clicking anywhere on the row navigates to results
    tr.addEventListener('click', (e) => {
        if (e.target.closest('a')) return; // let link handle its own click
        window.location.href = `/results?id=${row.id}`;
    });

    return tr;
}

function showEmpty() {
    document.getElementById('history-loading')?.classList.add('hidden');
    document.getElementById('history-table-wrapper')?.classList.add('hidden');
    document.getElementById('history-empty')?.classList.remove('hidden');
}
