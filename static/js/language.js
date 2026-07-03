// Language Switching Logic (English / Arabic)
export function initLanguage() {
    const langToggleBtn = document.getElementById('langToggle');
    const enTexts = document.querySelectorAll('.en-text');
    const arTexts = document.querySelectorAll('.ar-text');
    const appBody = document.getElementById('app-body');

    function setLanguage(isArabic) {
        const langCode = isArabic ? 'ar' : 'en';
        document.documentElement.setAttribute('lang', langCode);
        document.documentElement.lang = langCode;

        if (isArabic) {
            appBody.setAttribute('dir', 'rtl');
            enTexts.forEach(el => el.classList.add('hidden'));
            arTexts.forEach(el => el.classList.remove('hidden'));
            // Update lang button label
            const label = langToggleBtn.querySelector('.font-medium');
            if (label) label.textContent = 'عربي';
        } else {
            appBody.setAttribute('dir', 'ltr');
            arTexts.forEach(el => el.classList.add('hidden'));
            enTexts.forEach(el => el.classList.remove('hidden'));
            const label = langToggleBtn.querySelector('.font-medium');
            if (label) label.textContent = 'EN';
        }
        localStorage.setItem('language', isArabic ? 'ar' : 'en');
    }

    let isArabic = localStorage.getItem('language') === 'ar';
    setLanguage(isArabic);

    if (langToggleBtn) {
        langToggleBtn.addEventListener('click', () => {
            isArabic = !isArabic;
            setLanguage(isArabic);
        });
    }
}
