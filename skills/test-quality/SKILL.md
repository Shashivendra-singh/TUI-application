---
name: test-quality
description: Enforces tests that actually prove something — not tests that pass by accident, test the wrong thing, or give false confidence. Use this skill on every test being written. Triggers on: writing any test function, any describe/it block, any pytest/jest/go test. A test that passes but doesn't catch bugs is worse than no test — it gives false confidence and prevents real tests from being written. This skill makes every test earn its place by actually verifying behavior.
---

# Test Quality

A passing test suite means nothing if the tests don't actually verify behavior. The most dangerous tests are the ones that always pass — they give false confidence while proving nothing.

Every test must be able to fail. If you can't imagine a code change that would make the test fail — the test is not testing anything.

---

## The four properties of a useful test

### Property 1: It tests behavior, not implementation

Tests verify what the code does — inputs and outputs. Not how it does it internally.

```python
# bad — tests implementation (internal method calls)
def test_create_user():
    with patch.object(UserService, '_hash_password') as mock_hash:
        with patch.object(db, 'add') as mock_add:
            service.create_user("test@example.com", "password123")
            mock_hash.assert_called_once()
            mock_add.assert_called_once()
# This test breaks every time you rename a private method,
# even when behavior is completely correct.

# good — tests behavior (what the user of the code cares about)
def test_create_user_stores_hashed_password():
    user = service.create_user("test@example.com", "password123")
    
    stored = db.query(User).filter(User.email == "test@example.com").first()
    assert stored is not None
    assert stored.password_hash != "password123"  # not stored plain
    assert verify_password("password123", stored.password_hash)  # hash is valid
```

### Property 2: It has one clear assertion per test

A test that checks 10 things fails for unclear reasons. A test that checks one thing fails with a precise signal.

```python
# bad — multiple concerns, unclear failure
def test_user_creation():
    user = create_user("test@example.com", "pass123")
    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.is_active == True
    assert user.created_at is not None
    assert user.tier == "free"
    assert len(db.query(User).all()) == 1

# good — focused tests, clear failure signal
def test_create_user_returns_user_with_correct_email():
    user = create_user("test@example.com", "pass123")
    assert user.email == "test@example.com"

def test_create_user_defaults_to_free_tier():
    user = create_user("test@example.com", "pass123")
    assert user.tier == "free"

def test_create_user_is_active_by_default():
    user = create_user("test@example.com", "pass123")
    assert user.is_active is True
```

One assertion per test is a target, not an absolute rule. Related assertions about the same outcome can coexist. Unrelated assertions should not.

### Property 3: It tests the failure cases, not just the happy path

The happy path test verifies the code works when everything is correct. That's the easy case. The valuable tests verify what happens when things go wrong.

For every function, write at minimum:
- Happy path (correct input → expected output)
- Primary failure (the most likely way this fails in production)
- Boundary case (empty input, zero, None, maximum value, minimum value)

```python
def test_process_payment_success():
    result = process_payment(amount=Decimal("50.00"), user_id=valid_user_id)
    assert result.status == "success"

def test_process_payment_insufficient_funds():
    result = process_payment(amount=Decimal("999999.00"), user_id=valid_user_id)
    assert result.status == "failed"
    assert result.error_code == "insufficient_funds"

def test_process_payment_zero_amount():
    with pytest.raises(ValidationError, match="amount must be positive"):
        process_payment(amount=Decimal("0.00"), user_id=valid_user_id)

def test_process_payment_invalid_user():
    with pytest.raises(NotFoundError):
        process_payment(amount=Decimal("10.00"), user_id=nonexistent_id)
```

### Property 4: It is independent — no shared state between tests

Tests that depend on execution order are fragile. A test that only passes when another test ran first is not a test — it's a dependency.

```python
# bad — test depends on state from previous test
class TestUserFlow:
    user_id = None
    
    def test_create_user(self):
        user = create_user("test@example.com")
        TestUserFlow.user_id = user.id  # storing state for next test
    
    def test_get_user(self):
        user = get_user(TestUserFlow.user_id)  # breaks if test_create_user didn't run first
        assert user.email == "test@example.com"

# good — each test sets up its own state
def test_get_user_returns_correct_email(db_session):
    user = create_user("test@example.com", db=db_session)  # creates its own user
    
    retrieved = get_user(user.id, db=db_session)
    assert retrieved.email == "test@example.com"
```

Use fixtures for setup. Every test gets a fresh state. Order never matters.

---

## Test naming — the failing test must explain itself

A test name should complete this sentence: "This test fails when..."

```python
# bad — tells you nothing when it fails
def test_user():
def test_payment_1():
def test_create():

# good — failure is self-explaining
def test_create_user_raises_error_when_email_already_exists():
def test_process_payment_returns_failed_status_when_card_declined():
def test_get_order_raises_404_when_order_belongs_to_different_user():
```

When a test fails at 2am in CI, the name tells the on-call developer exactly what broke without reading the test body.

---

## What to mock and what not to mock

**Mock:** external services (payment gateways, email services, third-party APIs), slow operations (file system, network calls in unit tests), non-deterministic values (timestamps, random IDs).

**Do NOT mock:** the code you're testing, the database in integration tests, business logic being exercised by the test.

```python
# bad — mocking the thing being tested
def test_calculate_discount():
    with patch('services.discount.calculate_discount') as mock:
        mock.return_value = Decimal("10.00")
        result = apply_discount(order, code="SAVE10")
        assert result.discount == Decimal("10.00")
# This test passes regardless of what calculate_discount actually does.

# good — test the real function
def test_calculate_10_percent_discount():
    order = Order(subtotal=Decimal("100.00"))
    result = apply_discount(order, code="SAVE10")
    assert result.discount == Decimal("10.00")
```

---

## The test that always passes — the most dangerous test

```python
# always passes — asserts nothing meaningful
def test_create_user():
    user = create_user("test@example.com", "pass123")
    assert user is not None  # what else would it return?

# always passes — catches the wrong exception
def test_invalid_email_raises_error():
    with pytest.raises(Exception):  # too broad — catches any exception including bugs
        create_user("not-an-email", "pass123")

# always passes — wrong assertion direction  
def test_payment_not_processed_twice():
    process_payment(order)
    process_payment(order)
    payments = get_payments_for_order(order.id)
    assert len(payments) >= 1  # always true — should assert == 1
```

Before writing any assertion, ask: **what code change would make this assertion fail?** If you can't answer, the assertion is wrong.

---

## The test quality checklist

```
[ ] Tests behavior, not internal implementation
[ ] Each test has a focused, clear assertion
[ ] Happy path tested
[ ] Primary failure mode tested  
[ ] Boundary case tested (None, empty, zero, max)
[ ] Test name explains what failure means
[ ] No shared state between tests
[ ] Mocks used for externals only, not for the code under test
[ ] Every assertion can actually fail — no always-true assertions
```
