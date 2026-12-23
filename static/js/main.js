// ===== Gợi ý tìm kiếm khi gõ =====
(function () {
    const KIND = { title: "Sách", author: "Tác giả", category: "Thể loại" };
    function attach(form) {
        const input = form.querySelector("input[name=q]");
        const box = form.querySelector(".suggest");
        if (!input || !box) return;
        let timer = null, items = [], idx = -1, seq = 0;

        const close = () => {
            form.classList.remove("has-suggest");
            box.innerHTML = "";
            idx = -1;
};
        const setActive = (i) => {
            const links = box.querySelectorAll("a");
            links.forEach((a, n) => a.classList.toggle("is-active", n === i));
            idx = i;
        };
        function render(list) {
            items = list;
            box.innerHTML = "";
            if (!list.length) return close();
            list.forEach((it) => {
                const a = document.createElement("a");
                a.href = it.url;
                const left = document.createElement("span");
                left.textContent = it.label;
                if (it.sub) {
                    const s = document.createElement("span");
                    s.className = "s-sub";
                    s.textContent = "  " + it.sub;
                    left.appendChild(s);
                }
                const k = document.createElement("span");
                k.className = "s-kind";
                k.textContent = KIND[it.type] || "";
                a.append(left, k);
                box.appendChild(a);
            });
            form.classList.add("has-suggest");
        }
        input.addEventListener("input", () => {
            clearTimeout(timer);
            const q = input.value.trim();
            if (q.length < 1) return close();
            timer = setTimeout(async () => {
                const mine = ++seq;
                try {
                    const r = await fetch("/api/suggest?q=" + encodeURIComponent(q));
                    if (mine === seq) render(await r.json());
                } catch (e) { close(); }
            }, 160);
        });
        input.addEventListener("keydown", (e) => {
            if (!form.classList.contains("has-suggest")) return;
            if (e.key === "ArrowDown") { e.preventDefault(); setActive((idx + 1) % items.length); }
            else if (e.key === "ArrowUp") { e.preventDefault(); setActive((idx - 1 + items.length) % items.length); }
            else if (e.key === "Enter" && idx >= 0) { e.preventDefault(); window.location.href = items[idx].url; }
            else if (e.key === "Escape") close();
        });
        document.addEventListener("click", (e) => { if (!form.contains(e.target)) close(); });
    }
    document.addEventListener("DOMContentLoaded", () => document.querySelectorAll("form.finder, form.nav-search").forEach(attach));
})();

// ===== Tự gửi form khi đổi cách sắp xếp =====
document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-autosubmit]").forEach((el) =>
        el.addEventListener("change", () => el.form.submit()));
});

