const orderList = document.getElementById("orderList");
const loadOrdersButton = document.getElementById("loadOrders");

const statusLabels = {
    pending: "待支付",
    paid: "已支付",
    cancelled: "已取消",
    refunded: "已退票",
};

function renderOrders(orders) {
    if (!orders.length) {
        orderList.innerHTML = '<article class="order-card">暂无订单</article>';
        return;
    }

    orderList.innerHTML = orders.map((order) => `
        <article class="order-card">
            <h2>${order.event.event_name}</h2>
            <div class="order-meta">
                <span>订单号：${order.order_no}</span>
                <span>场次：${order.event.session_time}</span>
                <span>座位：${order.items.map((item) => `${item.zone_name}${item.seat_label}`).join("、")}</span>
                <span>金额：${formatMoney(order.total_amount)}</span>
                <span>状态：<span class="status ${order.status}">${statusLabels[order.status] || order.status}</span></span>
            </div>
            <div class="order-actions">
                ${order.status === "pending" ? `<button class="primary pay-order" data-order-no="${order.order_no}" type="button">支付</button>` : ""}
                ${["pending", "paid"].includes(order.status) ? `<button class="cancel-order" data-order-no="${order.order_no}" type="button">取消</button>` : ""}
            </div>
        </article>
    `).join("");

    orderList.querySelectorAll(".pay-order").forEach((button) => {
        button.addEventListener("click", () => handlePay(button.dataset.orderNo));
    });
    orderList.querySelectorAll(".cancel-order").forEach((button) => {
        button.addEventListener("click", () => handleCancel(button.dataset.orderNo));
    });
}

async function loadOrders() {
    const orders = await apiFetch("/api/orders");
    renderOrders(orders);
}

async function handlePay(orderNo) {
    try {
        await apiFetch(`/api/orders/${orderNo}/pay`, { method: "POST" });
        showToast("支付成功");
        await loadOrders();
    } catch (error) {
        showToast(error.message);
    }
}

async function handleCancel(orderNo) {
    try {
        await apiFetch(`/api/orders/${orderNo}/cancel`, {
            method: "POST",
            body: JSON.stringify({ reason: "页面操作取消" }),
        });
        showToast("订单已取消");
        await loadOrders();
    } catch (error) {
        showToast(error.message);
    }
}

loadOrdersButton.addEventListener("click", () => loadOrders().catch((error) => showToast(error.message)));
loadOrders().catch((error) => showToast(error.message));
