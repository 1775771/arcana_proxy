"use strict";

// Values sent by the server (only present on a deck page)
const ARCANA = window.ARCANA || {};
const MAX_QTY = ARCANA.maxQuantity || 99;
const MAX_ADDED = ARCANA.maxAddedCards || 300;

// Theme Toggle Logic
const themeToggle = document.getElementById("theme-toggle");

function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    if (themeToggle) {
        themeToggle.textContent = theme === "dark" ? "☀️" : "🌙";
    }
}

const savedTheme = localStorage.getItem("theme") || "light";
applyTheme(savedTheme);

themeToggle?.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme");
    const next = current === "dark" ? "light" : "dark";
    localStorage.setItem("theme", next);
    applyTheme(next);
});

// Language Display Names Mapping
const LANG_NAMES = {
    en: "English",
    es: "Spanish",
    fr: "French",
    de: "German",
    it: "Italian",
    pt: "Portuguese",
    ja: "Japanese",
    ko: "Korean",
    ru: "Russian",
    zhs: "Simplified Chinese",
    zht: "Traditional Chinese",
    ph: "Phyrexian"
};

// Time Formatting Helper
function formatTimeRemaining(seconds) {
    const totalSec = Math.round(seconds);
    if (totalSec < 60) {
        return `${totalSec}s`;
    }
    const mins = Math.floor(totalSec / 60);
    const secs = totalSec % 60;
    if (totalSec < 3600) {
        return `${mins}m ${secs}s`;
    }
    const hours = Math.floor(totalSec / 3600);
    const remMins = mins % 60;
    return `${hours}h ${remMins}m ${secs}s`;
}

// Real-Time SSE Deck Fetching & Progress Countdown
function parseDeckId(text) {
    text = (text || "").trim();
    if (/^\d+$/.test(text)) return text;
    const match = text.match(/\/decks\/(\d+)/);
    return match ? match[1] : null;
}

document.querySelectorAll("form.home-search-form, form.deck-search").forEach(form => {
    form.addEventListener("submit", (e) => {
        const input = form.querySelector('input[name="deck_url"]');
        const deckId = parseDeckId(input?.value);

        if (deckId) {
            e.preventDefault();
            startDeckLoadingStream(`/stream_deck/${deckId}`, `/${deckId}/`);
        }
    });
});

// Import of a pasted list: the server stores it, then the loading bar follows the same stream as a deck
document.querySelectorAll("form.import-form").forEach(form => {
    form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const errorEl = form.querySelector(".import-error");
        const button = form.querySelector('button[type="submit"]');
        errorEl?.classList.add("hidden");
        if (button) button.disabled = true;

        try {
            const res = await fetch(form.action, {
                method: "POST",
                headers: { "Accept": "application/json" },
                body: new FormData(form)
            });
            let data = {};
            try {
                data = await res.json();
            } catch {
                // not JSON (for example a size limit): handled below
            }
            if (!res.ok) {
                throw new Error(data.error || (res.status === 413 ? "That list is too big." : "The list could not be imported."));
            }
            startDeckLoadingStream(data.stream, data.page);
        } catch (err) {
            if (errorEl) {
                errorEl.textContent = err.message;
                errorEl.classList.remove("hidden");
            }
        } finally {
            if (button) button.disabled = false;
        }
    });
});

