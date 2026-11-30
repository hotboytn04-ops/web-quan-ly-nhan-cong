import csv
import io
import os
import sqlite3
from datetime import date
from typing import Any, Dict, List, Tuple
from flask import Flask, Response, jsonify, render_template, request

app = Flask(__name__)
DB_NAME = os.environ.get("DB_PATH", "workforcesite.db")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Khởi tạo các bảng CSDL và nạp dữ liệu mẫu công trường nếu chưa có."""
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            location TEXT,
            categories TEXT,
            planned_mandays REAL,
            status TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS teams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            leader TEXT,
            specialty TEXT,
            category TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS workers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            cccd TEXT,
            phone TEXT,
            team_id INTEGER,
            skill_level TEXT,
            daily_rate REAL,
            allowance REAL DEFAULT 0,
            safety_trained INTEGER DEFAULT 1,
            cert_expiry TEXT,
            ppe_status TEXT,
            FOREIGN KEY (team_id) REFERENCES teams(id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            work_date TEXT NOT NULL,
            worker_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            shift_name TEXT NOT NULL,
            man_day REAL NOT NULL,
            ot_hours REAL DEFAULT 0,
            ot_rate REAL DEFAULT 1.5,
            note TEXT,
            FOREIGN KEY (worker_id) REFERENCES workers(id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS work_norms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            task_code_name TEXT NOT NULL,
            unit TEXT,
            completed_volume REAL NOT NULL,
            norm_rate REAL NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS advances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            worker_id INTEGER NOT NULL,
            advance_date TEXT NOT NULL,
            amount REAL NOT NULL,
            reason TEXT,
            approved_by TEXT,
            FOREIGN KEY (worker_id) REFERENCES workers(id)
        )
    """)

    cur.execute("SELECT COUNT(*) FROM projects")
    if cur.fetchone()[0] == 0:
        cur.execute("""
            INSERT INTO projects VALUES
            ('CT-01', 'Tổ hợp Chung cư & TM Dịch Vọng', 'Cầu Giấy, Hà Nội', 'Phần Móng, Phần Thân Thô, Hoàn Thiện, Cơ Điện (MEP)', 4500, 'Đang thi công'),
            ('CT-02', 'Nhà xưởng KCN Quang Minh - GĐ2', 'Mê Linh, Hà Nội', 'Phần Móng, Kết cấu thép, Cơ Điện (MEP)', 2800, 'Đang thi công')
        """)

        teams_data = [
            ("Tổ Cốt thép & Bê tông số 1", "Nguyễn Văn Hùng", "Kết cấu bê tông cốt thép", "Phần Thân Thô"),
            ("Tổ Cốp pha & Giàn giáo", "Trần Minh Tuấn", "Lắp dựng ván khuôn", "Phần Thân Thô"),
            ("Tổ Xây trát & Ốp lát", "Lê Văn Sơn", "Hoàn thiện nề", "Hoàn Thiện"),
            ("Tổ Điện nước (MEP)", "Phạm Đức Thắng", "Thi công hệ thống M&E", "Cơ Điện (MEP)")
        ]
        cur.executemany(
            "INSERT INTO teams (name, leader, specialty, category) VALUES (?, ?, ?, ?)",
            teams_data
        )

        workers_data = [
            ("Nguyễn Văn Hùng", "001085001234", "0912345678", 1, "Tổ trưởng / Bậc 5/7", 550000, 300000, 1, "2027-06-30", "Đầy đủ"),
            ("Lê Hoàng Nam", "001092004567", "0987654321", 1, "Thợ sắt 4/7", 450000, 150000, 1, "2027-03-15", "Đầy đủ"),
            ("Trần Văn Bình", "034095008899", "0933445566", 1, "Thợ phụ", 350000, 0, 1, "2026-10-15", "Đầy đủ"),
            ("Trần Minh Tuấn", "036088002211", "0904112233", 2, "Tổ trưởng / Bậc 5/7", 540000, 300000, 1, "2027-08-20", "Đầy đủ"),
            ("Đỗ Quốc Khánh", "001098007744", "0977889900", 2, "Thợ cốp pha 3/7", 420000, 100000, 1, "2027-05-10", "Thiếu dây an toàn"),
            ("Lê Văn Sơn", "038087009911", "0966554433", 3, "Tổ trưởng / Bậc 5/7", 520000, 250000, 1, "2027-09-01", "Đầy đủ"),
            ("Vũ Đình Trọng", "030094003322", "0915667788", 3, "Thợ xây 4/7", 440000, 100000, 1, "2027-04-12", "Đầy đủ"),
            ("Phạm Đức Thắng", "001090006655", "0944332211", 4, "Tổ trưởng / Bậc 5/7", 560000, 300000, 1, "2027-11-30", "Đầy đủ")
        ]
        cur.executemany("""
            INSERT INTO workers (full_name, cccd, phone, team_id, skill_level, daily_rate, allowance, safety_trained, cert_expiry, ppe_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, workers_data)

        today_str = date.today().strftime("%Y-%m-%d")
        att_data = [
            (today_str, 1, "Phần Thân Thô", "Nguyên ngày", 1.0, 2.0, 1.5, "Đổ bê tông sàn tầng 5"),
            (today_str, 2, "Phần Thân Thô", "Nguyên ngày", 1.0, 2.0, 1.5, "Buộc thép dầm sàn tầng 5"),
            (today_str, 4, "Phần Thân Thô", "Nguyên ngày", 1.0, 0.0, 1.5, "Ghép cốp pha cột"),
            (today_str, 6, "Hoàn Thiện", "Nguyên ngày", 1.0, 1.5, 1.5, "Xây tường bao tầng 2"),
            (today_str, 7, "Hoàn Thiện", "Ca Sáng", 0.5, 0.0, 1.5, "Trát trong tầng 2"),
            (today_str, 8, "Cơ Điện (MEP)", "Nguyên ngày", 1.0, 0.0, 1.5, "Đi ống gen âm sàn")
        ]
        cur.executemany("""
            INSERT INTO attendance (work_date, worker_id, category, shift_name, man_day, ot_hours, ot_rate, note)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, att_data)

        norms_data = [
            ("Phần Thân Thô", "AF.12310 - Đổ bê tông dầm sàn", "m3", 12.0, 0.35),
            ("Hoàn Thiện", "AE.22110 - Xây tường gạch ống", "m3", 4.5, 0.50),
            ("Cơ Điện (MEP)", "BA.11200 - Lắp đặt ống luồn dây", "m", 40.0, 0.02)
        ]
        cur.executemany("""
            INSERT INTO work_norms (category, task_code_name, unit, completed_volume, norm_rate)
            VALUES (?, ?, ?, ?, ?)
        """, norms_data)

        adv_data = [
            (2, today_str, 500000, "Tạm ứng sinh hoạt giữa kỳ", "Chỉ huy trưởng"),
            (7, today_str, 300000, "Tạm ứng tiền ăn", "Kế toán công trường")
        ]
        cur.executemany("""
            INSERT INTO advances (worker_id, advance_date, amount, reason, approved_by)
            VALUES (?, ?, ?, ?, ?)
        """, adv_data)

    conn.commit()
    conn.close()


