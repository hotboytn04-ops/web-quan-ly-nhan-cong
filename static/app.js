let appData = null;

const tabTitles = {
    dashboard: "Tổng quan Điều hành & Thống kê Công trường",
    projects: "Quản lý Công trình & Tổ đội Thi công",
    workers: "Hồ sơ Nhân công & Kiểm soát An toàn Lao động",
    attendance: "Chấm công Hiện trường & Tăng ca",
    norms: "Đối chiếu Định mức & Năng suất Lao động",
    payroll: "Quản lý Tạm ứng & Tổng hợp Bảng lương"
};

const roleConfig = {
    cht: {
        label: "Chỉ huy trưởng",
        allowed: ["dashboard", "projects", "workers", "attendance", "norms", "payroll"]
    },
    gs: {
        label: "Kỹ sư giám sát",
        allowed: ["dashboard", "projects", "workers", "attendance", "norms"]
    },
    tt: {
        label: "Tổ trưởng",
        allowed: ["dashboard", "workers", "attendance"]
    },
    kt: {
        label: "Kế toán công trường",
        allowed: ["dashboard", "attendance", "payroll"]
    }
};

function formatMoney(num) {
    return Number(num || 0).toLocaleString("vi-VN") + " đ";
}

function showToast(msg, isError = false) {
    const box = document.getElementById("toastBox");
    if (!box) return;
    box.textContent = msg;
    box.className = `fixed bottom-5 right-5 z-50 max-w-md px-4 py-3 rounded-lg shadow-lg text-white text-sm font-medium ${
        isError ? "bg-red-600" : "bg-emerald-600"
    }`;
    box.classList.remove("hidden");
    setTimeout(() => box.classList.add("hidden"), 4500);
}

function toggleMobileMenu() {
    const menu = document.getElementById("mobileMenu");
    if (menu) menu.classList.toggle("hidden");
}

function switchTab(tabId) {
    document.querySelectorAll(".tab-content").forEach(el => el.classList.add("hidden"));
    const targetSection = document.getElementById("tab-" + tabId);
    if (targetSection) targetSection.classList.remove("hidden");

    document.querySelectorAll(".nav-btn").forEach(btn => {
        if (btn.dataset.tab === tabId) {
            btn.className = "nav-btn w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium bg-amber-500 text-slate-900";
        } else {
            btn.className = "nav-btn w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium text-slate-300 hover:bg-slate-800";
        }
    });

    const titleEl = document.getElementById("pageTitle");
    if (titleEl && tabTitles[tabId]) {
        titleEl.textContent = tabTitles[tabId];
    }

    applyRolePermissions();
}

function applyRolePermissions() {
    const selector = document.getElementById("roleSelector");
    if (!selector) return;

    const role = selector.value;
    const cfg = roleConfig[role] || roleConfig.cht;
    const badge = document.getElementById("roleBadge");
    if (badge) badge.textContent = cfg.label;

    document.querySelectorAll(".nav-btn").forEach(btn => {
        if (!cfg.allowed.includes(btn.dataset.tab)) {
            btn.classList.add("role-disabled");
        } else {
            btn.classList.remove("role-disabled");
        }
    });
}

async function loadOverview() {
    try {
        const res = await fetch("/api/overview");
        if (!res.ok) throw new Error("Không thể tải dữ liệu từ máy chủ");
        appData = await res.json();
        renderAll();
    } catch (err) {
        showToast(err.message, true);
    }
}

