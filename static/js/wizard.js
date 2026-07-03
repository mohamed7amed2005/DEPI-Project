/**
 * wizard.js — Prediction Wizard Controller
 * Bound exclusively to templates/prediction.html
 * On successful prediction, redirects to /results?id=<record_id>
 */

let currentStep = 1;
const TOTAL_STEPS = 5;

const STEP_TITLES_EN = [
    'Step 1 of 5: Personal Information',
    'Step 2 of 5: Lifestyle',
    'Step 3 of 5: Medical History & Demographics',
    'Step 4 of 5: Clinical Measurements',
    'Step 5 of 5: Review & Submit'
];

const FIELDS_MAP = {
    age:                              { label: 'Age',                         step: 1 },
    gender:                           { label: 'Gender',                      step: 1 },
    height:                           { label: 'Height (cm)',                  step: 1 },
    weight:                           { label: 'Weight (kg)',                  step: 1 },
    physical_activity_minutes_per_week: { label: 'Weekly Activity (mins)',     step: 2 },
    sleep_hours_per_day:              { label: 'Sleep Hours / Day',            step: 2 },
    diet_score:                       { label: 'Diet Score',                   step: 2 },
    smoking_status:                   { label: 'Smoking Status',               step: 2 },
    alcohol_consumption_per_week:     { label: 'Alcohol Drinks / Week',        step: 2 },
    screen_time_hours_per_day:        { label: 'Daily Screen Time (hrs)',       step: 2 },
    family_history_diabetes:          { label: 'Family Diabetes History',      step: 3 },
    hypertension_history:             { label: 'Hypertension (High BP)',        step: 3 },
    cardiovascular_history:           { label: 'Heart Disease History',        step: 3 },
    income_level:                     { label: 'Income Level',                 step: 3 },
    education_level:                  { label: 'Education Level',              step: 3 },
    employment_status:                { label: 'Employment Status',            step: 3 },
    ethnicity:                        { label: 'Ethnicity',                    step: 3 },
    waist_to_hip_ratio:               { label: 'Waist-to-Hip Ratio',          step: 4 },
    systolic_bp:                      { label: 'Systolic BP (mmHg)',           step: 4 },
    diastolic_bp:                     { label: 'Diastolic BP (mmHg)',          step: 4 },
    heart_rate:                       { label: 'Heart Rate (bpm)',             step: 4 },
    cholesterol_total:                { label: 'Total Cholesterol',            step: 4 },
    hdl_cholesterol:                  { label: 'HDL Cholesterol',              step: 4 },
    ldl_cholesterol:                  { label: 'LDL Cholesterol',              step: 4 },
    triglycerides:                    { label: 'Triglycerides',                step: 4 },
    glucose_fasting:                  { label: 'Fasting Glucose (mg/dL)',      step: 4 },
    glucose_postprandial:             { label: 'Postprandial Glucose',         step: 4 },
    insulin_level:                    { label: 'Insulin Level',                step: 4 },
    hba1c:                            { label: 'HbA1c (%)',                    step: 4 },
};

document.addEventListener('DOMContentLoaded', () => {
    // Only run on the prediction page
    const form = document.getElementById('prediction-wizard-form');
    if (!form) return;

    // --- Session ID ---
    if (!localStorage.getItem('diabetes_ai_session_id')) {
        const id = 'session_' + Math.random().toString(36).slice(2, 15) + '_' + Date.now().toString(36);
        localStorage.setItem('diabetes_ai_session_id', id);
    }

    // --- Diet Score Slider ---
    const dietRange = document.getElementById('diet_score');
    const dietBadge = document.getElementById('diet-score-badge');
    if (dietRange && dietBadge) {
        dietRange.addEventListener('input', () => {
            dietBadge.textContent = parseFloat(dietRange.value).toFixed(1);
        });
    }

    // --- Navigation Buttons ---
    document.getElementById('prev-step-btn')?.addEventListener('click', () => {
        if (currentStep > 1) goToStep(currentStep - 1);
    });

    document.getElementById('next-step-btn')?.addEventListener('click', () => {
        if (validateStep(currentStep) && currentStep < TOTAL_STEPS) {
            goToStep(currentStep + 1);
        }
    });

    // --- Form Submission ---
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        await handleSubmission(form);
    });

    // Start at step 1
    goToStep(1);
});