function startDeckLoadingStream(streamUrl, pageUrl) {
    const loadingModal = document.getElementById("deck-loading-modal");
    const cardInfo = document.getElementById("loading-card-info");
    const progressBar = document.getElementById("progress-bar");
    const timerText = document.getElementById("loading-timer");

    loadingModal?.classList.remove("hidden");
    if (progressBar) progressBar.style.width = "0%";

    const eventSource = new EventSource(streamUrl);
    let startTime = null;
    let targetRemainingSeconds = 0;
    let completedSteps = 0;
    let totalSteps = 0;
    let countdownInterval = null;

    // One step = one request to Scryfall; the total can still change while loading
    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);

        if (data.type === "init") {
            startTime = Date.now();
            totalSteps = data.total;
            targetRemainingSeconds = data.estimated_seconds;

            cardInfo.textContent = totalSteps === 0
                ? "Everything is cached, opening the deck..."
                : "Fetching card data...";
            timerText.textContent = `Estimated time remaining: ${formatTimeRemaining(targetRemainingSeconds)}`;

            // Live 500ms (half-second) interval timer with dynamic recalculation
            countdownInterval = setInterval(() => {
                const elapsed = (Date.now() - startTime) / 1000;

                if (completedSteps > 0 && completedSteps < totalSteps) {
                    const avgTimePerStep = elapsed / completedSteps;
                    targetRemainingSeconds = (totalSteps - completedSteps) * avgTimePerStep;
                }

                // Minimum 1s constraint prevents timer hitting 0 before fetch finishes
                const remaining = completedSteps < totalSteps
                    ? Math.max(1, targetRemainingSeconds)
                    : 0;

                timerText.textContent = `Estimated time remaining: ${formatTimeRemaining(remaining)}`;
            }, 500);

        } else if (data.type === "progress") {
            completedSteps = data.completed;
            if (typeof data.total === "number") totalSteps = data.total;
            const pct = totalSteps > 0 ? Math.min(100, Math.round((completedSteps / totalSteps) * 100)) : 100;
            if (progressBar) progressBar.style.width = `${pct}%`;
            cardInfo.textContent = `Fetching ${data.card} (${completedSteps} / ${totalSteps})`;

        } else if (data.type === "complete") {
            clearInterval(countdownInterval);
            eventSource.close();
            timerText.textContent = "Loading complete!";
            window.location.href = pageUrl;

        } else if (data.type === "error") {
            clearInterval(countdownInterval);
            eventSource.close();
            alert("Error loading deck: " + data.message);
            loadingModal?.classList.add("hidden");
        }
    };

    eventSource.onerror = () => {
        clearInterval(countdownInterval);
        eventSource.close();
        alert("Connection lost while fetching deck.");
        loadingModal?.classList.add("hidden");
    };
}

// ---------------------------------------------------------------------------
// Everything below is for the deck page
// ---------------------------------------------------------------------------

// Image sources the server accepts (the same rule as the server's PDF check)
function isAllowedArt(url) {
    if (typeof url !== "string") return false;
    if (/^\/static\/backs\/[\w][\w.-]*$/.test(url)) return true;
    try {
        const parsed = new URL(url);
        return parsed.protocol === "https:" && (ARCANA.allowedImageHosts || []).includes(parsed.hostname);
    } catch {
        return false;
    }
}

// The page may give a local back as an absolute address; the server wants /static/backs/...
function normalizeSrc(url) {
    if (!url) return null;
    const prefix = window.location.origin + "/static/backs/";
    return url.startsWith(prefix) ? url.slice(window.location.origin.length) : url;
}

function clampQty(value) {
    const n = Math.round(Number(value));
    return Number.isFinite(n) ? Math.min(MAX_QTY, Math.max(1, n)) : 1;
}

// Saved choices (per deck) ---------------------------------------------------

const STORE_KEY = ARCANA.deckId ? `arcana.deck.${ARCANA.deckId}` : null;

// Cards added by the user, as read back from storage (anything odd is dropped)
function cleanExtra(list) {
    const out = [];
    if (!Array.isArray(list)) return out;
    for (const e of list) {
        if (!e || typeof e !== "object") continue;
        if (typeof e.id !== "string" || !/^add\|[\w-]{1,64}$/.test(e.id)) continue;
        if (typeof e.name !== "string" || !e.name || e.name.length > 200) continue;
        if (!isAllowedArt(e.front)) continue;
        if (e.back_face && !isAllowedArt(e.back_face)) continue;
        out.push({
            id: e.id,
            name: e.name,
            oracle_id: typeof e.oracle_id === "string" ? e.oracle_id : "",
            front: e.front,
            back_face: e.back_face || "",
            quantity: clampQty(e.quantity)
        });
        if (out.length >= MAX_ADDED) break;
    }
    return out;
}

function loadDeckState() {
    const empty = { art: {}, cardBack: null, print: {}, skip: [], qty: {}, extra: [] };
    try {
        const saved = JSON.parse(localStorage.getItem(STORE_KEY) || "null");
        if (saved && typeof saved === "object") {
            const qty = {};
            if (saved.qty && typeof saved.qty === "object") {
                for (const [id, value] of Object.entries(saved.qty)) qty[id] = clampQty(value);
            }
            return {
                art: saved.art && typeof saved.art === "object" ? saved.art : {},
                cardBack: typeof saved.cardBack === "string" ? saved.cardBack : null,
                print: saved.print && typeof saved.print === "object" ? saved.print : {},
                skip: Array.isArray(saved.skip) ? saved.skip.filter(id => typeof id === "string") : [],
                qty,
                extra: cleanExtra(saved.extra)
            };
        }
    } catch {
        // unreadable or blocked storage: start fresh
    }
    return empty;
}

