import { startClock } from "./clock.js";
import { fitPages, rotatePage } from "./pagination.js";
import { refreshBoard } from "./refresh.js";

const PAGE_INTERVAL = 12000;
const REFRESH_INTERVAL = 30000;

async function refresh() {
    await refreshBoard();
    fitPages();

    setTimeout(refresh, REFRESH_INTERVAL);
}

$(function () {
    startClock();
    fitPages();

    $(window).on("load resize", fitPages);

    setInterval(rotatePage, PAGE_INTERVAL);
    setTimeout(refresh, REFRESH_INTERVAL);
});