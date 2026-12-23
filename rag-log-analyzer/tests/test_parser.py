from app.log_parser import parse_line, mask_pii


def test_normal_line():
    p = parse_line("2026-12-18 14:02:11,123 ERROR [payment] Gateway returned 502", 7)
    assert p == {"timestamp": "2026-12-18 14:02:11,123", "level": "ERROR", "service": "payment",
                 "message": "Gateway returned 502", "line_no": 7}


def test_stack_trace_line_keeps_text():
    p = parse_line("    at com.shop.cart.SessionCache.put(SessionCache.java:88)")
    assert p["timestamp"] is None and p["level"] is None
    assert p["message"].startswith("at com.shop.cart")


def test_missing_level():
    p = parse_line("2026-12-18 09:00:00 [auth] started")
    assert p["level"] is None and p["service"] == "auth" and p["message"] == "started"


def test_bad_timestamp_is_not_parsed():
    p = parse_line("18/12/2026 09:00 ERROR [auth] boom")
    assert p["timestamp"] is None and p["message"] == "18/12/2026 09:00 ERROR [auth] boom"


def test_empty_line():
    p = parse_line("")
    assert p["message"] == "" and p["level"] is None


def test_warning_is_normalised_to_warn():
    assert parse_line("2026-12-18 09:00:00 WARNING [cart] slow")["level"] == "WARN"


def test_mask_email_phone_card():
    text = "Login priya.k@example.com mobile 9876543210 card 4111 1111 1111 1111"
    masked = mask_pii(text)
    assert "example.com" not in masked and "9876543210" not in masked and "4111" not in masked
    assert masked.count("[EMAIL]") == 1 and masked.count("[PHONE]") == 1 and masked.count("[CARD]") == 1


def test_mask_keeps_normal_ids():
    text = "order_id=ORD-58321 amount=4999 INR user_id=1234"
    assert mask_pii(text) == text


def test_plain_replaces_typographic_characters():
    from app.log_parser import plain
    assert plain("orders\u2011db \u3010app.log:1-20\u3011") == "orders-db [app.log:1-20]"
