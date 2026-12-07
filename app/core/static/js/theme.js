(() => {
    const storageKey = "campus-hub-theme";
    const systemTheme = window.matchMedia("(prefers-color-scheme: dark)");
    let preference = "system";

    try {
        const savedPreference = localStorage.getItem(storageKey);
        if (savedPreference === "light" || savedPreference === "dark") {
            preference = savedPreference;
        }
    } catch {
        // A browser with storage disabled can still follow the system theme.
    }

    function applyTheme() {
        const isDark = preference === "dark" || (preference === "system" && systemTheme.matches);
        document.documentElement.dataset.theme = isDark ? "dark" : "light";
    }

    applyTheme();
    systemTheme.addEventListener("change", applyTheme);

    document.addEventListener("DOMContentLoaded", () => {
        const selector = document.getElementById("site-theme");
        selector.value = preference;
        selector.parentElement.hidden = false;
        selector.addEventListener("change", () => {
            preference = selector.value;
            applyTheme();
            try {
                localStorage.setItem(storageKey, preference);
            } catch {
                // The selected theme remains active for this page.
            }
        });
    });
})();
