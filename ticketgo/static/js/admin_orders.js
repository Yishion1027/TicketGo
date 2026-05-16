document.querySelectorAll(".admin-cancel").forEach((button) => {
    button.addEventListener("click", async () => {
        try {
            await apiFetch(`/api/orders/${button.dataset.orderNo}/cancel`, {
                method: "POST",
                body: JSON.stringify({ reason: "主办方后台处理" }),
            });
            showToast("已处理订单");
            window.location.reload();
        } catch (error) {
            showToast(error.message);
        }
    });
});
