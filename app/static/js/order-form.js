document.addEventListener("DOMContentLoaded", () => {
    const items = document.querySelector("#banner-items");
    const template = document.querySelector("#banner-item-template");
    const addButton = document.querySelector("#add-banner-item");

    function renumberItems() {
        items.querySelectorAll(".banner-item").forEach((item, index) => {
            item.querySelector("[data-item-number]").textContent = index + 1;
            item.querySelectorAll("[data-field]").forEach((field) => {
                field.name = `items[${index}][${field.dataset.field}]`;
                field.id = `item-${index}-${field.dataset.field}`;
                const label = item.querySelector(`label[for^="item-"][for$="-${field.dataset.field}"]`);
                if (label) {
                    label.htmlFor = field.id;
                }
            });
        });
    }

    addButton.addEventListener("click", () => {
        const index = items.querySelectorAll(".banner-item").length;
        const markup = template.innerHTML.replace(/__index__/g, String(index));
        items.insertAdjacentHTML("beforeend", markup);
    });

    items.addEventListener("click", (event) => {
        if (event.target.matches(".remove-banner-item")) {
            event.target.closest(".banner-item").remove();
            renumberItems();
        }
    });
});
