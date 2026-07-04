document.addEventListener("DOMContentLoaded", () => {
    const mobileToggle = document.querySelector("[data-mobile-toggle]");
    const mobilePanel = document.querySelector("[data-mobile-panel]");
    const loader = document.querySelector("[data-loader]");
    const cartBadge = document.querySelector("[data-cart-count]");

    if (mobileToggle && mobilePanel) {
        mobileToggle.addEventListener("click", () => {
            mobilePanel.classList.toggle("open");
        });
    }

    const showLoader = () => loader && loader.classList.add("active");
    const hideLoader = () => loader && loader.classList.remove("active");

    const toast = (message, type = "info") => {
        const stack = document.querySelector("[data-message-stack]");
        if (!stack) return;
        const alert = document.createElement("div");
        alert.className = `alert alert-${type}`;
        alert.textContent = message;
        stack.appendChild(alert);
        setTimeout(() => alert.remove(), 2800);
    };

    document.querySelectorAll("form[data-add-to-cart]").forEach((form) => {
        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const action = form.getAttribute("action");
            const formData = new FormData(form);
            showLoader();
            try {
                const response = await fetch(action, {
                    method: "POST",
                    headers: {
                        "X-Requested-With": "XMLHttpRequest",
                        "X-CSRFToken": formData.get("csrfmiddlewaretoken"),
                    },
                    body: formData,
                });
                const payload = await response.json();
                if (cartBadge && payload.cart_count !== undefined) {
                    cartBadge.textContent = payload.cart_count;
                }
                toast(payload.message || "Added to cart.", "success");
            } catch (error) {
                toast("Unable to update cart.", "error");
            } finally {
                hideLoader();
            }
        });
    });

    document.querySelectorAll("[data-qty-minus]").forEach((button) => {
        button.addEventListener("click", () => {
            const target = document.querySelector(button.dataset.target);
            if (!target) return;
            target.value = Math.max(1, parseInt(target.value || "1", 10) - 1);
        });
    });

    document.querySelectorAll("[data-qty-plus]").forEach((button) => {
        button.addEventListener("click", () => {
            const target = document.querySelector(button.dataset.target);
            if (!target) return;
            target.value = parseInt(target.value || "1", 10) + 1;
        });
    });

    document.querySelectorAll("form[data-spinner]").forEach((form) => {
        form.addEventListener("submit", () => showLoader());
    });
});