const deckState = STORE_KEY ? loadDeckState() : null;

function saveDeckState() {
    if (!deckState) return;
    try {
        localStorage.setItem(STORE_KEY, JSON.stringify(deckState));
    } catch {
        // storage full or blocked: choices just won't be remembered
    }
}

// Print settings (shared by all decks) ---------------------------------------

const SETTINGS_KEY = "arcana.print-settings";
const GUIDE_MODES = ["lines", "marks", "none"];
const LIMITS = ARCANA.limits || { scale: [0.5, 1.5], gap: [0, 10], bleed: [0, 5] };

function clamp(value, [lo, hi]) {
    return Math.min(hi, Math.max(lo, value));
}

function sanitizeSettings(raw, base) {
    const out = { ...base };
    if (!raw || typeof raw !== "object") return out;
    if (ARCANA.paperSizes && Object.prototype.hasOwnProperty.call(ARCANA.paperSizes, raw.paper)) out.paper = raw.paper;
    if (GUIDE_MODES.includes(raw.guides)) out.guides = raw.guides;
    for (const [key, range] of [["scale", LIMITS.scale], ["gap_mm", LIMITS.gap], ["bleed_mm", LIMITS.bleed]]) {
        const value = Number(raw[key]);
        if (raw[key] !== "" && raw[key] !== null && raw[key] !== undefined && Number.isFinite(value)) {
            out[key] = clamp(value, range);
        }
    }
    return out;
}

const PRINT_DEFAULTS = ARCANA.printDefaults || {};
let printSettings = (() => {
    let stored = null;
    try {
        stored = JSON.parse(localStorage.getItem(SETTINGS_KEY) || "null");
    } catch {
        // ignore unreadable storage
    }
    return sanitizeSettings(stored, PRINT_DEFAULTS);
})();

function savePrintSettings() {
    try {
        localStorage.setItem(SETTINGS_KEY, JSON.stringify(printSettings));
    } catch {
        // ignore
    }
}

function settingsPayload() {
    const { paper, scale, guides, gap_mm, bleed_mm } = printSettings;
    return { paper, scale, guides, gap_mm, bleed_mm };
}

// Settings modal
const settingsModal = document.getElementById("settings-modal");
const settingsFields = {
    paper: document.getElementById("set-paper"),
    scale: document.getElementById("set-scale"),
    guides: document.getElementById("set-guides"),
    gap_mm: document.getElementById("set-gap"),
    bleed_mm: document.getElementById("set-bleed")
};

function fillSettingsForm() {
    for (const [key, field] of Object.entries(settingsFields)) {
        if (field) field.value = printSettings[key];
    }
}

function readSettingsForm() {
    const raw = {};
    for (const [key, field] of Object.entries(settingsFields)) {
        if (field) raw[key] = field.value;
    }
    printSettings = sanitizeSettings(raw, printSettings);
    savePrintSettings();
    fillSettingsForm();   // shows the corrected value if it was out of range
}

document.getElementById("settings-button")?.addEventListener("click", () => {
    fillSettingsForm();
    settingsModal?.classList.remove("hidden");
});

document.getElementById("settings-close")?.addEventListener("click", () => settingsModal?.classList.add("hidden"));

Object.values(settingsFields).forEach(field => field?.addEventListener("change", readSettingsForm));

document.getElementById("btn-calibrate")?.addEventListener("click", () => {
    const input = document.getElementById("set-measured");
    const measured = Number(input?.value);
    if (!Number.isFinite(measured) || measured < 30 || measured > 100) {
        alert("Enter the width of a printed card in millimetres, for example 62.5.");
        return;
    }
    // printed width = PDF width x printer factor, so the new scale is the old one x measured / wanted width
    const next = Math.round(printSettings.scale * measured / ARCANA.cardWidthMm * 1000) / 1000;
    printSettings = { ...printSettings, scale: clamp(next, LIMITS.scale) };
    savePrintSettings();
    fillSettingsForm();
    if (input) input.value = "";
});

document.getElementById("btn-reset-settings")?.addEventListener("click", () => {
    try {
        localStorage.removeItem(SETTINGS_KEY);
    } catch {
        // ignore
    }
    printSettings = sanitizeSettings(null, PRINT_DEFAULTS);
    fillSettingsForm();
});

