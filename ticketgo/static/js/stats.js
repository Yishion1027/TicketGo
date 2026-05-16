const summaryCards = document.getElementById("summaryCards");
const trendChart = document.getElementById("trendChart");
const rankingChart = document.getElementById("rankingChart");
const heatmapChart = document.getElementById("heatmapChart");
const refreshStats = document.getElementById("refreshStats");
const startDateInput = document.getElementById("statsStartDate");
const endDateInput = document.getElementById("statsEndDate");
const last7Days = document.getElementById("last7Days");
const clearStatsFilter = document.getElementById("clearStatsFilter");
const statsFilterHint = document.getElementById("statsFilterHint");

function shortDate(value) {
    if (!value) return "";
    const dateText = String(value).slice(0, 10);
    return dateText.length === 10 ? dateText.slice(5) : dateText;
}

function buildStatsQuery() {
    const params = new URLSearchParams();
    if (startDateInput.value) params.set("start_date", startDateInput.value);
    if (endDateInput.value) params.set("end_date", endDateInput.value);
    return params.toString();
}

function updateFilterHint() {
    if (startDateInput.value || endDateInput.value) {
        statsFilterHint.textContent = `当前：${startDateInput.value || "最早"} 至 ${endDateInput.value || "今天"}`;
    } else {
        statsFilterHint.textContent = "当前：全部时间";
    }
}

function renderSummary(summary) {
    const cards = [
        ["销售总额", formatMoney(summary.total_sales)],
        ["支付订单", summary.paid_order_count || 0],
        ["售出票数", summary.ticket_count || 0],
        ["平均订单", formatMoney(summary.avg_order_amount)],
    ];
    summaryCards.innerHTML = cards.map(([label, value]) => `
        <article class="summary-card">
            <span>${label}</span>
            <strong>${value}</strong>
        </article>
    `).join("");
}

function renderTrend(rows) {
    if (!rows.length) {
        trendChart.innerHTML = '<div class="empty-state">暂无支付成功订单，趋势图会在产生销售后显示。</div>';
        return;
    }

    const width = 720;
    const height = 220;
    const padding = 28;
    const maxValue = Math.max(...rows.map((row) => Number(row.cumulative_sales || 0)), 1);
    const points = rows.map((row, index) => {
        const x = rows.length === 1
            ? width / 2
            : padding + (index * (width - padding * 2)) / (rows.length - 1);
        const y = height - padding - (Number(row.cumulative_sales || 0) / maxValue) * (height - padding * 2);
        return { x, y, row };
    });

    const polyline = points.map((point) => `${point.x},${point.y}`).join(" ");
    const circles = points.map((point) => `
        <circle cx="${point.x}" cy="${point.y}" r="4">
            <title>${shortDate(point.row.sale_date)} 累计 ${formatMoney(point.row.cumulative_sales)}</title>
        </circle>
    `).join("");
    const labels = points.map((point) => `
        <text x="${point.x}" y="${height - 6}" text-anchor="middle">${shortDate(point.row.sale_date)}</text>
    `).join("");

    trendChart.innerHTML = `
        <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="每日销售趋势">
            <line x1="${padding}" y1="${height - padding}" x2="${width - padding}" y2="${height - padding}" />
            <line x1="${padding}" y1="${padding}" x2="${padding}" y2="${height - padding}" />
            <polyline points="${polyline}" />
            ${circles}
            ${labels}
        </svg>
        <div class="trend-list">
            ${rows.map((row) => `
                <span>${shortDate(row.sale_date)}：${formatMoney(row.daily_sales)} / ${row.ticket_count}票</span>
            `).join("")}
        </div>
    `;
}

function renderRanking(rows) {
    if (!rows.length) {
        rankingChart.innerHTML = '<div class="empty-state">暂无演出数据。</div>';
        return;
    }

    const maxSales = Math.max(...rows.map((row) => Number(row.total_sales || 0)), 1);
    rankingChart.innerHTML = rows.map((row) => {
        const percent = Math.max((Number(row.total_sales || 0) / maxSales) * 100, row.total_sales > 0 ? 6 : 0);
        return `
            <div class="rank-row">
                <div class="rank-info">
                    <strong>${row.overall_rank}. ${row.event_name}</strong>
                    <span>${row.venue_name} · ${row.ticket_count}票 · ${formatMoney(row.total_sales)}</span>
                </div>
                <div class="rank-bar"><i style="width:${percent}%"></i></div>
            </div>
        `;
    }).join("");
}

function renderHeatmap(rows) {
    if (!rows.length) {
        heatmapChart.innerHTML = '<div class="empty-state">暂无座位数据。</div>';
        return;
    }

    heatmapChart.innerHTML = rows.map((row) => {
        const rate = Number(row.sell_rate || 0);
        const intensity = Math.min(rate / 100, 1);
        const background = `rgba(20, 102, 204, ${0.08 + intensity * 0.72})`;
        return `
            <div class="heat-cell" style="background:${background}">
                <strong>${row.zone_name}</strong>
                <span>${row.event_name}</span>
                <span>${String(row.session_time).slice(0, 16)}</span>
                <b>${rate.toFixed(1)}%</b>
                <small>${row.sold_seats}/${row.total_seats} 已售</small>
            </div>
        `;
    }).join("");
}

async function loadStats() {
    updateFilterHint();
    const query = buildStatsQuery();
    const suffix = query ? `?${query}` : "";
    const [sales, heatmap] = await Promise.all([
        apiFetch(`/api/admin/stats/sales${suffix}`),
        apiFetch(`/api/admin/stats/heatmap${suffix}`),
    ]);
    renderSummary(sales.summary);
    renderTrend(sales.daily_trend);
    renderRanking(sales.ranking);
    renderHeatmap(heatmap);
}

refreshStats.addEventListener("click", () => loadStats().catch((error) => showToast(error.message)));
last7Days.addEventListener("click", () => {
    const end = new Date();
    const start = new Date();
    start.setDate(end.getDate() - 6);
    startDateInput.value = start.toISOString().slice(0, 10);
    endDateInput.value = end.toISOString().slice(0, 10);
    loadStats().catch((error) => showToast(error.message));
});
clearStatsFilter.addEventListener("click", () => {
    startDateInput.value = "";
    endDateInput.value = "";
    loadStats().catch((error) => showToast(error.message));
});
loadStats().catch((error) => showToast(error.message));
