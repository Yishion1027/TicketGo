function showToast(message) {
    const toast = document.getElementById("toast");
    if (!toast) {
        alert(message);
        return;
    }
    toast.textContent = message;
    toast.hidden = false;
    window.clearTimeout(window.__toastTimer);
    window.__toastTimer = window.setTimeout(() => {
        toast.hidden = true;
    }, 3200);
}

function formatMoney(value) {
    return `¥${Number(value || 0).toFixed(2)}`;
}

async function apiFetch(url, options = {}) {
    const response = await fetch(url, {
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {}),
        },
        ...options,
    });
    const data = await response.json();
    if (!response.ok || data.status === "error") {
        throw new Error(data.message || "请求失败");
    }
    return data.data;
}
