const formatter = new Intl.DateTimeFormat("en-US", {
    timeZone: "America/Los_Angeles",
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
});

// Update an individual departure prediction
function updatePrediction($item, now) {
    const departure = $item.find("time").attr("datetime");
    const remaining = Date.parse(departure) - now.getTime();

    if (remaining < 0) {
        $item.remove();
        return;
    }

    const minutes = Math.floor(remaining / 60000);
    const text = minutes < 1 ? "Due" : `in ${minutes} min`;

    $item.find(".countdown").text(text);
}

// Update all departure countdowns
function updateCountdowns(now) {
    $(".times").each(function () {
        const $list = $(this);

        $list.children().each(function () {
            updatePrediction($(this), now);
        });

        if (!$list.children().length) {
            $list.replaceWith(
                '<span class="muted">No upcoming predictions</span>'
            );
        }
    });
}

// Initialize and maintain the dashboard clock
export function startClock() {
    const $clock = $("#board-clock");

    function tick() {
        const now = new Date();

        $clock.attr("datetime", now.toISOString())
            .text(formatter.format(now));

        updateCountdowns(now);

        setTimeout(tick, 1000 - (Date.now() % 1000));
    }

    tick();
}