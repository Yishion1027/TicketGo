document.querySelectorAll(".privacy-toggle").forEach((button) => {
    button.addEventListener("click", () => {
        const value = button.parentElement.querySelector(".private-value");
        const isVisible = value.dataset.visible === "true";
        if (isVisible) {
            const maskLength = Number(value.dataset.maskLength || 3);
            value.textContent = "*".repeat(maskLength);
            value.dataset.visible = "false";
            button.textContent = "◉";
        } else {
            value.textContent = value.dataset.privateValue || "-";
            value.dataset.visible = "true";
            button.textContent = "◎";
        }
    });
});
