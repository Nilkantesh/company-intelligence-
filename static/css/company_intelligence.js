
document.addEventListener("DOMContentLoaded", function () {
    const searchInput = document.getElementById("ciSearch");
    const categoryFilter = document.getElementById("ciCategory");
    const announcementCards = document.querySelectorAll(".ci-card");

    function filterAnnouncements() {
        const searchText = searchInput
            ? searchInput.value.toLowerCase()
            : "";

        const selectedCategory = categoryFilter
            ? categoryFilter.value.toLowerCase()
            : "";

        announcementCards.forEach(function (card) {
            const text = card.textContent.toLowerCase();
            const category = (
                card.dataset.category || ""
            ).toLowerCase();

            const matchesSearch = text.includes(searchText);
            const matchesCategory =
                !selectedCategory || category === selectedCategory;

            card.style.display =
                matchesSearch && matchesCategory ? "" : "none";
        });
    }

    if (searchInput) {
        searchInput.addEventListener("input", filterAnnouncements);
    }

    if (categoryFilter) {
        categoryFilter.addEventListener("change", filterAnnouncements);
    }
});

