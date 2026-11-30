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
            startDeckLoadingStream(deckId);
        }
    });
});

function startDeckLoadingStream(deckId) {
    const loadingModal = document.getElementById("deck-loading-modal");
    const cardInfo = document.getElementById("loading-card-info");
    const progressBar = document.getElementById("progress-bar");
    const timerText = document.getElementById("loading-timer");

    loadingModal?.classList.remove("hidden");
    if (progressBar) progressBar.style.width = "0%";

    const eventSource = new EventSource(`/stream_deck/${deckId}`);
    let startTime = null;
    let targetRemainingSeconds = 0;
    let completedCards = 0;
    let totalCards = 0;
    let countdownInterval = null;

    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);

        if (data.type === "init") {
            startTime = Date.now();
            totalCards = data.total;
            targetRemainingSeconds = data.estimated_seconds;

            cardInfo.textContent = `Fetching card arts (0 / ${totalCards})...`;
            timerText.textContent = `Estimated time remaining: ${formatTimeRemaining(targetRemainingSeconds)}`;

            // Live 500ms (half-second) interval timer with dynamic recalculation
            countdownInterval = setInterval(() => {
                const elapsed = (Date.now() - startTime) / 1000;

                if (completedCards > 0 && completedCards < totalCards) {
                    const avgTimePerCard = elapsed / completedCards;
                    const remainingCards = totalCards - completedCards;
                    targetRemainingSeconds = remainingCards * avgTimePerCard;
                }

                // Minimum 1s constraint prevents timer hitting 0 before fetch finishes
                const remaining = completedCards < totalCards
                    ? Math.max(1, targetRemainingSeconds)
                    : 0;

                timerText.textContent = `Estimated time remaining: ${formatTimeRemaining(remaining)}`;
            }, 500);

        } else if (data.type === "progress") {
            completedCards = data.completed;
            const pct = Math.round((completedCards / totalCards) * 100);
            if (progressBar) progressBar.style.width = `${pct}%`;
            cardInfo.textContent = `Fetching: ${data.card} (${completedCards} / ${totalCards})`;

        } else if (data.type === "complete") {
            clearInterval(countdownInterval);
            eventSource.close();
            timerText.textContent = "Loading complete!";
            window.location.href = `/${deckId}/`;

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

// Art Selector Modal State & Handlers
let activeCard = null;

const artModal = document.getElementById("art-modal");
const artGrid = document.getElementById("art-grid");
const langSelector = document.getElementById("language-selector");
const closeButton = artModal?.querySelector(".close");

document.querySelectorAll(".art-button").forEach(button => {
    button.addEventListener("click", async () => {
        activeCard = button.closest(".card");

        // Card back: list local files, no language UI
        if (activeCard.dataset.isBack === "true") {
            if (langSelector) langSelector.innerHTML = "<strong>Choose a card back</strong>";
            if (artGrid) artGrid.innerHTML = "Loading…";
            artModal?.classList.remove("hidden");

            try {
                const res = await fetch("/api/backs");
                const backs = await res.json();
                if (backs.length === 0) {
                    artGrid.textContent = "No images found in static/backs.";
                } else {
                    renderArtGrid(backs);
                }
            } catch (err) {
                artGrid.textContent = "Failed to load card backs.";
            }
            return;
        }

        const imagesByLang = JSON.parse(activeCard.dataset.images || "{}");
        const allLangs = Object.keys(imagesByLang);

        if (langSelector) langSelector.innerHTML = "";
        if (artGrid) artGrid.innerHTML = "";

        if (allLangs.length === 0) {
            if (artGrid) artGrid.textContent = "No alternate art found.";
            artModal?.classList.remove("hidden");
            return;
        }

        const defaultLangSetting = window.DEFAULT_LANG || "en";
        let showOnlyDefault = window.ONLY_DEFAULT_LANG ?? false;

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
        artModal?.classList.remove("hidden");
    });
});

function renderArtGrid(images) {
    if (!artGrid) return;
    artGrid.innerHTML = "";
    (images || []).forEach(imgUrl => {
        const image = document.createElement("img");
        image.src = imgUrl;
        image.className = "modal-image";
        image.addEventListener("click", () => selectArt(imgUrl));
        artGrid.appendChild(image);
    });
}

closeButton?.addEventListener("click", closeModal);

function closeModal() {
    artModal?.classList.add("hidden");
}

function selectArt(imgUrl) {
    if (activeCard) {
        const imgEl = activeCard.querySelector(".card-image");
        if (imgEl) imgEl.src = imgUrl;
        activeCard.dataset.selectedUrl = imgUrl;
        activeCard.dataset.flipped = "false";
        refreshFlip(activeCard);
    }
    closeModal();
}

// Double-faced cards
function currentFront(cardEl) {
    const imgEl = cardEl.querySelector(".card-image");
    return cardEl.dataset.selectedUrl || cardEl.dataset.front || (imgEl ? imgEl.src : null);
}

function backFaceFor(cardEl) {
    const backs = JSON.parse(cardEl.dataset.backs || "{}");
    return backs[currentFront(cardEl)] || null;
}

function refreshFlip(cardEl) {
    const btn = cardEl.querySelector(".flip-button");
    if (btn) btn.classList.toggle("hidden", !backFaceFor(cardEl));
}

document.querySelectorAll(".card").forEach(cardEl => {
    refreshFlip(cardEl);
    cardEl.querySelector(".flip-button")?.addEventListener("click", () => {
        const imgEl = cardEl.querySelector(".card-image");
        const back = backFaceFor(cardEl);
        if (!imgEl || !back) return;
        const flipped = cardEl.dataset.flipped === "true";
        imgEl.src = flipped ? currentFront(cardEl) : back;
        cardEl.dataset.flipped = flipped ? "false" : "true";
    });
});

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
            if (printBack) {
                const backImg = cardEl.querySelector(".card-image");
                backImage = cardEl.dataset.selectedUrl || (backImg ? backImg.src : null);
            }
            return;
        }
        if (skip[cardEl.dataset.section]) return;

        const name = cardEl.querySelector(".card-name")?.textContent.trim() || "";
        const quantity = parseInt(cardEl.dataset.quantity, 10) || 1;
        const image = currentFront(cardEl);
        const back = backFaceFor(cardEl);

        cards.push({ name, quantity, image, back });
    });

    const pdfModal = document.getElementById("pdf-modal");
    pdfModal?.classList.remove("hidden");

    try {
        if (!window.DECK_ID) throw new Error("Deck ID is undefined");

        const res = await fetch(`/generate_pdf/${window.DECK_ID}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ cards, back: backImage })
        });

        if (!res.ok) throw new Error("PDF generation failed");

        const blob = await res.blob();
        const contentDisposition = res.headers.get("Content-Disposition");
        let filename = "Arcana_Proxy.pdf";

        if (contentDisposition && contentDisposition.includes("filename=")) {
            filename = contentDisposition.split("filename=")[1].replace(/"/g, "").trim();
        }

        const url = window.URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);

    } catch (err) {
        console.error(err);
        alert("Failed to generate PDF: " + err.message);
    } finally {
        pdfModal?.classList.add("hidden");
    }
});