document.getElementById("btn-reset-deck")?.addEventListener("click", () => {
    if (!confirm("Forget the art, quantities, added cards and print choices you made for this deck?")) return;
    try {
        localStorage.removeItem(STORE_KEY);
    } catch {
        // ignore
    }
    window.location.reload();
});

// Art Selector Modal State & Handlers
let activeCard = null;
let activeBacks = {};     // front PNG -> back-face PNG, for the card being edited
let artRequest = 0;       // lets a late answer be ignored after the modal was closed

const artModal = document.getElementById("art-modal");
const artGrid = document.getElementById("art-grid");
const langSelector = document.getElementById("language-selector");
const closeButton = artModal?.querySelector(".close");

// All printings of a card are only fetched when "Change art" is clicked, then kept for the page's life
const printingsCache = new Map();

async function loadPrintings(oracleId) {
    if (printingsCache.has(oracleId)) return printingsCache.get(oracleId);
    const res = await fetch(`/api/printings?oracle=${encodeURIComponent(oracleId)}`);
    let data = {};
    try {
        data = await res.json();
    } catch {
        // not JSON: handled below
    }
    if (!res.ok) throw new Error(data.error || "the server could not load the printings");
    printingsCache.set(oracleId, data);
    return data;
}

async function openArt(cardEl) {
    activeCard = cardEl;
    const requestId = ++artRequest;

    // Card back: list local files, no language UI
    if (activeCard.dataset.isBack === "true") {
        activeBacks = {};
        if (langSelector) langSelector.innerHTML = "<strong>Choose a card back</strong>";
        if (artGrid) artGrid.innerHTML = "Loading…";
        artModal?.classList.remove("hidden");

        try {
            const res = await fetch("/api/backs");
            const backs = await res.json();
            if (requestId !== artRequest) return;
            if (backs.length === 0) {
                artGrid.textContent = "No images found in static/backs.";
            } else {
                renderArtGrid(backs);
            }
        } catch (err) {
            if (requestId === artRequest) artGrid.textContent = "Failed to load card backs.";
        }
        return;
    }

    if (langSelector) langSelector.innerHTML = "";
    if (artGrid) artGrid.textContent = "Loading all printings…";
    artModal?.classList.remove("hidden");

    let data;
    try {
        data = await loadPrintings(activeCard.dataset.oracle);
    } catch (err) {
        if (requestId === artRequest) artGrid.textContent = `Could not load the printings: ${err.message}`;
        return;
    }
    if (requestId !== artRequest) return;   // the modal was closed or another card was opened

    activeBacks = data.backs || {};
    openArtPicker(data.images || {});
}

function openArtPicker(imagesByLang) {
    const allLangs = Object.keys(imagesByLang);

    if (langSelector) langSelector.innerHTML = "";
    if (artGrid) artGrid.innerHTML = "";

    if (allLangs.length === 0) {
        if (artGrid) artGrid.textContent = "No alternate art found.";
        return;
    }

    const defaultLangSetting = ARCANA.defaultLang || "en";
    let showOnlyDefault = ARCANA.onlyDefaultLang ?? false;

    // Language of the art currently on the card (the deck's printing, or whatever was picked last)
    const current = currentFront(activeCard);
    const currentLang = allLangs.find(l => (imagesByLang[l] || []).includes(current));

    // If the current art isn't in the default language, its language must be visible
    if (currentLang && currentLang !== defaultLangSetting) showOnlyDefault = false;

    let preferredLang = currentLang || defaultLangSetting;

    function updateModalView() {
        if (!langSelector) return;
        langSelector.innerHTML = "";

        // Toggle checkbox to switch between default language only or all languages
        const toggleContainer = document.createElement("label");
        toggleContainer.className = "lang-toggle-label";
        toggleContainer.style.cssText = "display: flex; align-items: center; gap: 6px; font-size: 0.9em; cursor: pointer; margin-right: 12px;";

        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.checked = !showOnlyDefault;
        checkbox.addEventListener("change", (e) => {
            showOnlyDefault = !e.target.checked;
            updateModalView();
        });

        toggleContainer.appendChild(checkbox);
        toggleContainer.appendChild(document.createTextNode("Show all languages"));
        langSelector.appendChild(toggleContainer);

        const availableLangs = showOnlyDefault
            ? allLangs.filter(l => l === defaultLangSetting || (allLangs.indexOf(defaultLangSetting) === -1 && l === "en"))
            : allLangs;

        const targetLangs = availableLangs.length > 0 ? availableLangs : [allLangs[0]];

        targetLangs.forEach(lang => {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "lang-btn";
            btn.dataset.lang = lang;
            btn.textContent = LANG_NAMES[lang] || lang.toUpperCase();
            btn.addEventListener("click", () => {
                preferredLang = lang;
                document.querySelectorAll(".lang-btn").forEach(b => b.classList.remove("active"));
                btn.classList.add("active");
                renderArtGrid(imagesByLang[lang]);
            });
            langSelector.appendChild(btn);
        });

        // Open on the language being browsed, else the default, else English, else the first one
        const selectedLang = targetLangs.includes(preferredLang)
            ? preferredLang
            : (imagesByLang[defaultLangSetting] && targetLangs.includes(defaultLangSetting)
                ? defaultLangSetting
                : (targetLangs.includes("en") ? "en" : targetLangs[0]));

        const activeBtn = langSelector.querySelector(`[data-lang="${selectedLang}"]`) || langSelector.children[1];
        if (activeBtn) activeBtn.classList.add("active");

        renderArtGrid(imagesByLang[selectedLang] || imagesByLang[targetLangs[0]]);
    }

    updateModalView();
}

