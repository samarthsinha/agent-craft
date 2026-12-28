# Design and patterns

## Contents
- Before adding a pattern
- Which pattern, in modern form
- Worked example: a growing `switch`
- SOLID in Java
- Constants

## Before adding a pattern

Name the problem in one sentence first: "each new carrier means editing four methods". If you can't, leave the code simple. When you explain the change, **name the pattern and that problem**, but name classes after the domain: `ExpressShipping`, not `ShippingStrategyImpl`.

## Which pattern, in modern form

| Problem | Pattern | In modern Java | Leave it out when |
|---|---|---|---|
| The caller shouldn't know which type is created | Factory Method | A static `of(...)`, or a `switch` returning a sealed type | A constructor is clear |
| Many optional parameters | Builder | A nested builder ending in a validating constructor | A record with a few required fields |
| One shared instance | Singleton | A container-managed bean; otherwise a single-element `enum` | It hides mutable global state |
| A foreign API doesn't fit your model | Adapter | A class that implements your interface and wraps the client | You control both sides |
| Add caching, metrics or retry around a type | Decorator | Same interface, delegating | The order of layers becomes hard to follow |
| A subsystem takes many steps | Facade | A few task-level methods | It only forwards calls |
| Items and trees of items treated alike | Composite | A sealed interface with a leaf and a group record | Nothing is nested |
| Interchangeable algorithms | Strategy | A lambda; injected implementations when they have dependencies | There are two stable cases |
| Same steps, one varies | Template Method | Pass the varying step as a function | Inheritance would exist only for reuse |
| Others react to a change | Observer | Application events; a broker between services | The caller needs the result |
| Queue, log or undo an action | Command | A record describing the action, plus a handler | A method call is enough |
| Behaviour depends on a lifecycle | State | An `enum` with allowed transitions | A flag with two values |
| Handlers in order, each may stop | Chain of Responsibility | A list of handlers in a loop | Order has hidden effects |
| New operations over fixed types | Visitor | An exhaustive `switch` over a sealed interface | The set of types is open |

Framework proxies (transactions, caching, security) are bypassed by calls within the same class. The other Gang of Four patterns are rarely worth writing by hand.

## Worked example: a growing `switch`

Shipping cost is decided by a `switch` on a string, repeated for price, delivery estimate and label.

**A closed set that you own:** keep one `switch` over a sealed interface or `enum`, with no `default`. This is the simplest answer when the cases hold no dependencies.

**An open set, or cases with their own dependencies:** Strategy with a registry. A new method is then a new class and no edits:

```java
public interface ShippingMethod {
    String code();
    BigDecimal price(Parcel parcel);
}

public final class ShippingCalculator {
    private final Map<String, ShippingMethod> methods;

    public ShippingCalculator(Collection<ShippingMethod> available) {
        // toMap throws on a duplicate code, so a clash fails at startup
        this.methods = available.stream()
            .collect(Collectors.toUnmodifiableMap(ShippingMethod::code, Function.identity()));
    }

    public BigDecimal price(String code, Parcel parcel) {
        ShippingMethod method = methods.get(code);
        if (method == null) {
            throw new UnknownShippingMethodException(code);
        }
        return method.price(parcel);
    }
}
```

## SOLID in Java

- **Single responsibility.** Move calculation out of a service that also persists and sends email. It is the part most worth testing alone.
- **Open-closed.** Choose which direction stays open. A sealed type makes new operations cheap; an interface makes new cases cheap. Neither gives both.
- **Liskov substitution.** An override must not demand more or promise less. `UnsupportedOperationException` is the usual sign.
- **Interface segregation.** Define the interface for its consumer: a report takes `OrderReader`, not the whole repository.
- **Dependency inversion.** The domain package owns the interface, and the infrastructure package implements it. This is for real boundaries, not for every class.

## Constants

- `private static final` next to its use is the default. Group shared values in the type they describe (`OrderLimits.MAX_LINES`), not in a project-wide `Constants` class.
- Prefer an `enum` for a fixed set, and `Duration.ofSeconds(30)` to `30`.
- Two equal values with different reasons to change stay separate:

```java
private static final int MAX_LOGIN_ATTEMPTS = 3;    // security policy
private static final int MAX_UPLOAD_RETRIES = 3;    // tuned to the network
```

- **The compiler copies `static final` primitives and strings into the classes that use them.** Changing a public one in a library has no effect on other modules until they are recompiled.