// ===== Trang đọc sách: cỡ chữ, phông, nền, tiến độ, mục lục =====
document.addEventListener("DOMContentLoaded", () => {
    const reader = document.getElementById("reader");
    if (!reader) return;
    const KEY = "ebook-reader-prefs";
    let prefs = { size: 18, theme: "light", font: "serif" };
    try { prefs = Object.assign(prefs, JSON.parse(localStorage.getItem(KEY) || "{}")); } catch (e) {}

    function apply() {
        reader.style.setProperty("--r-size", prefs.size + "px");
        reader.dataset.theme = prefs.theme;
        reader.dataset.font = prefs.font;
        document.querySelectorAll("[data-theme-btn]").forEach((b) => b.classList.toggle("on", b.dataset.themeBtn === prefs.theme));
        document.querySelectorAll("[data-font-btn]").forEach((b) => b.classList.toggle("on", b.dataset.fontBtn === prefs.font));
        try { localStorage.setItem(KEY, JSON.stringify(prefs)); } catch (e) {}
    }
    document.getElementById("btnFontInc").addEventListener("click", () => { prefs.size = Math.min(30, prefs.size + 2); apply(); });
    document.getElementById("btnFontDec").addEventListener("click", () => { prefs.size = Math.max(14, prefs.size - 2); apply(); });
    document.querySelectorAll("[data-theme-btn]").forEach((b) => b.addEventListener("click", () => { prefs.theme = b.dataset.themeBtn; apply(); }));
    document.querySelectorAll("[data-font-btn]").forEach((b) => b.addEventListener("click", () => { prefs.font = b.dataset.fontBtn; apply(); }));
    apply();

    const bar = document.querySelector(".reader-progress");
    const links = [...document.querySelectorAll(".toc a")];
    const heads = links.map((a) => document.getElementById(a.getAttribute("href").slice(1)));
    function onScroll() {
        const r = reader.getBoundingClientRect();
        const total = r.height - window.innerHeight * 0.6;
        const done = Math.min(1, Math.max(0, (-r.top + 120) / Math.max(total, 1)));
        if (bar) bar.style.width = (done * 100).toFixed(1) + "%";
        let cur = -1;
        heads.forEach((h, i) => { if (h && h.getBoundingClientRect().top < 170) cur = i; });
        links.forEach((a, i) => a.classList.toggle("on", i === cur));
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
});

// ===== Quản trị: điền dữ liệu vào cửa sổ sửa sách =====
document.addEventListener("DOMContentLoaded", () => {
    const modal = document.getElementById("bookModal");
    if (!modal) return;
    modal.addEventListener("show.bs.modal", (ev) => {
        const btn = ev.relatedTarget;
        const data = JSON.parse(btn.dataset.book);
        modal.querySelector("form").action = btn.dataset.url;
        for (const [k, v] of Object.entries(data)) {
            const f = modal.querySelector(`[name="${k}"]`);
            if (f) f.value = v == null ? "" : v;
        }
    });
});
// ===== Đổi giao diện sáng/tối toàn trang (lưu ở trình duyệt) =====
document.addEventListener("DOMContentLoaded", () => {
    const btn = document.getElementById("siteThemeToggle");
    if (!btn) return;

    function syncIcon(theme) {
        btn.textContent = theme === "dark" ? "☀️" : "🌙";
        btn.setAttribute("title", theme === "dark" ? "Chuyển sang giao diện sáng" : "Chuyển sang giao diện tối");
    }

    const current = document.documentElement.getAttribute("data-bs-theme") || "light";
    syncIcon(current);

    btn.addEventListener("click", () => {
        const next = document.documentElement.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
        document.documentElement.setAttribute("data-bs-theme", next);
        try { localStorage.setItem("ebook-site-theme", next); } catch (e) {}
        syncIcon(next);
        window.dispatchEvent(new CustomEvent("site-theme-change", { detail: { theme: next } }));
    });
});

// ===== Lọc tức thì không dấu tiếng Việt cho các bảng quản trị =====
document.addEventListener("DOMContentLoaded", () => {
    const norm = (str) =>
        String(str || "")
            .toLowerCase()
            .replace(/[đĐ]/g, "d")
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "");

    document.querySelectorAll("[data-live-filter]").forEach((root) => {
        const input = root.querySelector("[data-filter-input]");
        const selects = Array.from(root.querySelectorAll("[data-filter-select]"));
        const items = Array.from(root.querySelectorAll("[data-filter-item]"));
        const countEl = root.querySelector("[data-filter-count]");
        const emptyRow = root.querySelector("[data-filter-empty]");

        function apply() {
            const q = norm(input ? input.value.trim() : "");
            let visible = 0;

            items.forEach((row) => {
                let ok = !q || norm(row.dataset.search).includes(q);
                if (ok) {
                    for (const sel of selects) {
                        const key = sel.dataset.filterSelect;
                        const val = sel.value;
                        if (!val) continue;
                        const rowVal = (row.dataset[key] || "").trim();
                        if (val === "__none__") {
                            if (rowVal) { ok = false; break; }
                        } else if (norm(rowVal) !== norm(val)) {
                            ok = false;
                            break;
                        }
                    }
                }
                row.hidden = !ok;
                if (ok) visible += 1;
            });

            if (countEl) {
                countEl.textContent = `Hiển thị ${visible}/${items.length}`;
            }
            if (emptyRow) {
                emptyRow.hidden = !(items.length > 0 && visible === 0);
            }
        }

        if (input) input.addEventListener("input", apply);
        selects.forEach((sel) => sel.addEventListener("change", apply));
        apply();
    });
});