function renderArtGrid(images) {
    if (!artGrid) return;
    artGrid.innerHTML = "";
    (images || []).forEach(imgUrl => {
        const image = document.createElement("img");
        image.loading = "lazy";   // basic lands have hundreds of printings
        image.decoding = "async";
        image.src = imgUrl;
        image.className = "modal-image";
        image.addEventListener("click", () => selectArt(imgUrl));
        artGrid.appendChild(image);
    });
}

closeButton?.addEventListener("click", closeModal);

const addModal = document.getElementById("add-modal");

document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    closeModal();
    settingsModal?.classList.add("hidden");
    addModal?.classList.add("hidden");
});

function closeModal() {
    artRequest++;   // ignore any answer still on its way
    artModal?.classList.add("hidden");
}

// Put an art on a card tile (also used to restore saved choices)
function setCardArt(cardEl, front, back) {
    const imgEl = cardEl.querySelector(".card-image");
    if (imgEl) {
        imgEl.src = front;
        imgEl.classList.remove("missing");
    }
    cardEl.dataset.selectedUrl = front;
    cardEl.dataset.selectedBack = back || "";
    cardEl.dataset.flipped = "false";
    refreshFlip(cardEl);
}

function persistArt(cardEl, front, back) {
    if (!deckState) return;
    if (cardEl.dataset.added === "true") {
        // an added card keeps its chosen art in its own entry
        const entry = deckState.extra.find(e => e.id === cardEl.dataset.id);
        if (entry) {
            entry.front = front;
            entry.back_face = back || "";
        }
    } else if (cardEl.dataset.isBack === "true") {
        deckState.cardBack = front === cardEl.dataset.front ? null : front;
    } else if (front === cardEl.dataset.front) {
        delete deckState.art[cardEl.dataset.id];
    } else {
        deckState.art[cardEl.dataset.id] = { front, back };
    }
    saveDeckState();
}

function selectArt(imgUrl) {
    if (activeCard) {
        const back = activeCard.dataset.isBack === "true" ? null : (activeBacks[imgUrl] || null);
        setCardArt(activeCard, imgUrl, back);
        persistArt(activeCard, imgUrl, back);
    }
    closeModal();
}

// Double-faced cards
function currentFront(cardEl) {
    const imgEl = cardEl.querySelector(".card-image");
    return cardEl.dataset.selectedUrl || cardEl.dataset.front || (imgEl ? imgEl.getAttribute("src") : null);
}

function backFaceFor(cardEl) {
    if (cardEl.dataset.selectedUrl) return cardEl.dataset.selectedBack || null;
    return cardEl.dataset.backFace || null;
}

function refreshFlip(cardEl) {
    const btn = cardEl.querySelector(".flip-button");
    if (btn) btn.classList.toggle("hidden", !backFaceFor(cardEl));
}

// Quantities -----------------------------------------------------------------