function goToStep(step) {
    // Hide all panes
    document.querySelectorAll('.wizard-step-pane').forEach(p => p.classList.add('hidden'));
    // Show target
    const target = document.querySelector(`.wizard-step-pane[data-step="${step}"]`);
    if (target) target.classList.remove('hidden');

    currentStep = step;
    updateProgress();

    const prevBtn    = document.getElementById('prev-step-btn');
    const nextBtn    = document.getElementById('next-step-btn');
    const submitBtn  = document.getElementById('submit-predict-btn');

    prevBtn?.classList.toggle('hidden', currentStep === 1);
    nextBtn?.classList.toggle('hidden', currentStep === TOTAL_STEPS);
    submitBtn?.classList.toggle('hidden', currentStep !== TOTAL_STEPS);

    if (step === TOTAL_STEPS) populateReview();
}

function updateProgress() {
    const pct = Math.round((currentStep / TOTAL_STEPS) * 100);

    const labelEl   = document.getElementById('wizard-step-label');
    const pctEl     = document.getElementById('wizard-progress-percent');
    const barEl     = document.getElementById('wizard-progress-bar');
    const dots      = document.querySelectorAll('.step-dot');

    if (labelEl) labelEl.textContent = STEP_TITLES_EN[currentStep - 1];
    if (pctEl)   pctEl.textContent   = `${pct}% Complete`;
    if (barEl)   barEl.style.width   = `${pct}%`;

    dots.forEach((dot, i) => {
        const active = i < currentStep;
        dot.classList.toggle('bg-primary', active);
        dot.classList.toggle('bg-outline-variant/50', !active);
        dot.classList.toggle('dark:bg-white/10', !active);
    });
}

function validateStep(step) {
    const pane = document.querySelector(`.wizard-step-pane[data-step="${step}"]`);
    if (!pane) return true;

    let valid = true;
    pane.querySelectorAll('input[required], select[required]').forEach(input => {
        const errMsg = input.parentElement?.querySelector('.field-error-msg');
        const ok = input.checkValidity() && input.value.trim() !== '';
        if (!ok) {
            valid = false;
            input.classList.add('border-error', 'focus:border-error');
            errMsg?.classList.remove('hidden');
        } else {
            input.classList.remove('border-error', 'focus:border-error');
            errMsg?.classList.add('hidden');
        }
    });

    // Radio groups — check at least one selected
    const radioNames = [...new Set(
        [...pane.querySelectorAll('input[type="radio"]')].map(r => r.name)
    )];
    radioNames.forEach(name => {
        const checked = pane.querySelector(`input[name="${name}"]:checked`);
        if (!checked) valid = false;
    });

    return valid;
}

function populateReview() {
    const tbody = document.getElementById('wizard-review-table-body');
    if (!tbody) return;
    tbody.innerHTML = '';

    const formData = new FormData(document.getElementById('prediction-wizard-form'));

    Object.entries(FIELDS_MAP).forEach(([key, meta]) => {
        const val = formData.get(key) ?? '—';
        const tr  = document.createElement('tr');
        tr.className = 'hover:bg-surface-variant/20 dark:hover:bg-white/5 cursor-pointer transition-colors';
        tr.innerHTML = `
            <td class="p-sm font-semibold text-on-surface dark:text-white">${meta.label}</td>
            <td class="p-sm text-on-surface-variant dark:text-gray-300">${val}</td>
            <td class="p-sm text-primary dark:text-primary-fixed text-xs font-semibold">Step ${meta.step}</td>
        `;
        tr.addEventListener('click', () => goToStep(meta.step));
        tbody.appendChild(tr);
    });
}

async function handleSubmission(form) {
    const overlay = document.getElementById('predict-loading-overlay');
    overlay?.classList.remove('hidden');

    const formData = new FormData(form);
    const answers  = {};
    formData.forEach((value, key) => {
        if (['family_history_diabetes', 'hypertension_history', 'cardiovascular_history'].includes(key)) {
            answers[key] = value === 'Yes';
        } else {
            answers[key] = value;
        }
    });

    const session_id = localStorage.getItem('diabetes_ai_session_id') || '';

    try {
        const response = await fetch('/api/predict', {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ session_id, answers, lang: document.documentElement.lang || 'en' })
        });

        const data = await response.json();

        if (response.ok) {
            if (data.session_id) localStorage.setItem('diabetes_ai_session_id', data.session_id);
            // MPA: redirect browser to results page
            window.location.href = `/results?id=${data.id}`;
        } else {
            alert(`Assessment Error: ${data.error || 'Server error. Please try again.'}`);
        }
    } catch (e) {
        alert('Connection error. Please check your network and try again.');
    } finally {
        overlay?.classList.add('hidden');
    }
}
