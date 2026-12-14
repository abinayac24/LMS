"""The fixed-name payment routes must be registered BEFORE `/payments/{order_id}`, or "recent" and
"open" would be read as an order id and answer 404 (a real bug once). Also pins that every route the
LMS calls exists on the console."""

from app.api.v1 import internal_institution

PREFIX = "/internal/institution/{organization_id}"


def _paths() -> list[tuple[str, frozenset[str]]]:
    return [
        (r.path, frozenset(r.methods or ()))
        for r in internal_institution.router.routes
        if hasattr(r, "path")
    ]


def test_fixed_payment_routes_come_before_the_order_id_route() -> None:
    order = [p for p, m in _paths() if "GET" in m]
    catch_all = order.index(PREFIX + "/payments/{order_id}")
    for fixed in ("/payments/open", "/payments/recent", "/payments/config"):
        assert PREFIX + fixed in order, fixed
        assert order.index(PREFIX + fixed) < catch_all, fixed


def test_every_route_the_lms_calls_exists() -> None:
    have = {(p, m) for p, ms in _paths() for m in ms}
    for path, method in (
        ("/payments/open", "GET"),
        ("/payments/recent", "GET"),
        ("/payments/{order_id}/timeline", "GET"),
        ("/payments/{order_id}/cancel", "POST"),
        ("/payments/{order_id}", "GET"),
        ("/payments/verify", "POST"),
        ("/purchases", "POST"),
        ("/purchases/summary", "POST"),
        ("/invoices/{invoice_id}/pay", "POST"),
    ):
        assert (PREFIX + path, method) in have, (method, path)
