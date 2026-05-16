const page = document.querySelector(".seat-page");
const sessionId = Number(page.dataset.sessionId);
const seatMap = document.getElementById("seatMap");
const selectedSeatsBox = document.getElementById("selectedSeats");
const totalAmount = document.getElementById("totalAmount");
const submitOrder = document.getElementById("submitOrder");
const selectedSeats = new Map();

function updateSelection() {
    const seats = Array.from(selectedSeats.values());
    if (!seats.length) {
        selectedSeatsBox.className = "selected-list empty";
        selectedSeatsBox.textContent = "尚未选择座位";
        totalAmount.textContent = formatMoney(0);
        return;
    }

    selectedSeatsBox.className = "selected-list";
    selectedSeatsBox.innerHTML = seats.map((seat) => `
        <div class="selected-item">
            <span>${seat.zone_name} · ${seat.seat_label}</span>
            <strong>${formatMoney(seat.price)}</strong>
        </div>
    `).join("");
    totalAmount.textContent = formatMoney(seats.reduce((sum, seat) => sum + seat.price, 0));
}

function renderSeats(data) {
    seatMap.innerHTML = data.zones.map((zone) => {
        const gridStyle = `grid-template-columns: repeat(${zone.col_count}, 34px);`;
        const buttons = zone.seats.map((seat) => `
            <button
                class="seat ${seat.status}"
                type="button"
                data-seat-id="${seat.seat_id}"
                data-label="${seat.seat_label}"
                data-zone="${zone.zone_name}"
                data-price="${seat.price}"
                ${seat.status === "available" ? "" : "disabled"}
                title="${zone.zone_name} ${seat.seat_label} ${formatMoney(seat.price)}"
            >${seat.seat_col}</button>
        `).join("");

        return `
            <section class="zone-block">
                <div class="zone-title">
                    <strong>${zone.zone_name}</strong>
                    <span>${formatMoney(zone.base_price)} · ${zone.row_count}排${zone.col_count}座</span>
                </div>
                <div class="seat-grid" style="${gridStyle}">${buttons}</div>
            </section>
        `;
    }).join("");

    seatMap.querySelectorAll(".seat.available").forEach((button) => {
        button.addEventListener("click", () => {
            const seatId = Number(button.dataset.seatId);
            if (selectedSeats.has(seatId)) {
                selectedSeats.delete(seatId);
                button.classList.remove("selected");
            } else {
                selectedSeats.set(seatId, {
                    seat_id: seatId,
                    seat_label: button.dataset.label,
                    zone_name: button.dataset.zone,
                    price: Number(button.dataset.price),
                });
                button.classList.add("selected");
            }
            updateSelection();
        });
    });
}

submitOrder.addEventListener("click", async () => {
    const seatIds = Array.from(selectedSeats.keys());
    if (!seatIds.length) {
        showToast("请先选择座位");
        return;
    }

    submitOrder.disabled = true;
    try {
        const order = await apiFetch("/api/orders", {
            method: "POST",
            body: JSON.stringify({
                session_id: sessionId,
                seat_ids: seatIds,
            }),
        });
        showToast(`下单成功：${order.order_no}`);
        window.location.href = "/orders";
    } catch (error) {
        showToast(error.message);
        submitOrder.disabled = false;
    }
});

apiFetch(`/api/sessions/${sessionId}/seats`)
    .then(renderSeats)
    .catch((error) => showToast(error.message));
