(() => {
    const clock = document.getElementById("board-clock");

    const formatter = new Intl.DateTimeFormat("en-US", {
        timeZone: "America/Los_Angeles", hour: "numeric", minute: "2-digit",
        hour12: true,
    });

    function tick() {
        const now = new Date();
        clock.dateTime = now.toISOString();
        clock.textContent = formatter.format(now);
        for (const list of document.querySelectorAll(".times")) {
            for (const item of Array.from(list.children)) {
                const delta = Date.parse(item.querySelector("time").dateTime) - now.getTime();
                if (delta < 0) {
                    item.remove();
                    continue;
                }
                const minutes = Math.floor(delta / 60000);
                const text = minutes < 1 ? "Due" : `in ${minutes} min`;
                const label = item.querySelector(".countdown");
                if (label.textContent !== text) label.textContent = text;
            }
            if (!list.children.length) {
                const empty = document.createElement("span");
                empty.className = "muted";
                empty.textContent = "No upcoming predictions";
                list.replaceWith(empty);
            }
        }
        setTimeout(tick, 1000 - (Date.now() % 1000));
    }
    tick();

    const dots = document.getElementById("page-dots");
    const counter = document.getElementById("page-count");
    let pages = [];
    let page = 0;

    function showPage() {
        for (const [i, rows] of pages.entries()) {
            rows.forEach(row => { row.hidden = i !== page; });
        }
        counter.textContent = pages.length ? `Page ${page + 1} of ${pages.length}` : "";
        dots.replaceChildren(...pages.map((_, i) => {
            const dot = document.createElement("span");
            dot.className = i === page ? "dot current" : "dot";
            return dot;
        }));
    }

    function fitPages() {
        const maxRoutesPerPage = 5;
        const body = document.querySelector("#results:not([hidden]) .departures tbody");
        pages = [];

        if (!body) {
            showPage();
            return;
        }

        // Make every row visible before measuring its height.
        const rows = Array.from(body.rows);
        rows.forEach(row => { row.hidden = false; });

        const footerHeight = document.querySelector(".board-footer").getBoundingClientRect().height;
        const availableHeight = window.innerHeight - body.getBoundingClientRect().top - footerHeight - 2;

        let currentPage = [];
        let usedHeight = 0;

        for (const row of rows) {
            const rowHeight = row.getBoundingClientRect().height;
            const pageIsFull = currentPage.length >= maxRoutesPerPage;
            const rowWouldOverflow = currentPage.length > 0 && usedHeight + rowHeight > availableHeight;

            if (pageIsFull || rowWouldOverflow) {
                pages.push(currentPage);
                currentPage = [];
                usedHeight = 0;
            }

            currentPage.push(row);
            usedHeight += rowHeight;
        }

        if (currentPage.length > 0) {
            pages.push(currentPage);
        }

        page = Math.min(page, Math.max(0, pages.length - 1));
        showPage();
    }

    fitPages();
    window.addEventListener("load", fitPages);
    window.addEventListener("resize", fitPages);

    setInterval(() => {
        if (pages.length > 1) {
            page = (page + 1) % pages.length;
            showPage();
        }
    }, 12000);

    const warning = document.getElementById("connection-error");
    async function refresh() {
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 25000);
        
        try {
            const response = await fetch(location.href, { cache: "no-store", signal: controller.signal });
            if (!response.ok) throw new Error("Board unavailable");
            
            const doc = new DOMParser().parseFromString(await response.text(), "text/html");
            const results = doc.getElementById("results");
            const status = doc.getElementById("feed-status");

            if (!results || !status) throw new Error("Missing board");
            
            document.getElementById("feed-status").replaceWith(status);
            document.getElementById("results").replaceWith(results);
            warning.hidden = true;
            
            fitPages();
        } catch {
            document.getElementById("results").hidden = true;
            warning.hidden = false;
            document.getElementById("feed-status").textContent = "Route Departures Unavailable";
            
            fitPages();
        } finally {
            clearTimeout(timeout);
            setTimeout(refresh, 30000);
        }
    }
    setTimeout(refresh, 30000);
})();