# Khởi tạo CSDL ngay khi module được import (phục vụ cả Gunicorn lẫn chạy trực tiếp)
init_db()


def check_worker_safety(worker_row: sqlite3.Row) -> Tuple[bool, str]:
    """Kiểm tra điều kiện an toàn lao động trước khi phân công/chấm công."""
    today = date.today().strftime("%Y-%m-%d")
    reasons: List[str] = []
    if not worker_row["safety_trained"]:
        reasons.append("Chưa huấn luyện ATLĐ")
    if worker_row["cert_expiry"] and worker_row["cert_expiry"] < today:
        reasons.append(f"Hết hạn CC ({worker_row['cert_expiry']})")
    if worker_row["ppe_status"] != "Đầy đủ":
        reasons.append(f"PPE: {worker_row['ppe_status']}")

    is_safe = len(reasons) == 0
    return is_safe, ", ".join(reasons) if reasons else "Đủ điều kiện"


def build_overview_payload() -> Dict[str, Any]:
    conn = get_db()
    cur = conn.cursor()

    projects = [dict(r) for r in cur.execute("SELECT * FROM projects").fetchall()]
    teams = [dict(r) for r in cur.execute("""
        SELECT t.*, COUNT(w.id) as worker_count
        FROM teams t LEFT JOIN workers w ON t.id = w.team_id
        GROUP BY t.id
    """).fetchall()]

    workers_raw = cur.execute("""
        SELECT w.*, t.name as team_name
        FROM workers w LEFT JOIN teams t ON w.team_id = t.id
    """).fetchall()

    workers: List[Dict[str, Any]] = []
    safety_alerts: List[Dict[str, Any]] = []
    for w in workers_raw:
        wd = dict(w)
        is_safe, safety_note = check_worker_safety(w)
        wd["is_safe"] = is_safe
        wd["safety_note"] = safety_note
        workers.append(wd)
        if not is_safe:
            safety_alerts.append(wd)

    attendance = [dict(r) for r in cur.execute("""
        SELECT a.*, w.full_name, t.name as team_name
        FROM attendance a
        JOIN workers w ON a.worker_id = w.id
        LEFT JOIN teams t ON w.team_id = t.id
        ORDER BY a.work_date DESC, a.id DESC
    """).fetchall()]

    norms_raw = cur.execute("SELECT * FROM work_norms").fetchall()
    norms: List[Dict[str, Any]] = []
    for n in norms_raw:
        nd = dict(n)
        planned_days = round(float(nd["completed_volume"]) * float(nd["norm_rate"]), 2)
        actual_row = cur.execute(
            "SELECT COALESCE(SUM(man_day), 0) as total FROM attendance WHERE category = ?",
            (nd["category"],)
        ).fetchone()
        actual_days = round(float(actual_row["total"]), 2)
        diff = round(actual_days - planned_days, 2)
        nd["planned_days"] = planned_days
        nd["actual_days"] = actual_days
        nd["diff"] = diff
        norms.append(nd)

    payroll: List[Dict[str, Any]] = []
    total_payroll_amount = 0
    for w in workers:
        rate = float(w["daily_rate"] or 0)
        att_stats = cur.execute("""
            SELECT
                COALESCE(SUM(man_day), 0) as total_days,
                COALESCE(SUM(man_day * ?), 0) as base_pay,
                COALESCE(SUM(ot_hours * (? / 8.0) * ot_rate), 0) as ot_pay
            FROM attendance WHERE worker_id = ?
        """, (rate, rate, w["id"])).fetchone()

        adv_stats = cur.execute(
            "SELECT COALESCE(SUM(amount), 0) as total_adv FROM advances WHERE worker_id = ?",
            (w["id"],)
        ).fetchone()

        total_days = float(att_stats["total_days"])
        base_pay = round(float(att_stats["base_pay"]))
        ot_pay = round(float(att_stats["ot_pay"]))
        allowance = round(float(w["allowance"] or 0)) if total_days > 0 else 0
        total_adv = round(float(adv_stats["total_adv"]))
        net_pay = base_pay + ot_pay + allowance - total_adv
        total_payroll_amount += max(net_pay, 0)

        payroll.append({
            "worker_id": w["id"],
            "full_name": w["full_name"],
            "team_name": w["team_name"],
            "daily_rate": rate,
            "total_days": total_days,
            "base_pay": base_pay,
            "ot_pay": ot_pay,
            "allowance": allowance,
            "total_adv": total_adv,
            "net_pay": net_pay
        })

    conn.close()
    return {
        "projects": projects,
        "teams": teams,
        "workers": workers,
        "safety_alerts": safety_alerts,
        "attendance": attendance,
        "norms": norms,
        "payroll": payroll,
        "kpis": {
            "total_workers": len(workers),
            "total_mandays": round(sum(float(a["man_day"]) for a in attendance), 2),
            "total_ot_hours": round(sum(float(a["ot_hours"]) for a in attendance), 1),
            "safety_alerts_count": len(safety_alerts),
            "total_payroll": total_payroll_amount
        }
    }


