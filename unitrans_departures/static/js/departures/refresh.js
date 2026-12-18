// Replace departure information with updated content
function replaceBoard(html) {
    const $doc = $("<div>").append($.parseHTML(html));

    const $results = $doc.find("#results");
    const $status = $doc.find("#feed-status");

    if (!$results.length || !$status.length) {
        throw new Error("Missing board");
    }

    $("#results").replaceWith($results);
    $("#feed-status").replaceWith($status);
    $("#connection-error").prop("hidden", true);
}

// Display an error when departure information is unavailable
function showConnectionError() {
    $("#results").prop("hidden", true);
    $("#connection-error").prop("hidden", false);
    $("#feed-status").text("Route Departures Unavailable");
}

// Retrieve updated departure information
export async function refreshBoard() {
    try {
        const html = await $.ajax({
            url: location.href,
            method: "GET",
            dataType: "html",
            timeout: 25000,
        });

        replaceBoard(html);

    } catch (error) {
        showConnectionError();

        console.error("Departure board refresh failed", error);
    }
}