/**
 * main.js — Global Bootstrap
 * Loaded on every page via base.html.
 * Only initialises shared, cross-page behaviour.
 * Page-specific modules (wizard, results, history, chat) are
 * loaded through each template's own {% block scripts %} tag.
 */
import { initTheme }      from './theme.js';
import { initLanguage }   from './language.js';
import { initAnimations } from './animations.js';

document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    initLanguage();
    initAnimations();
});