@app.route("/")
def index() -> str:
    return render_template("index.html")


@app.route("/api/overview", methods=["GET"])
def api_overview():
    return jsonify(build_overview_payload())


@app.route("/api/teams", methods=["POST"])
def add_team():
    data: Dict[str, Any] = request.get_json(force=True) or {}
    conn = get_db()
    conn.execute(
        "INSERT INTO teams (name, leader, specialty, category) VALUES (?, ?, ?, ?)",
        (data["name"], data["leader"], data["specialty"], data["category"])
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "ok", "message": "Đã thêm tổ đội mới"})


@app.route("/api/workers", methods=["POST"])
def add_worker():
    data: Dict[str, Any] = request.get_json(force=True) or {}
    conn = get_db()
    conn.execute("""
        INSERT INTO workers (full_name, cccd, phone, team_id, skill_level, daily_rate, allowance, safety_trained, cert_expiry, ppe_status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data["full_name"],
        data["cccd"],
        data.get("phone", "0900000000"),
        int(data["team_id"]),
        data["skill_level"],
        float(data["daily_rate"]),
        float(data.get("allowance", 0)),
        1 if data.get("safety_trained", True) else 0,
        data["cert_expiry"],
        data.get("ppe_status", "Đầy đủ")
    ))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok", "message": "Đã thêm hồ sơ nhân công"})


@app.route("/api/workers/<int:worker_id>/fix-safety", methods=["POST"])
def fix_worker_safety(worker_id: int):
    conn = get_db()
    conn.execute("""
        UPDATE workers
        SET safety_trained = 1, cert_expiry = '2027-12-31', ppe_status = 'Đầy đủ'
        WHERE id = ?
    """, (worker_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok", "message": "Đã gia hạn chứng chỉ ATLĐ & cấp đủ PPE"})


@app.route("/api/attendance", methods=["POST"])
def add_attendance():
    data: Dict[str, Any] = request.get_json(force=True) or {}
    conn = get_db()
    cur = conn.cursor()

    worker = cur.execute("SELECT * FROM workers WHERE id = ?", (data["worker_id"],)).fetchone()
    if not worker:
        conn.close()
        return jsonify({"status": "error", "message": "Không tìm thấy nhân công"}), 404

    is_safe, reason = check_worker_safety(worker)
    if not is_safe:
        conn.close()
        return jsonify({
            "status": "error",
            "message": f"TỪ CHỐI CHẤM CÔNG: {worker['full_name']} vi phạm ATLĐ ({reason}). Vui lòng khắc phục trước khi bố trí thi công!"
        }), 400

    existing = cur.execute("""
        SELECT COALESCE(SUM(man_day), 0) as day_sum, GROUP_CONCAT(shift_name) as shifts
        FROM attendance WHERE worker_id = ? AND work_date = ?
    """, (data["worker_id"], data["work_date"])).fetchone()

    new_manday = float(data["man_day"])
    if float(existing["day_sum"]) + new_manday > 1.0:
        conn.close()
        return jsonify({
            "status": "error",
            "message": f"CẢNH BÁO TRÙNG CA: {worker['full_name']} đã được chấm {existing['day_sum']} công ({existing['shifts']}) trong ngày {data['work_date']}!"
        }), 400

    cur.execute("""
        INSERT INTO attendance (work_date, worker_id, category, shift_name, man_day, ot_hours, ot_rate, note)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data["work_date"],
        data["worker_id"],
        data["category"],
        data["shift_name"],
        new_manday,
        float(data.get("ot_hours", 0)),
        float(data.get("ot_rate", 1.5)),
        data.get("note", "")
    ))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok", "message": "Lưu chấm công thành công"})