function renderAll() {
    if (!appData) return;

    // 1. Thẻ chỉ số tổng quan (KPIs)
    document.getElementById("kpiTotalWorkers").textContent = `${appData.kpis.total_workers} người`;
    document.getElementById("kpiTotalManDays").textContent = `${appData.kpis.total_mandays} công`;
    document.getElementById("kpiOvertimeHours").textContent = `Tổng tăng ca: ${appData.kpis.total_ot_hours} giờ`;
    document.getElementById("kpiSafetyAlerts").textContent = `${appData.kpis.safety_alerts_count} trường hợp`;
    document.getElementById("kpiTotalPayroll").textContent = formatMoney(appData.kpis.total_payroll);

    // Cảnh báo An toàn lao động trên Dashboard
    const safetyList = document.getElementById("dashboardSafetyList");
    if (appData.safety_alerts.length === 0) {
        safetyList.innerHTML = `
            <p class="text-sm text-emerald-600 bg-emerald-50 p-3 rounded-lg">
                Tất cả nhân công đều đủ điều kiện An toàn Lao động.
            </p>`;
    } else {
        safetyList.innerHTML = appData.safety_alerts.map(w => `
            <div class="p-3 bg-red-50 border border-red-200 rounded-lg flex justify-between items-center safety-pulse">
                <div>
                    <p class="font-semibold text-sm text-red-800">
                        ${w.full_name}
                        <span class="text-xs font-normal text-slate-600">(${w.team_name || "Chưa phân tổ"})</span>
                    </p>
                    <p class="text-xs text-red-600 mt-0.5">
                        <i class="fa-solid fa-circle-exclamation mr-1"></i>${w.safety_note}
                    </p>
                </div>
                <button onclick="fixSafety(${w.id})" class="px-2.5 py-1 bg-red-600 hover:bg-red-700 text-white text-xs rounded font-medium">
                    Khắc phục ngay
                </button>
            </div>
        `).join("");
    }

    // Cơ cấu quân số theo Tổ đội
    const teamStats = document.getElementById("dashboardTeamStats");
    teamStats.innerHTML = appData.teams.map(t => `
        <div class="p-3 bg-slate-50 border border-slate-200 rounded-lg flex justify-between items-center">
            <div>
                <p class="font-semibold text-sm text-slate-800">${t.name}</p>
                <p class="text-xs text-slate-500">Tổ trưởng: ${t.leader} • Hạng mục: ${t.category}</p>
            </div>
            <span class="px-2.5 py-1 bg-blue-100 text-blue-800 text-xs font-bold rounded-full">
                ${t.worker_count} nhân công
            </span>
        </div>
    `).join("");

    // 2. Bảng Công trình & Tổ đội
    document.getElementById("projectTableBody").innerHTML = appData.projects.map(p => `
        <tr>
            <td class="p-3 font-semibold text-blue-600">${p.id}</td>
            <td class="p-3 font-semibold">${p.name}</td>
            <td class="p-3 text-slate-600">${p.location}</td>
            <td class="p-3 text-xs">${p.categories}</td>
            <td class="p-3 font-medium">${p.planned_mandays} công</td>
            <td class="p-3">
                <span class="px-2 py-1 bg-emerald-100 text-emerald-700 rounded text-xs font-semibold">${p.status}</span>
            </td>
        </tr>
    `).join("");

    document.getElementById("teamTableBody").innerHTML = appData.teams.map(t => `
        <tr>
            <td class="p-3 font-semibold">${t.name}</td>
            <td class="p-3">${t.leader}</td>
            <td class="p-3 text-slate-600">${t.specialty}</td>
            <td class="p-3"><span class="px-2 py-0.5 bg-slate-200 rounded text-xs">${t.category}</span></td>
            <td class="p-3 font-bold text-blue-600">${t.worker_count} người</td>
        </tr>
    `).join("");

    // 3. Bảng Hồ sơ Nhân công & ATLĐ
    document.getElementById("workerTableBody").innerHTML = appData.workers.map(w => `
        <tr>
            <td class="p-3">
                <p class="font-semibold text-slate-800">${w.full_name}</p>
                <p class="text-xs text-slate-500">CCCD: ${w.cccd}</p>
            </td>
            <td class="p-3">
                <p class="text-slate-800">${w.team_name || "Chưa phân tổ"}</p>
                <p class="text-xs text-slate-500">${w.skill_level}</p>
            </td>
            <td class="p-3 font-medium">${formatMoney(w.daily_rate)}</td>
            <td class="p-3 text-xs">${w.cert_expiry}</td>
            <td class="p-3 text-xs">${w.ppe_status}</td>
            <td class="p-3">
                ${w.is_safe
                    ? `<span class="px-2 py-1 bg-emerald-100 text-emerald-700 rounded text-xs font-semibold">Đủ điều kiện</span>`
                    : `<span class="px-2 py-1 bg-red-100 text-red-700 rounded text-xs font-semibold">${w.safety_note}</span>`
                }
            </td>
            <td class="p-3 text-center">
                ${!w.is_safe
                    ? `<button onclick="fixSafety(${w.id})" class="px-2.5 py-1 bg-amber-500 hover:bg-amber-600 text-slate-900 text-xs font-semibold rounded">Cấp PPE / Gia hạn</button>`
                    : `<span class="text-xs text-slate-400">Hợp lệ</span>`
                }
            </td>
        </tr>
    `).join("");

    // Cập nhật danh sách chọn Tổ đội & Nhân công
    const teamOptions = appData.teams.map(t => `<option value="${t.id}">${t.name}</option>`).join("");
    document.getElementById("wTeam").innerHTML = teamOptions;

    const workerOptions = appData.workers.map(w =>
        `<option value="${w.id}">${w.full_name} (${w.team_name || "Chưa phân tổ"}) ${w.is_safe ? "" : "⚠️ Vi phạm ATLĐ"}</option>`
    ).join("");
    document.getElementById("attWorker").innerHTML = workerOptions;
    document.getElementById("advWorker").innerHTML = workerOptions;

    // 4. Bảng Chấm công
    document.getElementById("attendanceTableBody").innerHTML = appData.attendance.map(a => `
        <tr>
            <td class="p-3 text-slate-600">${a.work_date}</td>
            <td class="p-3 font-semibold">${a.full_name}</td>
            <td class="p-3 text-xs text-slate-500">${a.team_name || ""}</td>
            <td class="p-3"><span class="px-2 py-0.5 bg-blue-50 text-blue-700 rounded text-xs">${a.category}</span></td>
            <td class="p-3 text-xs">${a.shift_name}</td>
            <td class="p-3 font-bold text-emerald-600">${a.man_day}</td>
            <td class="p-3 text-xs">${a.ot_hours > 0 ? `${a.ot_hours}h (x${a.ot_rate})` : "-"}</td>
            <td class="p-3 text-center">
                <button onclick="deleteAttendance(${a.id})" class="text-red-500 hover:text-red-700" title="Xóa bản ghi">
                    <i class="fa-solid fa-trash"></i>
                </button>
            </td>
        </tr>
    `).join("");

    // 5. Bảng Đối chiếu Định mức
    document.getElementById("normTableBody").innerHTML = appData.norms.map(n => {
        const isOver = n.diff > 0;
        return `
            <tr>
                <td class="p-3 font-medium">${n.category}</td>
                <td class="p-3 text-slate-700">${n.task_code_name}</td>
                <td class="p-3">${n.completed_volume} ${n.unit}</td>
                <td class="p-3">${n.norm_rate} công/${n.unit}</td>
                <td class="p-3 font-bold text-blue-600">${n.planned_days} công</td>
                <td class="p-3 font-bold text-slate-800">${n.actual_days} công</td>
                <td class="p-3 font-bold ${isOver ? "text-red-600" : "text-emerald-600"}">
                    ${n.diff > 0 ? "+" + n.diff : n.diff} công
                </td>
                <td class="p-3">
                    ${isOver
                        ? `<span class="px-2 py-1 bg-red-100 text-red-700 rounded text-xs font-semibold">Vượt định mức</span>`
                        : `<span class="px-2 py-1 bg-emerald-100 text-emerald-700 rounded text-xs font-semibold">Đạt / Tiết kiệm</span>`
                    }
                </td>
            </tr>
        `;
    }).join("");

    // 6. Bảng Tạm ứng & Lương
    document.getElementById("payrollTableBody").innerHTML = appData.payroll.map(p => `
        <tr>
            <td class="p-3 font-semibold">${p.full_name}</td>
            <td class="p-3 text-xs text-slate-500">${p.team_name || ""}</td>
            <td class="p-3">${formatMoney(p.daily_rate)}</td>
            <td class="p-3 font-bold">${p.total_days}</td>
            <td class="p-3">${formatMoney(p.base_pay)}</td>
            <td class="p-3 text-blue-600">${formatMoney(p.ot_pay)}</td>
            <td class="p-3">${formatMoney(p.allowance)}</td>
            <td class="p-3 text-red-600">-${formatMoney(p.total_adv)}</td>
            <td class="p-3 font-bold text-emerald-700">${formatMoney(p.net_pay)}</td>
        </tr>
    `).join("");
}

