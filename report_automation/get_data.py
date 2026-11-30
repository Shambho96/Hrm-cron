from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple


def resolve_date_range(
    preset: str,
    custom_from: Optional[date] = None,
    custom_to: Optional[date] = None,
) -> Tuple[date, date]:
    """Resolve standard date presets into concrete start and end dates."""
    today = datetime.utcnow().date()
    p = (preset or "yesterday").lower()

    if p == "today":
        return today, today
    if p == "yesterday":
        y = today - timedelta(days=1)
        return y, y
    if p == "last_7_days":
        return today - timedelta(days=6), today
    if p == "last_14_days":
        return today - timedelta(days=13), today
    if p == "last_30_days":
        return today - timedelta(days=29), today
    if p in ("month_to_date", "this_month"):
        return today.replace(day=1), today
    if p == "last_month":
        first_this = today.replace(day=1)
        last_prev = first_this - timedelta(days=1)
        return last_prev.replace(day=1), last_prev
    if p == "custom" and custom_from and custom_to:
        return (custom_to, custom_from) if custom_from > custom_to else (custom_from, custom_to)
    return today - timedelta(days=29), today


def fetch_metrics_for_automation(
    cur,
    client_id: int,
    outlet_id: int,
    selected_metrics: List[str],
    date_range_preset: str,
    group_by: str = "daily",
) -> Dict[str, Any]:
    """
    Fetch outlet name, date window, and daily/grouped metric rows from HRM PostgreSQL.
    Matches the core metrics in HRM-backend/app/services/reporting_service.py.
    """
    start_d, end_d = resolve_date_range(date_range_preset)

    cur.execute(
        "SELECT name FROM outlets WHERE id = %s AND client_id = %s",
        (outlet_id, client_id),
    )
    outlet_row = cur.fetchone()
    outlet_name = outlet_row["name"] if outlet_row else f"Outlet #{outlet_id}"

    cur.execute(
        "SELECT COUNT(*) AS cnt FROM rooms WHERE outlet_id = %s AND is_active = true",
        (outlet_id,),
    )
    total_rooms = max(int((cur.fetchone() or {}).get("cnt") or 0), 1)

    # Folio revenue & tax aggregated per day
    cur.execute(
        """
        SELECT
            DATE(fli.posted_at) AS period,
            COALESCE(SUM(CASE WHEN UPPER(fli.charge_category) = 'ROOM_CHARGE' THEN fli.total_amount ELSE 0 END), 0) AS room_revenue,
            COALESCE(SUM(CASE WHEN UPPER(fli.charge_category) IN ('FOOD_BEVERAGE', 'FB', 'POS', 'RESTAURANT') THEN fli.total_amount ELSE 0 END), 0) AS fb_revenue,
            COALESCE(SUM(CASE WHEN UPPER(fli.charge_category) NOT IN ('ROOM_CHARGE', 'FOOD_BEVERAGE', 'FB', 'POS', 'RESTAURANT') THEN fli.total_amount ELSE 0 END), 0) AS other_revenue,
            COALESCE(SUM(fli.tax_amount), 0) AS tax_collected,
            COALESCE(SUM(fli.total_amount), 0) AS total_revenue
        FROM folio_line_items fli
        WHERE fli.client_id = %s
          AND fli.outlet_id = %s
          AND DATE(fli.posted_at) BETWEEN %s AND %s
        GROUP BY DATE(fli.posted_at)
        ORDER BY period ASC
        """,
        (client_id, outlet_id, start_d, end_d),
    )
    rev_by_day = {str(r["period"]): dict(r) for r in cur.fetchall()}

    # Payment methods aggregated per day
    cur.execute(
        """
        SELECT
            DATE(fp.payment_date) AS period,
            COALESCE(SUM(CASE WHEN UPPER(fp.payment_method) = 'CASH' THEN fp.amount ELSE 0 END), 0) AS cash_collected,
            COALESCE(SUM(CASE WHEN UPPER(fp.payment_method) = 'UPI' THEN fp.amount ELSE 0 END), 0) AS upi_collected,
            COALESCE(SUM(CASE WHEN UPPER(fp.payment_method) IN ('CARD', 'CREDIT_CARD', 'DEBIT_CARD') THEN fp.amount ELSE 0 END), 0) AS card_collected
        FROM folio_payments fp
        WHERE fp.client_id = %s
          AND fp.outlet_id = %s
          AND fp.status = 'SUCCESS'
          AND DATE(fp.payment_date) BETWEEN %s AND %s
        GROUP BY DATE(fp.payment_date)
        """,
        (client_id, outlet_id, start_d, end_d),
    )
    pay_by_day = {str(r["period"]): dict(r) for r in cur.fetchall()}

    # Arrivals, departures, active bookings per day
    cur.execute(
        """
        SELECT
            d::date AS period,
            COUNT(*) FILTER (WHERE r.check_in_date = d::date AND r.status IN ('RESERVED', 'CHECKED_IN', 'CHECKED_OUT')) AS arrivals_count,
            COUNT(*) FILTER (WHERE r.check_out_date = d::date AND r.status IN ('RESERVED', 'CHECKED_IN', 'CHECKED_OUT')) AS departures_count,
            COUNT(*) FILTER (WHERE r.check_in_date <= d::date AND r.check_out_date > d::date AND r.status IN ('RESERVED', 'CHECKED_IN', 'CHECKED_OUT')) AS active_bookings
        FROM generate_series(%s::date, %s::date, '1 day'::interval) d
        LEFT JOIN reservations r
          ON r.client_id = %s AND r.outlet_id = %s
        GROUP BY d::date
        ORDER BY d::date ASC
        """,
        (start_d, end_d, client_id, outlet_id),
    )
    ops_rows = cur.fetchall()

    rows: List[Dict[str, Any]] = []
    for ops in ops_rows:
        day_str = str(ops["period"])
        rev = rev_by_day.get(day_str, {})
        pay = pay_by_day.get(day_str, {})

        active = int(ops["active_bookings"] or 0)
        room_rev = float(rev.get("room_revenue") or 0)
        occ_pct = round((active / total_rooms) * 100.0, 2)
        adr = round(room_rev / active, 2) if active > 0 else 0.0
        revpar = round(room_rev / total_rooms, 2)

        full_row = {
            "period": day_str,
            "room_revenue": round(room_rev, 2),
            "fb_revenue": round(float(rev.get("fb_revenue") or 0), 2),
            "other_revenue": round(float(rev.get("other_revenue") or 0), 2),
            "tax_collected": round(float(rev.get("tax_collected") or 0), 2),
            "total_revenue": round(float(rev.get("total_revenue") or 0), 2),
            "occupancy_pct": occ_pct,
            "adr": adr,
            "revpar": revpar,
            "cash_collected": round(float(pay.get("cash_collected") or 0), 2),
            "upi_collected": round(float(pay.get("upi_collected") or 0), 2),
            "card_collected": round(float(pay.get("card_collected") or 0), 2),
            "arrivals_count": int(ops["arrivals_count"] or 0),
            "departures_count": int(ops["departures_count"] or 0),
            "active_bookings": active,
        }

        filtered = {"period": day_str}
        for m in selected_metrics:
            filtered[m] = full_row.get(m, 0)
        rows.append(filtered)

    return {
        "outlet_name": outlet_name,
        "date_from": start_d.isoformat(),
        "date_to": end_d.isoformat(),
        "group_by": group_by,
        "metrics": selected_metrics,
        "rows": rows,
    }