// Section badges and the deck total follow the quantities shown on the tiles
function refreshCounts() {
    let total = 0;
    document.querySelectorAll(".deck-section").forEach(section => {
        let sum = 0;
        section.querySelectorAll(".card").forEach(cardEl => {
            sum += Number(cardEl.dataset.quantity) || 0;
        });
        const badge = section.querySelector(".section-count");
        if (badge) badge.textContent = String(sum);
    });
    document.querySelectorAll(".card").forEach(cardEl => {
        if (cardEl.dataset.section === "commander" || cardEl.dataset.section === "main") {
            total += Number(cardEl.dataset.quantity) || 0;
        }
    });
    const totalEl = document.getElementById("total-cards");
    if (totalEl) totalEl.textContent = String(total);
}

function setQuantity(cardEl, value, save = true) {
    const quantity = clampQty(value);
    cardEl.dataset.quantity = String(quantity);

    const display = cardEl.querySelector(".card-qty-display");
    if (display) display.textContent = String(quantity);
    const minus = cardEl.querySelector(".qty-minus");
    const plus = cardEl.querySelector(".qty-plus");
    if (minus) minus.disabled = quantity <= 1;
    if (plus) plus.disabled = quantity >= MAX_QTY;

    if (save && deckState) {
        const id = cardEl.dataset.id;
        if (cardEl.dataset.added === "true") {
            const entry = deckState.extra.find(e => e.id === id);
            if (entry) entry.quantity = quantity;
        } else if (quantity === Number(cardEl.dataset.baseQuantity)) {
            delete deckState.qty[id];     // back to what the deck says: nothing to remember
        } else {
            deckState.qty[id] = quantity;
        }
        saveDeckState();
    }
    refreshCounts();
}

// Cards added by the user ----------------------------------------------------

const addedGrid = document.getElementById("added-grid");
const addedSection = document.getElementById("added-section");

function refreshAddedSection() {
    addedSection?.classList.toggle("hidden", !deckState || deckState.extra.length === 0);
}

function buildAddedTile(entry) {
    const template = document.getElementById("card-template");
    if (!template || !addedGrid) return null;
    const cardEl = template.content.firstElementChild.cloneNode(true);
    cardEl.dataset.id = entry.id;
    cardEl.dataset.oracle = entry.oracle_id || "";
    cardEl.dataset.front = entry.front;
    cardEl.dataset.backFace = entry.back_face || "";
    cardEl.dataset.section = "added";
    cardEl.dataset.added = "true";

    cardEl.querySelector(".card-name").textContent = entry.name;
    const imgEl = cardEl.querySelector(".card-image");
    imgEl.src = entry.front;
    imgEl.alt = entry.name;
    imgEl.classList.remove("missing");
    cardEl.querySelector(".art-button").disabled = !entry.oracle_id;
    cardEl.querySelector(".remove-button")?.classList.remove("hidden");

    addedGrid.appendChild(cardEl);
    wireCard(cardEl);
    setQuantity(cardEl, entry.quantity, false);
    return cardEl;
}

// Adds one card (as answered by /api/resolve_list). False when the limit is reached.
function addExtra(card) {
    if (!deckState) return false;
    const id = `add|${card.id}`;
    const existing = deckState.extra.find(e => e.id === id);
    if (existing) {
        existing.quantity = clampQty(existing.quantity + card.quantity);
        const tile = [...document.querySelectorAll("#added-grid .card")].find(c => c.dataset.id === id);
        if (tile) setQuantity(tile, existing.quantity, false);
        saveDeckState();
        return true;
    }
    const entry = cleanExtra([{
        id, name: card.name, oracle_id: card.oracle_id || "", front: card.front,
        back_face: card.back_face || "", quantity: card.quantity
    }])[0];
    if (!entry || deckState.extra.length >= MAX_ADDED) return false;
    deckState.extra.push(entry);
    saveDeckState();
    buildAddedTile(entry);
    refreshAddedSection();
    return true;
}

function removeExtra(cardEl) {
    if (!deckState) return;
    const id = cardEl.dataset.id;
    deckState.extra = deckState.extra.filter(e => e.id !== id);
    deckState.skip = deckState.skip.filter(x => x !== id);
    saveDeckState();
    cardEl.remove();
    refreshAddedSection();
    refreshCounts();
}