// ================= CÁC HÀM GỬI DỮ LIỆU TỚI BACKEND FLASK =================
async function submitTeam(e) {
    e.preventDefault();
    const payload = {
        name: document.getElementById("teamName").value,
        leader: document.getElementById("teamLeader").value,
        specialty: document.getElementById("teamSpecialty").value,
        category: document.getElementById("teamCategory").value
    };
    const res = await fetch("/api/teams", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    showToast(data.message, !res.ok);
    if (res.ok) {
        e.target.reset();
        loadOverview();
    }
}

async function submitWorker(e) {
    e.preventDefault();
    const payload = {
        full_name: document.getElementById("wName").value,
        cccd: document.getElementById("wCccd").value,
        phone: "0900000000",
        team_id: document.getElementById("wTeam").value,
        skill_level: document.getElementById("wSkill").value,
        daily_rate: document.getElementById("wRate").value,
        allowance: 100000,
        safety_trained: true,
        cert_expiry: document.getElementById("wExpiry").value,
        ppe_status: "Đầy đủ"
    };
    const res = await fetch("/api/workers", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    showToast(data.message, !res.ok);
    if (res.ok) {
        e.target.reset();
        loadOverview();
    }
}

async function fixSafety(workerId) {
    const res = await fetch(`/api/workers/${workerId}/fix-safety`, { method: "POST" });
    const data = await res.json();
    showToast(data.message, !res.ok);
    if (res.ok) loadOverview();
}

async function submitAttendance(e) {
    e.preventDefault();
    const [manDay, shiftName] = document.getElementById("attShift").value.split("|");
    const payload = {
        work_date: document.getElementById("attDate").value,
        worker_id: document.getElementById("attWorker").value,
        category: document.getElementById("attCategory").value,
        shift_name: shiftName,
        man_day: manDay,
        ot_hours: document.getElementById("attOtHours").value,
        ot_rate: document.getElementById("attOtRate").value
    };
    const res = await fetch("/api/attendance", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    showToast(data.message, !res.ok);
    if (res.ok) loadOverview();
}

async function deleteAttendance(attId) {
    const res = await fetch(`/api/attendance/${attId}`, { method: "DELETE" });
    if (res.ok) {
        showToast("Đã xóa bản ghi chấm công");
        loadOverview();
    }
}

async function submitNorm(e) {
    e.preventDefault();
    const payload = {
        category: document.getElementById("normCategory").value,
        task_code_name: document.getElementById("normTaskName").value,
        unit: document.getElementById("normUnit").value,
        completed_volume: document.getElementById("normVolume").value,
        norm_rate: document.getElementById("normRate").value
    };
    const res = await fetch("/api/norms", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    showToast(data.message, !res.ok);
    if (res.ok) {
        e.target.reset();
        loadOverview();
    }
}

async function submitAdvance(e) {
    e.preventDefault();
    const payload = {
        worker_id: document.getElementById("advWorker").value,
        amount: document.getElementById("advAmount").value,
        reason: document.getElementById("advReason").value
    };
    const res = await fetch("/api/advances", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    showToast(data.message, !res.ok);
    if (res.ok) {
        e.target.reset();
        loadOverview();
    }
}

// Khởi tạo khi trang tải xong
document.addEventListener("DOMContentLoaded", () => {
    const dateInput = document.getElementById("attDate");
    if (dateInput) dateInput.valueAsDate = new Date();
    loadOverview();
});