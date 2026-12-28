(() => {
    const TOTAL_FIELDS = 28;
    const form = document.getElementById("assessment-form");
    const completionCount = document.getElementById("completion-count");
    const completionBar = document.getElementById("completion-bar");

    // Demo preset buttons
    const presetHighBtn = document.getElementById("preset-high-btn");
    const presetHealthyBtn = document.getElementById("preset-healthy-btn");

    // Upload elements
    const dropZone = document.getElementById("drop-zone");
    const fileInput = document.getElementById("lab-files");
    const browseBtn = document.getElementById("browse-btn");
    const fileListEl = document.getElementById("file-list");
    const extractBtn = document.getElementById("extract-btn");
    const extractStatus = document.getElementById("extract-status");
    let selectedFiles = [];

    // Inline calculator elements (BMI & Waist-to-Hip Ratio)
    const bmiCalcToggle = document.getElementById("bmi-calc-toggle");
    const bmiCalcBox = document.getElementById("bmi-calc-box");
    const calcWeightInput = document.getElementById("calc-weight-kg");
    const calcHeightInput = document.getElementById("calc-height-cm");
    const applyBmiBtn = document.getElementById("apply-bmi-btn");
    const bmiCalcMsg = document.getElementById("bmi-calc-msg");

    const whrCalcToggle = document.getElementById("whr-calc-toggle");
    const whrCalcBox = document.getElementById("whr-calc-box");
    const calcWaistInput = document.getElementById("calc-waist-cm");
    const calcHipInput = document.getElementById("calc-hip-cm");
    const applyWhrBtn = document.getElementById("apply-whr-btn");
    const whrCalcMsg = document.getElementById("whr-calc-msg");

    // Report engine elements
    let reportMode = "local";
    const modeButtons = document.querySelectorAll(".mode-btn");
    const localConfig = document.getElementById("local-config");
    const apiConfig = document.getElementById("api-config");
    const localModelSelect = document.getElementById("local-model-select");
    const localEndpointInput = document.getElementById("local-endpoint");
    const localModelNote = document.getElementById("local-model-note");
    const refreshModelsBtn = document.getElementById("refresh-models-btn");
    const apiProviderSelect = document.getElementById("api-provider");
    const apiKeyInput = document.getElementById("api-key");
    const reportLanguageSelect = document.getElementById("report-language");

    // Result & SHAP elements
    const resultsSection = document.getElementById("results-section");
    const verdictTitle = document.getElementById("verdict-title");
    const verdictMeta = document.getElementById("verdict-meta");
    const verdictProb = document.getElementById("verdict-prob");
    const verdictBar = document.getElementById("verdict-bar");
    const shapSection = document.getElementById("shap-section");
    const shapBars = document.getElementById("shap-bars");
    const biomarkerTbody = document.getElementById("biomarker-tbody");

    // Report & Export elements
    const reportEngineMeta = document.getElementById("report-engine-meta");
    const reportLoading = document.getElementById("report-loading");
    const reportContent = document.getElementById("report-content");
    const fastModeToggle = document.getElementById("fast-mode-toggle");
    const reportLoadingText = document.getElementById("report-loading-text");
    const thinkingBox = document.getElementById("thinking-box");
    const thinkingSummary = document.getElementById("thinking-summary");
    const thinkingContent = document.getElementById("thinking-content");
    const submitBtn = document.getElementById("submit-btn");
    const resetBtn = document.getElementById("reset-btn");
    const printBtn = document.getElementById("print-btn");
    const exportDocxBtn = document.getElementById("export-docx-btn");

    // Session state for Word (.docx) Export
    let lastSessionData = null;

    // All 28 feature names matching diabetes_dataset.csv
    const FEATURE_NAMES = [
        "age", "gender", "ethnicity", "education_level", "income_level", "employment_status",
        "smoking_status", "alcohol_consumption_per_week", "physical_activity_minutes_per_week",
        "diet_score", "sleep_hours_per_day", "screen_time_hours_per_day",
        "family_history_diabetes", "hypertension_history", "cardiovascular_history",
        "bmi", "waist_to_hip_ratio", "systolic_bp", "diastolic_bp", "heart_rate",
        "cholesterol_total", "hdl_cholesterol", "ldl_cholesterol", "triglycerides",
        "glucose_fasting", "glucose_postprandial", "insulin_level", "hba1c"
    ];

    // Demo clinical presets for live presentation
    const DEMO_PRESETS = {
        highRisk: {
            age: 60,
            gender: "Male",
            ethnicity: "Hispanic",
            education_level: "Highschool",
            income_level: "Middle",
            employment_status: "Unemployed",
            smoking_status: "Never",
            alcohol_consumption_per_week: 1,
            physical_activity_minutes_per_week: 57,
            diet_score: 6.4,
            sleep_hours_per_day: 10.0,
            screen_time_hours_per_day: 8.1,
            family_history_diabetes: 1,
            hypertension_history: 0,
            cardiovascular_history: 0,
            bmi: 22.2,
            waist_to_hip_ratio: 0.81,
            systolic_bp: 115,
            diastolic_bp: 73,
            heart_rate: 74,
            cholesterol_total: 213,
            hdl_cholesterol: 66,
            ldl_cholesterol: 99,
            triglycerides: 36,
            glucose_fasting: 118,
            glucose_postprandial: 195,
            insulin_level: 5.07,
            hba1c: 7.51
        },
        healthy: {
            age: 59,
            gender: "Female",
            ethnicity: "White",
            education_level: "Graduate",
            income_level: "Middle",
            employment_status: "Employed",
            smoking_status: "Current",
            alcohol_consumption_per_week: 3,
            physical_activity_minutes_per_week: 86,
            diet_score: 8.2,
            sleep_hours_per_day: 5.3,
            screen_time_hours_per_day: 7.4,
            family_history_diabetes: 0,
            hypertension_history: 0,
            cardiovascular_history: 0,
            bmi: 26.7,
            waist_to_hip_ratio: 0.81,
            systolic_bp: 124,
            diastolic_bp: 81,
            heart_rate: 70,
            cholesterol_total: 188,
            hdl_cholesterol: 52,
            ldl_cholesterol: 103,
            triglycerides: 104,
            glucose_fasting: 76,
            glucose_postprandial: 109,
            insulin_level: 4.49,
            hba1c: 4.99
        }
    };

    function getPrimaryInput(fieldName) {
        return document.getElementById(fieldName);
    }

    // ---------------------------------------------------------
    // 1. STRICT FIELD VALIDATION (RANGES, TYPES & CLINICAL LOGIC)
    // ---------------------------------------------------------
    function setFieldError(fieldName, message) {
        const wrapper = form.querySelector(`.field[data-field="${fieldName}"]`);
        if (!wrapper) return;
        const errEl = wrapper.querySelector(".error-msg");
        if (message) {
            wrapper.classList.add("is-invalid");
            if (errEl) errEl.textContent = message;
        } else {
            wrapper.classList.remove("is-invalid");
            if (errEl) errEl.textContent = "";
        }
    }

    function validateSingleField(fieldName) {
        const wrapper = form.querySelector(`.field[data-field="${fieldName}"]`);
        if (!wrapper) return true;

        // Radio group check
        const radios = wrapper.querySelectorAll('input[type="radio"]');
        if (radios.length > 0) {
            const checked = Array.from(radios).some(r => r.checked);
            if (!checked) {
                setFieldError(fieldName, "Please select Yes or No.");
                return false;
            }
            setFieldError(fieldName, "");
            return true;
        }

        const input = getPrimaryInput(fieldName);
        if (!input) return true;
        const raw = input.value.trim();

        if (!raw) {
            setFieldError(fieldName, "This field is required.");
            return false;
        }

        if (input.tagName === "INPUT" && input.type === "number") {
            const num = Number(raw);
            if (Number.isNaN(num)) {
                setFieldError(fieldName, "Enter a valid number.");
                return false;
            }

            if (input.dataset.type === "int" && !Number.isInteger(num)) {
                setFieldError(fieldName, "Must be a whole integer (no decimals).");
                return false;
            }

            const min = Number(input.min);
            const max = Number(input.max);
            if (num < min || num > max) {
                setFieldError(fieldName, `Value must be between ${min} and ${max}.`);
                return false;
            }
        }

        setFieldError(fieldName, "");
        return true;
    }

    function validateCrossFieldRules() {
        let valid = true;

        const sys = Number(document.getElementById("systolic_bp").value);
        const dia = Number(document.getElementById("diastolic_bp").value);
        if (sys && dia && sys <= dia) {
            setFieldError("systolic_bp", "Systolic BP must be greater than Diastolic BP.");
            valid = false;
        }

        const totalChol = Number(document.getElementById("cholesterol_total").value);
        const hdl = Number(document.getElementById("hdl_cholesterol").value);
        const ldl = Number(document.getElementById("ldl_cholesterol").value);
        if (totalChol && hdl && ldl && (hdl + ldl) > totalChol) {
            setFieldError("cholesterol_total", "Total cholesterol cannot be less than HDL + LDL.");
            valid = false;
        }

        return valid;
    }

    function updateCompletion() {
        let filled = 0;
        for (const name of FEATURE_NAMES) {
            const wrapper = form.querySelector(`.field[data-field="${name}"]`);
            if (!wrapper) continue;
            const radios = wrapper.querySelectorAll('input[type="radio"]');
            if (radios.length > 0) {
                if (Array.from(radios).some(r => r.checked)) filled++;
            } else {
                const el = getPrimaryInput(name);
                if (el && el.value.trim() !== "") filled++;
            }
        }
        completionCount.textContent = `${filled} / ${TOTAL_FIELDS}`;
        completionBar.style.width = `${Math.round((filled / TOTAL_FIELDS) * 100)}%`;
    }

    // Attach live validation listeners strictly to primary clinical inputs
    FEATURE_NAMES.forEach(name => {
        const wrapper = form.querySelector(`.field[data-field="${name}"]`);
        if (!wrapper) return;
        const radios = wrapper.querySelectorAll('input[type="radio"]');
        const targets = radios.length > 0 ? Array.from(radios) : [getPrimaryInput(name)].filter(Boolean);

        targets.forEach(el => {
            el.addEventListener("input", () => {
                wrapper.classList.remove("is-autofilled");
                validateSingleField(name);
                if (["systolic_bp", "diastolic_bp", "cholesterol_total", "hdl_cholesterol", "ldl_cholesterol"].includes(name)) {
                    validateCrossFieldRules();
                }
                updateCompletion();
            });
            el.addEventListener("change", () => {
                validateSingleField(name);
                if (["systolic_bp", "diastolic_bp", "cholesterol_total", "hdl_cholesterol", "ldl_cholesterol"].includes(name)) {
                    validateCrossFieldRules();
                }
                updateCompletion();
            });
        });
    });

    // ---------------------------------------------------------
    // 2. DEMO PRESET BUTTONS & INLINE BMI / WHR CALCULATORS
    // ---------------------------------------------------------
    function loadClinicalPreset(presetData) {
        Object.entries(presetData).forEach(([key, val]) => {
            const wrapper = form.querySelector(`.field[data-field="${key}"]`);
            if (!wrapper) return;
            wrapper.classList.remove("is-autofilled");

            const radios = wrapper.querySelectorAll('input[type="radio"]');
            if (radios.length > 0) {
                const target = wrapper.querySelector(`input[type="radio"][value="${String(val)}"]`);
                if (target) target.checked = true;
            } else {
                const el = getPrimaryInput(key);
                if (el) el.value = val;
            }
            validateSingleField(key);
        });

        validateCrossFieldRules();
        updateCompletion();
    }

    if (presetHighBtn) {
        presetHighBtn.addEventListener("click", () => loadClinicalPreset(DEMO_PRESETS.highRisk));
    }
    if (presetHealthyBtn) {
        presetHealthyBtn.addEventListener("click", () => loadClinicalPreset(DEMO_PRESETS.healthy));
    }

    function toggleMiniCalc(toggleBtn, boxEl, firstInputEl) {
        const willOpen = boxEl.classList.contains("hidden");
        boxEl.classList.toggle("hidden", !willOpen);
        toggleBtn.setAttribute("aria-expanded", String(willOpen));
        if (willOpen && firstInputEl) {
            firstInputEl.focus();
        }
    }

    function applyBmiCalculation(closeBox) {
        const weight = parseFloat(calcWeightInput.value);
        const height = parseFloat(calcHeightInput.value);
        if (!weight || !height || weight <= 0 || height <= 0) {
            if (closeBox) {
                bmiCalcMsg.textContent = "Enter valid positive weight (kg) and height (cm).";
            }
            return;
        }
        const computed = Math.round((weight / Math.pow(height / 100, 2)) * 10) / 10;
        const bmiInput = getPrimaryInput("bmi");
        const wrapper = form.querySelector('.field[data-field="bmi"]');
        if (bmiInput) {
            bmiInput.value = computed.toFixed(1);
            if (wrapper) wrapper.classList.remove("is-autofilled");
            validateSingleField("bmi");
            updateCompletion();
            bmiCalcMsg.textContent = `Computed BMI: ${computed.toFixed(1)} kg/m²`;
        }
        if (closeBox) {
            bmiCalcBox.classList.add("hidden");
            bmiCalcToggle.setAttribute("aria-expanded", "false");
        }
    }

    function applyWhrCalculation(closeBox) {
        const waist = parseFloat(calcWaistInput.value);
        const hip = parseFloat(calcHipInput.value);
        if (!waist || !hip || waist <= 0 || hip <= 0) {
            if (closeBox) {
                whrCalcMsg.textContent = "Enter valid positive waist and hip values (cm).";
            }
            return;
        }
        const computed = Math.round((waist / hip) * 100) / 100;
        const whrInput = getPrimaryInput("waist_to_hip_ratio");
        const wrapper = form.querySelector('.field[data-field="waist_to_hip_ratio"]');
        if (whrInput) {
            whrInput.value = computed.toFixed(2);
            if (wrapper) wrapper.classList.remove("is-autofilled");
            validateSingleField("waist_to_hip_ratio");
            updateCompletion();
            whrCalcMsg.textContent = `Computed Ratio: ${computed.toFixed(2)}`;
        }
        if (closeBox) {
            whrCalcBox.classList.add("hidden");
            whrCalcToggle.setAttribute("aria-expanded", "false");
        }
    }

    if (bmiCalcToggle) {
        bmiCalcToggle.addEventListener("click", () => toggleMiniCalc(bmiCalcToggle, bmiCalcBox, calcWeightInput));
        applyBmiBtn.addEventListener("click", () => applyBmiCalculation(true));
        [calcWeightInput, calcHeightInput].forEach(inp => {
            inp.addEventListener("input", () => {
                if (parseFloat(calcWeightInput.value) >= 20 && parseFloat(calcHeightInput.value) >= 80) {
                    applyBmiCalculation(false);
                }
            });
        });
    }

    if (whrCalcToggle) {
        whrCalcToggle.addEventListener("click", () => toggleMiniCalc(whrCalcToggle, whrCalcBox, calcWaistInput));
        applyWhrBtn.addEventListener("click", () => applyWhrCalculation(true));
        [calcWaistInput, calcHipInput].forEach(inp => {
            inp.addEventListener("input", () => {
                if (parseFloat(calcWaistInput.value) >= 35 && parseFloat(calcHipInput.value) >= 45) {
                    applyWhrCalculation(false);
                }
            });
        });
    }

    // ---------------------------------------------------------
    // 3. MULTI-FILE LAB REPORT UPLOAD & PARTIAL AUTO-FILL
    // ---------------------------------------------------------
    browseBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        fileInput.click();
    });

    dropZone.addEventListener("click", () => fileInput.click());

    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.classList.add("drag-over");
    });

    dropZone.addEventListener("dragleave", () => dropZone.classList.remove("drag-over"));

    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.classList.remove("drag-over");
        addFiles(e.dataTransfer.files);
    });

    fileInput.addEventListener("change", () => {
        addFiles(fileInput.files);
        fileInput.value = "";
    });

    function addFiles(files) {
        for (const f of files) {
            if (!selectedFiles.some(existing => existing.name === f.name && existing.size === f.size)) {
                selectedFiles.push(f);
            }
        }
        renderFileList();
    }

    function renderFileList() {
        fileListEl.innerHTML = "";
        if (selectedFiles.length === 0) {
            fileListEl.classList.add("hidden");
            extractBtn.disabled = true;
            return;
        }
        fileListEl.classList.remove("hidden");
        extractBtn.disabled = false;

        selectedFiles.forEach((file, idx) => {
            const chip = document.createElement("div");
            chip.className = "file-chip";
            chip.innerHTML = `<span>${escapeHtml(file.name)}</span><button type="button" aria-label="Remove file">&times;</button>`;
            chip.querySelector("button").addEventListener("click", () => {
                selectedFiles.splice(idx, 1);
                renderFileList();
            });
            fileListEl.appendChild(chip);
        });
    }

    extractBtn.addEventListener("click", async () => {
        if (selectedFiles.length === 0) return;

        if (reportMode === "local" && !localModelSelect.value) {
            extractStatus.textContent = "Please select a local model in Step 03 or switch to Cloud API Key first.";
            return;
        }
        if (reportMode === "api" && !apiKeyInput.value.trim()) {
            extractStatus.textContent = "Please enter your API key in Step 03 before extracting lab data.";
            return;
        }

        const formData = new FormData();
        selectedFiles.forEach(file => formData.append("files", file));

        formData.append("mode", reportMode);
        if (reportMode === "local") {
            formData.append("model", localModelSelect.value);
            formData.append("endpoint", localEndpointInput.value.trim() || "http://localhost:11434");
        } else {
            formData.append("provider", apiProviderSelect.value);
            formData.append("api_key", apiKeyInput.value.trim());
        }

        extractBtn.disabled = true;
        extractStatus.textContent = "Extracting clinical values from uploaded file(s)...";

        try {
            const res = await fetch("/api/extract-lab", {
                method: "POST",
                body: formData
            });
            const data = await res.json();

            if (!res.ok) {
                throw new Error(data.error || "Extraction failed.");
            }

            const extracted = data.extracted_fields || {};
            let populatedCount = 0;

            Object.entries(extracted).forEach(([key, val]) => {
                if (val === null || val === undefined || val === "") return;
                const wrapper = form.querySelector(`.field[data-field="${key}"]`);
                if (!wrapper) return;

                const radios = wrapper.querySelectorAll('input[type="radio"]');
                if (radios.length > 0) {
                    const target = wrapper.querySelector(`input[type="radio"][value="${String(val)}"]`);
                    if (target) {
                        target.checked = true;
                        wrapper.classList.add("is-autofilled");
                        validateSingleField(key);
                        populatedCount++;
                    }
                } else {
                    const el = getPrimaryInput(key);
                    if (el) {
                        el.value = val;
                        wrapper.classList.add("is-autofilled");
                        validateSingleField(key);
                        populatedCount++;
                    }
                }
            });

            validateCrossFieldRules();
            updateCompletion();
            const remaining = TOTAL_FIELDS - Number(completionCount.textContent.split("/")[0].trim());
            const methodLabel = data.method === "ocr_fallback" ? " via offline OCR fallback" : "";
            extractStatus.textContent = `${populatedCount} field(s) auto-filled${methodLabel}. ${remaining} field(s) remaining to complete manually.`;
        } catch (err) {
            extractStatus.textContent = `Error: ${err.message}`;
        } finally {
            extractBtn.disabled = false;
        }
    });

    // ---------------------------------------------------------
    // 4. LOCAL MODELS DISCOVERY & REPORT ENGINE SWITCHER
    // ---------------------------------------------------------
    modeButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            reportMode = btn.dataset.mode;
            modeButtons.forEach(b => {
                const isActive = b === btn;
                b.classList.toggle("active", isActive);
                b.setAttribute("aria-selected", String(isActive));
            });

            if (reportMode === "local") {
                localConfig.classList.remove("hidden");
                apiConfig.classList.add("hidden");
            } else {
                localConfig.classList.add("hidden");
                apiConfig.classList.remove("hidden");
            }
        });
    });

    async function loadLocalModels() {
        const endpoint = localEndpointInput.value.trim() || "http://localhost:11434";
        localModelSelect.innerHTML = `<option value="">Scanning local models...</option>`;
        localModelNote.textContent = "Checking local runtime...";

        try {
            const res = await fetch(`/api/local-models?endpoint=${encodeURIComponent(endpoint)}`);
            const data = await res.json();
            const models = data.models || [];

            localModelSelect.innerHTML = "";
            if (models.length === 0) {
                localModelSelect.innerHTML = `<option value="">No local models detected</option>`;
                localModelNote.textContent = data.message || "No local models found. Start your local server (e.g., Ollama) or switch to Cloud API Key.";
                return;
            }

            models.forEach(modelName => {
                const opt = document.createElement("option");
                opt.value = modelName;
                opt.textContent = modelName;
                localModelSelect.appendChild(opt);
            });
            localModelNote.textContent = `${models.length} local model(s) ready on this machine.`;
        } catch (err) {
            localModelSelect.innerHTML = `<option value="">Local server unreachable</option>`;
            localModelNote.textContent = "Could not reach local model server. Switch to Cloud API Key or verify the URL.";
        }
    }

    refreshModelsBtn.addEventListener("click", loadLocalModels);
    loadLocalModels();

    // ---------------------------------------------------------
    // 5. SHAP EXPLANATION
    // ---------------------------------------------------------
    function renderShapFactors(topFactors) {
        if (!Array.isArray(topFactors) || topFactors.length === 0) {
            shapSection.classList.add("hidden");
            shapBars.innerHTML = "";
            return;
        }

        const maxAbs = Math.max(...topFactors.map(f => Math.abs(Number(f.impact) || 0)), 0.001);
        shapBars.innerHTML = topFactors.map(f => {
            const impactNum = Number(f.impact) || 0;
            const isIncrease = f.direction === "increases_risk";
            const pctWidth = Math.max(4, Math.round((Math.abs(impactNum) / maxAbs) * 100));
            const sign = impactNum >= 0 ? "+" : "";
            const dirText = isIncrease ? "Increases Risk" : "Reduces Risk";

            return `
                <div class="shap-row">
                    <div class="shap-label-col">
                        <strong>${escapeHtml(String(f.label || f.feature))}</strong>
                        <span>Entered: ${escapeHtml(String(f.value ?? ""))}</span>
                    </div>
                    <div class="shap-bar-track">
                        <div class="shap-bar-fill ${isIncrease ? "is-increase" : "is-reduce"}" style="width: ${pctWidth}%;"></div>
                    </div>
                    <div class="shap-impact-col">
                        ${sign}${impactNum.toFixed(3)} (${dirText})
                    </div>
                </div>
            `;
        }).join("");

        shapSection.classList.remove("hidden");
    }

    // ---------------------------------------------------------
    // 6. FORM SUBMISSION: PREDICT + GENERATE PERSONALIZED REPORT
    // ---------------------------------------------------------
    function collectPayload() {
        const features = {};
        for (const name of FEATURE_NAMES) {
            const wrapper = form.querySelector(`.field[data-field="${name}"]`);
            const radios = wrapper.querySelectorAll('input[type="radio"]');
            if (radios.length > 0) {
                const checked = wrapper.querySelector('input[type="radio"]:checked');
                features[name] = Number(checked.value);
            } else {
                const el = getPrimaryInput(name);
                if (el.tagName === "INPUT" && el.type === "number") {
                    features[name] = el.dataset.type === "int" ? parseInt(el.value, 10) : parseFloat(el.value);
                } else {
                    features[name] = el.value;
                }
            }
        }
        return features;
    }

    function validateReportEngine() {
        if (reportMode === "api") {
            const keyWrapper = apiKeyInput.closest(".field");
            const errEl = keyWrapper.querySelector(".error-msg");
            if (!apiKeyInput.value.trim()) {
                keyWrapper.classList.add("is-invalid");
                errEl.textContent = "Please enter your API key to generate the health report.";
                apiKeyInput.focus();
                return false;
            }
            keyWrapper.classList.remove("is-invalid");
            errEl.textContent = "";
        } else if (!localModelSelect.value) {
            localModelNote.textContent = "Please select an available local model or switch to Cloud API Key.";
            localModelSelect.focus();
            return false;
        }
        return true;
    }

    function applyReportDirection(language) {
        const isArabic = String(language).toLowerCase() === "arabic";
        reportContent.setAttribute("dir", isArabic ? "rtl" : "ltr");
        reportContent.style.textAlign = isArabic ? "right" : "left";
        reportContent.classList.toggle("is-rtl", isArabic);
    }

    form.addEventListener("submit", async (e) => {
        e.preventDefault();

        let firstInvalid = null;
        for (const name of FEATURE_NAMES) {
            const ok = validateSingleField(name);
            if (!ok && !firstInvalid) {
                firstInvalid = form.querySelector(`.field[data-field="${name}"]`);
            }
        }
        const crossOk = validateCrossFieldRules();
        if (!crossOk && !firstInvalid) {
            firstInvalid = form.querySelector(".field.is-invalid");
        }

        if (firstInvalid) {
            firstInvalid.scrollIntoView({ behavior: "smooth", block: "center" });
            const fieldName = firstInvalid.dataset.field;
            const focusEl = (fieldName && getPrimaryInput(fieldName)) || firstInvalid.querySelector("input, select");
            if (focusEl) focusEl.focus();
            return;
        }

        if (!validateReportEngine()) return;

        const features = collectPayload();
        const selectedLanguage = reportLanguageSelect ? reportLanguageSelect.value : "English";
        applyReportDirection(selectedLanguage);

        submitBtn.disabled = true;
        submitBtn.textContent = "Processing...";
        resultsSection.classList.remove("hidden");
        resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });

        // Reset UI before calls
        verdictTitle.textContent = "Running predictive model...";
        verdictMeta.textContent = "";
        verdictProb.textContent = "--%";
        verdictBar.style.width = "0%";
        shapSection.classList.add("hidden");
        shapBars.innerHTML = "";
        renderBiomarkerTable(features);

        reportContent.textContent = "";
        thinkingContent.textContent = "";
        thinkingBox.classList.add("hidden");
        thinkingBox.open = true;
        thinkingSummary.textContent = "Model Thinking Process (Live)";
        reportLoadingText.textContent = "Running predictive model...";
        reportLoading.classList.remove("hidden");

        try {
            // A. Fast ML Prediction Call (includes SHAP top_factors)
            const predRes = await fetch("/api/predict", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ features })
            });
            const predData = await predRes.json();
            if (!predRes.ok) throw new Error(predData.error || "Prediction failed.");

            const isPositive = Number(predData.prediction) === 1;
            const probPct = Math.round((Number(predData.probability) || 0) * 1000) / 10;
            const topFactors = predData.top_factors || [];

            verdictTitle.textContent = isPositive
                ? "Elevated Diabetes Risk Detected (Positive)"
                : "Low Diabetes Risk Detected (Negative)";
            verdictMeta.textContent = `Model: ${predData.model_name || "Best Notebook Classifier"}`;
            verdictProb.textContent = `${probPct}%`;
            verdictBar.style.width = `${Math.min(100, Math.max(0, probPct))}%`;

            renderShapFactors(topFactors);

            lastSessionData = {
                features,
                prediction: predData.prediction,
                probability: predData.probability,
                top_factors: topFactors,
                language: selectedLanguage
            };

            // B. Live Streaming Health & Diet Report
            const reportPayload = {
                features,
                prediction: predData.prediction,
                probability: predData.probability,
                top_factors: topFactors,
                engine: reportMode === "local"
                    ? {
                        mode: "local",
                        model: localModelSelect.value,
                        endpoint: localEndpointInput.value.trim() || "http://localhost:11434",
                        fast_mode: Boolean(fastModeToggle && fastModeToggle.checked),
                        language: selectedLanguage
                    }
                    : {
                        mode: "api",
                        provider: apiProviderSelect.value,
                        api_key: apiKeyInput.value.trim(),
                        language: selectedLanguage
                    }
            };

            const langTag = selectedLanguage === "Arabic" ? " | Language: Arabic" : " | Language: English";
            reportEngineMeta.textContent = reportMode === "local"
                ? `Generated locally using ${localModelSelect.value}${fastModeToggle && fastModeToggle.checked ? " (Fast Mode)" : ""}${langTag}`
                : `Generated via ${apiProviderSelect.options[apiProviderSelect.selectedIndex].text} API${langTag}`;

            reportLoadingText.textContent = "Connecting to model...";

            const repRes = await fetch("/api/generate-report", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(reportPayload)
            });

            if (!repRes.ok || !repRes.body) {
                throw new Error("Could not start report stream.");
            }

            const reader = repRes.body.getReader();
            const decoder = new TextDecoder("utf-8");
            let buffer = "";
            let startedReport = false;

            while (true) {
                const { value, done } = await reader.read();
                if (done) break;

                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split("\n");
                buffer = lines.pop();

                for (const line of lines) {
                    if (!line.trim()) continue;
                    const evt = JSON.parse(line);

                    if (evt.type === "status") {
                        reportLoadingText.textContent = evt.text;
                    } else if (evt.type === "thinking") {
                        thinkingBox.classList.remove("hidden");
                        reportLoadingText.textContent = "Model is thinking...";
                        thinkingContent.textContent += evt.text;
                        thinkingContent.scrollTop = thinkingContent.scrollHeight;
                    } else if (evt.type === "report") {
                        if (!startedReport) {
                            startedReport = true;
                            reportLoadingText.textContent = "Writing personalized report...";
                            if (!thinkingBox.classList.contains("hidden")) {
                                thinkingSummary.textContent = "Model Thinking Process (Completed — click to toggle)";
                                thinkingBox.open = false;
                            }
                        }
                        reportContent.textContent += evt.text;
                    } else if (evt.type === "error") {
                        throw new Error(evt.text);
                    }
                }
            }

            // Process any trailing line left in buffer
            if (buffer.trim()) {
                try {
                    const evt = JSON.parse(buffer);
                    if (evt.type === "report") {
                        reportContent.textContent += evt.text;
                    } else if (evt.type === "error") {
                        throw new Error(evt.text);
                    }
                } catch (_) {
                    // ignore incomplete trailing fragment
                }
            }

            if (!reportContent.textContent.trim()) {
                reportContent.textContent = "No report text was returned by the model.";
            }
        } catch (err) {
            applyReportDirection("English");
            if (reportContent.textContent.trim()) {
                reportContent.textContent += `\n\n[Stream interrupted: ${err.message}. Please make sure the Flask server & Ollama are running and try again.]`;
            } else {
                reportContent.textContent = `Unable to complete request: ${err.message}`;
            }
        } finally {
            reportLoading.classList.add("hidden");
            submitBtn.disabled = false;
            submitBtn.textContent = "Run Prediction & Generate Report";
        }
    });

    // ---------------------------------------------------------
    // 7. BIOMARKER TABLE, CLEAR FORM, PRINT & WORD (.DOCX) EXPORT
    // ---------------------------------------------------------
    function renderBiomarkerTable(f) {
        const rows = [
            {
                label: "Fasting Glucose",
                val: `${f.glucose_fasting} mg/dL`,
                target: "70 – 99 mg/dL",
                status: f.glucose_fasting >= 126 ? "Diabetes Range" : f.glucose_fasting >= 100 ? "Prediabetes Range" : "Normal",
                alert: f.glucose_fasting >= 100
            },
            {
                label: "Postprandial Glucose",
                val: `${f.glucose_postprandial} mg/dL`,
                target: "< 140 mg/dL",
                status: f.glucose_postprandial >= 200 ? "Diabetes Range" : f.glucose_postprandial >= 140 ? "Prediabetes Range" : "Normal",
                alert: f.glucose_postprandial >= 140
            },
            {
                label: "HbA1c",
                val: `${f.hba1c}%`,
                target: "< 5.7%",
                status: f.hba1c >= 6.5 ? "Diabetes Range" : f.hba1c >= 5.7 ? "Prediabetes Range" : "Normal",
                alert: f.hba1c >= 5.7
            },
            {
                label: "Body Mass Index (BMI)",
                val: `${f.bmi} kg/m²`,
                target: "18.5 – 24.9 kg/m²",
                status: f.bmi >= 30 ? "Obese" : f.bmi >= 25 ? "Overweight" : f.bmi < 18.5 ? "Underweight" : "Normal",
                alert: f.bmi >= 25 || f.bmi < 18.5
            },
            {
                label: "Blood Pressure",
                val: `${f.systolic_bp} / ${f.diastolic_bp} mmHg`,
                target: "< 120 / < 80 mmHg",
                status: (f.systolic_bp >= 140 || f.diastolic_bp >= 90) ? "Hypertension Stage 2"
                    : (f.systolic_bp >= 130 || f.diastolic_bp >= 80) ? "Hypertension Stage 1"
                        : f.systolic_bp >= 120 ? "Elevated" : "Normal",
                alert: f.systolic_bp >= 120 || f.diastolic_bp >= 80
            },
            {
                label: "Total / LDL Cholesterol",
                val: `${f.cholesterol_total} / ${f.ldl_cholesterol} mg/dL`,
                target: "< 200 / < 100 mg/dL",
                status: (f.cholesterol_total >= 200 || f.ldl_cholesterol >= 100) ? "Above Target" : "Healthy",
                alert: f.cholesterol_total >= 200 || f.ldl_cholesterol >= 100
            },
            {
                label: "Triglycerides",
                val: `${f.triglycerides} mg/dL`,
                target: "< 150 mg/dL",
                status: f.triglycerides >= 150 ? "Above Target" : "Healthy",
                alert: f.triglycerides >= 150
            }
        ];

        biomarkerTbody.innerHTML = rows.map(r => `
            <tr>
                <td><strong>${r.label}</strong></td>
                <td>${r.val}</td>
                <td>${r.target}</td>
                <td><span class="badge ${r.alert ? "badge-solid" : "badge-outline"}">${r.status}</span></td>
            </tr>
        `).join("");
    }

    resetBtn.addEventListener("click", () => {
        form.reset();
        FEATURE_NAMES.forEach(name => {
            setFieldError(name, "");
            const wrapper = form.querySelector(`.field[data-field="${name}"]`);
            if (wrapper) wrapper.classList.remove("is-autofilled");
        });
        resultsSection.classList.add("hidden");
        extractStatus.textContent = "";
        lastSessionData = null;
        updateCompletion();
    });

    printBtn.addEventListener("click", () => window.print());

    if (exportDocxBtn) {
        exportDocxBtn.addEventListener("click", async () => {
            if (!lastSessionData) return;
            const origLabel = exportDocxBtn.textContent;
            exportDocxBtn.disabled = true;
            exportDocxBtn.textContent = "Exporting...";

            try {
                const payload = {
                    ...lastSessionData,
                    report: reportContent.textContent || ""
                };
                const res = await fetch("/api/export-docx", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });

                if (!res.ok) {
                    throw new Error("Failed to export Word document.");
                }

                const blob = await res.blob();
                const url = URL.createObjectURL(blob);
                const link = document.createElement("a");
                link.href = url;
                link.download = "diabetes_clinical_report.docx";
                document.body.appendChild(link);
                link.click();
                link.remove();
                URL.revokeObjectURL(url);
            } catch (err) {
                alert(`Could not export Word document: ${err.message}`);
            } finally {
                exportDocxBtn.disabled = false;
                exportDocxBtn.textContent = origLabel;
            }
        });
    }

    function escapeHtml(str) {
        return str.replace(/[&<>"']/g, m => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
    }
})();