// Wires every button of a card tile (deck cards at start, added cards when they are created)
function wireCard(cardEl) {
    refreshFlip(cardEl);

    cardEl.querySelector(".art-button")?.addEventListener("click", () => openArt(cardEl));

    cardEl.querySelector(".flip-button")?.addEventListener("click", () => {
        const imgEl = cardEl.querySelector(".card-image");
        const back = backFaceFor(cardEl);
        if (!imgEl || !back) return;
        const flipped = cardEl.dataset.flipped === "true";
        imgEl.src = flipped ? currentFront(cardEl) : back;
        cardEl.dataset.flipped = flipped ? "false" : "true";
    });

    // "Print" checkbox of a single card
    const printBox = cardEl.querySelector(".print-card");
    printBox?.addEventListener("change", () => {
        cardEl.classList.toggle("skipped", !printBox.checked);
        if (!deckState) return;
        const id = cardEl.dataset.id;
        deckState.skip = deckState.skip.filter(x => x !== id);
        if (!printBox.checked) deckState.skip.push(id);
        saveDeckState();
    });

    cardEl.querySelector(".qty-minus")?.addEventListener("click", () => setQuantity(cardEl, Number(cardEl.dataset.quantity) - 1));
    cardEl.querySelector(".qty-plus")?.addEventListener("click", () => setQuantity(cardEl, Number(cardEl.dataset.quantity) + 1));
    cardEl.querySelector(".remove-button")?.addEventListener("click", () => removeExtra(cardEl));

    if (cardEl.querySelector(".qty-btn")) setQuantity(cardEl, Number(cardEl.dataset.quantity), false);
}

document.querySelectorAll(".card").forEach(wireCard);

// "Add cards" panel -----------------------------------------------------------

const addStatus = document.getElementById("add-status");
const addSearch = document.getElementById("add-search");
const addQty = document.getElementById("add-qty");
const addList = document.getElementById("add-list");
const addSuggestions = document.getElementById("add-suggestions");

document.getElementById("add-cards-button")?.addEventListener("click", () => {
    addModal?.classList.remove("hidden");
    addSearch?.focus();
});

document.getElementById("add-close")?.addEventListener("click", () => addModal?.classList.add("hidden"));

// Name suggestions while typing (optional: the search works without them)
let suggestTimer = null;
let suggestRequest = 0;

addSearch?.addEventListener("input", () => {
    clearTimeout(suggestTimer);
    const query = addSearch.value.trim();
    if (query.length < 2) {
        addSuggestions?.replaceChildren();
        return;
    }
    suggestTimer = setTimeout(async () => {
        const requestId = ++suggestRequest;
        try {
            const res = await fetch(`/api/autocomplete?q=${encodeURIComponent(query)}`);
            if (!res.ok) return;
            const names = await res.json();
            if (requestId !== suggestRequest || !Array.isArray(names)) return;
            addSuggestions?.replaceChildren(...names.map(name => {
                const option = document.createElement("option");
                option.value = name;
                return option;
            }));
        } catch {
            // suggestions are optional
        }
    }, 250);
});

// Looks the text up on the server and adds what it finds. True when something was added.
async function addCardsFromText(text) {
    if (!text.trim() || !addStatus) return false;
    addStatus.textContent = "Looking up cards…";
    try {
        const res = await fetch("/api/resolve_list", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text })
        });
        let data = {};
        try {
            data = await res.json();
        } catch {
            // not JSON: handled below
        }
        if (!res.ok) throw new Error(data.error || "the server could not look up the cards");

        let added = 0;
        let full = false;
        for (const card of data.cards || []) {
            if (addExtra(card)) added += card.quantity;
            else full = true;
        }
        const parts = [];
        if (added) parts.push(`Added ${added} card${added === 1 ? "" : "s"}.`);
        if (data.not_found?.length) parts.push(`Not found on Scryfall: ${data.not_found.join(", ")}.`);
        if (full) parts.push(`A deck can hold at most ${MAX_ADDED} different added cards.`);
        addStatus.textContent = parts.join(" ") || "Nothing to add.";
        return added > 0;
    } catch (err) {
        addStatus.textContent = `Could not add the cards: ${err.message}`;
        return false;
    }
}

async function addFromSearch() {
    const name = (addSearch?.value || "").trim();
    if (!name) return;
    // the quantity goes in front of the name, like in a list; a name that starts with a digit stays safe
    const ok = await addCardsFromText(`${clampQty(addQty?.value)} ${name}`);
    if (ok) {
        addSearch.value = "";
        if (addQty) addQty.value = "1";
        addSuggestions?.replaceChildren();
        addSearch.focus();
    }
}

document.getElementById("add-search-btn")?.addEventListener("click", addFromSearch);
addSearch?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
        e.preventDefault();
        addFromSearch();
    }
});

document.getElementById("add-list-btn")?.addEventListener("click", async () => {
    if (await addCardsFromText(addList?.value || "") && addList) addList.value = "";
});

