const eventList = document.getElementById("eventList");
const eventType = document.getElementById("eventType");
const keyword = document.getElementById("keyword");
const searchBtn = document.getElementById("searchBtn");

const typeLabels = {
    concert: "演唱会",
    drama: "话剧",
    music: "音乐会",
    sports: "体育赛事",
    other: "其他",
};

async function loadEvents() {
    const params = new URLSearchParams();
    if (eventType.value) params.set("type", eventType.value);
    if (keyword.value.trim()) params.set("keyword", keyword.value.trim());

    eventList.innerHTML = "";
    const data = await apiFetch(`/api/events?${params.toString()}`);
    if (!data.items.length) {
        eventList.innerHTML = '<div class="event-card">暂无匹配演出</div>';
        return;
    }

    eventList.innerHTML = data.items.map((event) => `
        <article class="event-card">
            <h2>${event.event_name}</h2>
            <div class="event-meta">
                <span>${typeLabels[event.event_type] || event.event_type}</span>
                <span>${event.venue.city} · ${event.venue.venue_name}</span>
                <span>${event.first_session_time || "待定"}</span>
                <span>起售价 ${formatMoney(event.min_price)}</span>
            </div>
            <div class="event-actions">
                <a class="button primary" href="/events/${event.event_id}">查看详情</a>
            </div>
        </article>
    `).join("");
}

searchBtn.addEventListener("click", () => loadEvents().catch((error) => showToast(error.message)));
keyword.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
        loadEvents().catch((error) => showToast(error.message));
    }
});
eventType.addEventListener("change", () => loadEvents().catch((error) => showToast(error.message)));

loadEvents().catch((error) => showToast(error.message));
