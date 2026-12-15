from solution import add_item, bulk_discount, invoice_total


def test_add_item_fresh_cart_each_time():
    assert add_item("a") == ["a"]
    assert add_item("b") == ["b"]


def test_add_item_uses_given_cart():
    cart = ["x"]
    assert add_item("y", cart) is cart and cart == ["x", "y"]


def test_total_no_discount():
    assert invoice_total([("pen", 2.50, 4), ("pad", 5.00, 1)]) == 16.2


def test_total_with_discount():
    assert invoice_total([("chair", 100.0, 2)], discount_percent=25) == 162.0


def test_total_custom_tax():
    assert invoice_total([("lamp", 40.0, 1)], discount_percent=10, tax_rate=0.2) == 43.2


def test_bulk_discount_boundaries():
    assert [bulk_discount(q) for q in (1, 9, 10, 11, 49, 50, 120)] == [0, 0, 10, 10, 10, 20, 20]