// The three print switches in the section headings
const SWITCHES = { back: "print-back", tokens: "print-tokens", rest: "print-rest" };

for (const [key, id] of Object.entries(SWITCHES)) {
    document.getElementById(id)?.addEventListener("change", (e) => {
        if (!deckState) return;
        deckState.print[key] = e.target.checked;
        saveDeckState();
    });
}

// Restore what was chosen the last time this deck was open
function applySavedState() {
    if (!deckState) return;

    // cards added earlier come back first, so the choices below also reach them
    deckState.extra.forEach(buildAddedTile);
    refreshAddedSection();

    document.querySelectorAll(".card").forEach(cardEl => {
        const id = cardEl.dataset.id;
        const imgEl = cardEl.querySelector(".card-image");

        if (cardEl.dataset.isBack === "true") {
            if (deckState.cardBack && isAllowedArt(deckState.cardBack)) {
                setCardArt(cardEl, deckState.cardBack, null);
                // the saved back may have been deleted or renamed since: fall back to the default one
                imgEl?.addEventListener("error", () => {
                    delete cardEl.dataset.selectedUrl;
                    if (cardEl.dataset.front) imgEl.src = cardEl.dataset.front;
                    deckState.cardBack = null;
                    saveDeckState();
                }, { once: true });
            }
            return;
        }

        if (cardEl.dataset.added !== "true") {
            const saved = deckState.art[id];
            if (saved && isAllowedArt(saved.front) && (!saved.back || isAllowedArt(saved.back))) {
                setCardArt(cardEl, saved.front, saved.back || null);
            }
            if (deckState.qty[id]) setQuantity(cardEl, deckState.qty[id], false);
        }

        const printBox = cardEl.querySelector(".print-card");
        if (printBox && deckState.skip.includes(id)) {
            printBox.checked = false;
            cardEl.classList.add("skipped");
        }
    });

    for (const [key, id] of Object.entries(SWITCHES)) {
        const box = document.getElementById(id);
        if (box && typeof deckState.print[key] === "boolean") box.checked = deckState.print[key];
    }
    refreshCounts();
}

applySavedState();

// PDF Generation Request Handler
document.getElementById("done-button")?.addEventListener("click", async () => {
    const printBack = document.getElementById("print-back")?.checked ?? true;
    const printTokens = document.getElementById("print-tokens")?.checked ?? true;
    const printRest = document.getElementById("print-rest")?.checked ?? false;
    const skip = { token: !printTokens, other: !printRest };

    let backImage = null;
    const cards = [];
    document.querySelectorAll(".card").forEach(cardEl => {
        // The card back is never printed as a front, only used for the backs
        if (cardEl.dataset.isBack === "true") {
            if (printBack) backImage = normalizeSrc(currentFront(cardEl));
            return;
        }
        if (skip[cardEl.dataset.section]) return;
        if (cardEl.querySelector(".print-card")?.checked === false) return;

        const name = cardEl.querySelector(".card-name")?.textContent.trim() || "";
        const quantity = parseInt(cardEl.dataset.quantity, 10) || 1;
        const image = normalizeSrc(currentFront(cardEl));
        const back = normalizeSrc(backFaceFor(cardEl));

        if (image) cards.push({ name, quantity, image, back });
    });

    if (cards.length === 0) {
        alert("Nothing to print: every card is switched off.");
        return;
    }

    const pdfModal = document.getElementById("pdf-modal");
    pdfModal?.classList.remove("hidden");

    try {
        const res = await fetch("/generate_pdf", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ cards, back: backImage, title: ARCANA.deckTitle, settings: settingsPayload() })
        });

        if (!res.ok) {
            let message = "PDF generation failed";
            try {
                const data = await res.json();
                if (data.error) message = data.error;
            } catch {
                // not JSON: keep the generic message
            }
            throw new Error(message);
        }

        const blob = await res.blob();
        const filename = res.headers.get("X-Filename") || "Arcana_Proxy.pdf";
        const failedImages = parseInt(res.headers.get("X-Failed-Images") || "0", 10);

        const url = window.URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);

        if (failedImages > 0) {
            alert(`The PDF was made, but ${failedImages} image(s) could not be loaded and were left blank.`);
        }

    } catch (err) {
        console.error(err);
        alert("Failed to generate PDF: " + err.message);
    } finally {
        pdfModal?.classList.add("hidden");
    }
});