@app.route("/api/attendance/<int:att_id>", methods=["DELETE"])
def delete_attendance(att_id: int):
    conn = get_db()
    conn.execute("DELETE FROM attendance WHERE id = ?", (att_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})


@app.route("/api/norms", methods=["POST"])
def add_norm():
    data: Dict[str, Any] = request.get_json(force=True) or {}
    conn = get_db()
    conn.execute("""
        INSERT INTO work_norms (category, task_code_name, unit, completed_volume, norm_rate)
        VALUES (?, ?, ?, ?, ?)
    """, (
        data["category"],
        data["task_code_name"],
        data["unit"],
        float(data["completed_volume"]),
        float(data["norm_rate"])
    ))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok", "message": "Đã cập nhật khối lượng & định mức"})


@app.route("/api/advances", methods=["POST"])
def add_advance():
    data: Dict[str, Any] = request.get_json(force=True) or {}
    today_str = date.today().strftime("%Y-%m-%d")
    conn = get_db()
    conn.execute("""
        INSERT INTO advances (worker_id, advance_date, amount, reason, approved_by)
        VALUES (?, ?, ?, ?, ?)
    """, (
        data["worker_id"],
        today_str,
        float(data["amount"]),
        data["reason"],
        data.get("approved_by", "Kế toán công trường")
    ))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok", "message": "Đã duyệt chi khoản tạm ứng"})


@app.route("/api/export-payroll", methods=["GET"])
def export_payroll():
    overview_data = build_overview_payload()
    payroll = overview_data["payroll"]

    output = io.StringIO()
    output.write("\ufeff")
    writer = csv.writer(output)
    writer.writerow([
        "Họ và tên", "Tổ đội", "Đơn giá/ngày (VNĐ)", "Tổng công",
        "Tiền công thường", "Tiền tăng ca", "Phụ cấp", "Đã tạm ứng", "Thực lĩnh (VNĐ)"
    ])

    for p in payroll:
        writer.writerow([
            p["full_name"], p["team_name"], p["daily_rate"], p["total_days"],
            p["base_pay"], p["ot_pay"], p["allowance"], p["total_adv"], p["net_pay"]
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=BangLuong_WorkForceSite.csv"}
    )


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "true").lower() == "true"
    print("====================================================")
    print(f" WorkForceSite dang chay tai: http://127.0.0.1:{port}")
    print("====================================================")
    app.run(host="0.0.0.0", port=port, debug=debug_mode)