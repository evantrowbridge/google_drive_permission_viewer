document.addEventListener("DOMContentLoaded", function () {
    const searchInput = document.getElementById("tableSearch");
    if (!searchInput) return;

    const table = document.getElementById("resultsTable");
    if (!table) return;

    const tbody = table.querySelector("tbody");
    const rows = tbody.querySelectorAll("tr");

    searchInput.addEventListener("input", function () {
        const query = this.value.toLowerCase();
        rows.forEach(function (row) {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(query) ? "" : "none";
        });
    });
});
