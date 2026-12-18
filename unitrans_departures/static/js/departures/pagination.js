const MAX_ROUTES = 5;

let pages = [];
let page = 0;

// Group routes into pages based on available screen height
function buildPages($rows, availableHeight) {
    const groups = [];

    let rows = [];
    let usedHeight = 0;

    $rows.each(function () {
        const height = $(this).outerHeight();
        const tooTall = usedHeight + height > availableHeight;

        if (rows.length >= MAX_ROUTES || (rows.length && tooTall)) {
            groups.push(rows);
            rows = [];
            usedHeight = 0;
        }

        rows.push(this);
        usedHeight += height;
    });

    if (rows.length) {
        groups.push(rows);
    }

    return groups;
}

// Display the current page and update pagination indicators
function showPage() {
    const $dots = $("#page-dots").empty();
    const $counter = $("#page-count");

    pages.forEach((rows, index) => {
        const active = index === page;

        $(rows).prop("hidden", !active);

        $("<span>")
            .addClass("dot")
            .toggleClass("current", active)
            .appendTo($dots);
    });

    $counter.text(
        pages.length ? `Page ${page + 1} of ${pages.length}` : ""
    );
}

// Calculate how many routes fit on each page
export function fitPages() {
    const $body = $("#results:not([hidden]) .departures tbody").first();

    if (!$body.length) {
        pages = [];
        showPage();
        return;
    }

    const $rows = $body.children("tr").prop("hidden", false);

    const top = $body[0].getBoundingClientRect().top;
    const footerHeight = $(".board-footer").outerHeight() || 0;
    const availableHeight = window.innerHeight - top - footerHeight - 2;

    pages = buildPages($rows, availableHeight);

    page = Math.min(page, Math.max(0, pages.length - 1));

    showPage();
}

// Rotate through departure pages
export function rotatePage() {
    if (pages.length <= 1) {
        return;
    }

    page = (page + 1) % pages.length;

    showPage();
}