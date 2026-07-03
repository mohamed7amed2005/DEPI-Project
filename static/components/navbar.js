// Navbar component behaviors (e.g. scroll shadow)
document.addEventListener('DOMContentLoaded', () => {
    const nav = document.querySelector('nav');
    if (nav) {
        window.addEventListener('scroll', () => {
            if (window.scrollY > 20) {
                nav.classList.add('shadow-md', 'bg-white/80', 'dark:bg-[#0a0a0a]/90');
                nav.classList.remove('bg-white/40', 'dark:bg-[#0a0a0a]/80');
            } else {
                nav.classList.remove('shadow-md', 'bg-white/80', 'dark:bg-[#0a0a0a]/90');
                nav.classList.add('bg-white/40', 'dark:bg-[#0a0a0a]/80');
            }
        });
    }
});
