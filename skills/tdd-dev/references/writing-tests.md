---
title: tdd-dev — writing a test worth keeping
description: The three declarations, the oracle, doubles, inputs and determinism, the cases that invert the test, and the signs of a junk test. Read before writing a test body.
status: active
---

# Writing a test worth keeping

## Declare three lines before the body

```text
SEAM: <public command, endpoint, function or screen the caller uses>
BEHAVIOUR: <one result the caller observes>
ORACLE: <where the expected value comes from: contract, worked example, hand-computed literal>
```

If you cannot name the production bug that would turn it red, do not write it. If the behaviour
is reachable only past the public interface, the interface is the design problem: fix that.

## The oracle is independent

```python
def test_total():  # tautological: passes whatever total() does
    items = [{"price": 10}, {"price": 5}]
    assert total(items) == sum(i["price"] for i in items)

def test_total_sums_line_items():  # literal, computed by hand
    assert total([{"price": 10}, {"price": 5}]) == 15
```

- Lists, regexes and matchers: test the **misses**, inputs the list does not hold
  (`"blocks the release"` is P0 with no keyword). Testing only listed words proves the list.
- Take some cases from real data (past bugs, error logs, traces, the eval corpus); invented
  fixtures resemble the code because they were written after reading it.
- Configuration is not a unit: hand the unit its settings (`call_with_retry(fail, {"max_retries": 2})`
  attempts three times). Whether the shipped file is wired in is integration or `real-testing`.

## Doubles: external fakes only

Real code > fake > stub > mock. Double only what is external or slow (third-party APIs, payment,
email, clock, randomness). Never mock owned code, the ORM or the query builder: the SQL is the
behaviour, use a disposable real database. Assert what the real code produced, never that a mock
was called — unless the external recipient's arguments are the contract. A canned response carries
every field the real one does. Pass clients in (dependency injection), one function per external
operation.

## Shape, inputs, determinism

- Arrange, act, assert. One behaviour per test, asserted once across the suite.
  Name = subject, scenario, result: `checkout_with_empty_cart_is_refused`.
- Inputs: one per equivalence class; boundaries below, at and above each limit; tables of literals;
  a property test for round-trips and invariants.
- Time, seed and order are passed in at the seam. Patching a name inside the module couples the
  test to its imports: change the signature instead. No network, no `sleep(n)`: poll with a timeout.
- Errors: assert the type and the part of the message the caller relies on.
- UI: query by role, label and visible text, never test ids or CSS.
- A whole-flow regression is caught by an integration test or `real-testing`, not by more unit tests.

## Cases that invert the test

- **A guard's test is the bypass.** Send the cheapest input that slips past it (optional
  model-written fields, unexamined keys) and expect refusal. An authorization gate once needed four
  rounds because each test confirmed the guard instead of attacking it.
- **A recovery's test is the disaster**: interrupt mid-batch, observe lost or duplicated work.
- **New code**: create the final public skeleton first, so RED reaches the behavioural assertion
  instead of an ImportError.
- **Existing tests pin internals**: match their names and layout, not their defective assertions.

## Junk signs

The expected value is computed by a loop or helper · setup and assertion share the object · it can
fail only by crash or import error · it fails on every intentional change and never on a bug · it
greps source or asserts a symbol stays removed · it asserts a mock or a `*-mock` test id · a
production method is called only from tests · it reads the real clock or the network · it passes
alone and fails in the suite.
