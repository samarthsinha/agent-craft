# Design and patterns

## Contents
- Before adding a pattern
- Creational patterns
- Structural patterns
- Behavioural patterns
- Worked example: a growing `switch`
- SOLID in Java
- Constants

## Before adding a pattern

Name the problem in one sentence first: "each new carrier means editing four methods". If you can't, leave the code simple. When reviewing or explaining, name the pattern so that others recognise it, but name classes after the domain: `ExpressShipping`, not `ShippingStrategyImpl`.

The tables cover the patterns that come up most in service code, with their modern form.

## Creational patterns

| Pattern | Problem it solves | In modern Java | Avoid when |
|---|---|---|---|
| Factory Method | The caller shouldn't know which type is created | A static method such as `Money.of(...)`, or a `switch` that returns a sealed type | A constructor is clear |
| Abstract Factory | Families of objects that must match | An interface with one implementation per family, chosen at startup | There is one family |
| Builder | Many optional parameters, or validation across fields | A static nested builder that ends in a validating constructor | A record with a few required fields |
| Singleton | Exactly one shared instance | A container-managed bean; without a container, a single-element `enum` | It hides mutable global state |
| Prototype | Copy a configured object | A copy constructor, or a record method such as `withStatus(...)` | Never through `clone()` |

## Structural patterns

| Pattern | Problem it solves | In modern Java | Avoid when |
|---|---|---|---|
| Adapter | A foreign API doesn't fit your model | A class that implements your interface and wraps the vendor's client | You control both sides |
| Decorator | Add behaviour without changing the class: caching, metrics, retry | A class that implements the same interface and delegates | The order of layers becomes hard to follow |
| Facade | A subsystem takes many steps to use | One class with a few task-level methods | It only forwards calls one to one |
| Proxy | Control access: lazy loading, transactions, security | Usually supplied by the framework. Remember that calls within the same class bypass it | A decorator says it more plainly |
| Composite | Treat one item and a tree of items alike | A sealed interface with a leaf record and a group record | The structure is never nested |
| Bridge | Two dimensions vary independently | Composition: one interface held by another type | Only one dimension varies |
| Flyweight | Very many equal small objects | Cached immutable values | You haven't measured memory |

## Behavioural patterns

| Pattern | Problem it solves | In modern Java | Avoid when |
|---|---|---|---|
| Strategy | Interchangeable algorithms | A functional interface or lambda; injected implementations when they have dependencies | There are two stable cases |
| Template Method | Same steps, one of which varies | Pass the varying step as a function instead of subclassing | Inheritance would exist only for reuse |
| Observer | Others react to a change | Application events in one process; a broker between services | The caller needs the result |
| Command | Queue, log, retry or undo an action | A record that describes the action, plus a handler | A method call is enough |
| State | Behaviour depends on a lifecycle | An `enum` with allowed transitions, or a sealed interface per state | A flag with two values |
| Chain of Responsibility | Several handlers in order, each may stop | A list of handlers in a loop; servlet filters are an example | Order has hidden effects |
| Visitor | New operations over a fixed set of types | An exhaustive `switch` over a sealed interface | The set of types is open |
| Iterator, Mediator, Memento, Interpreter | Traversal, coordination, snapshots, small languages | `Iterable` and streams; a coordinating service; an immutable record; a parser library | Rarely worth writing by hand |

## Worked example: a growing `switch`

The problem: shipping cost is decided by a `switch` on a string, repeated for price, delivery estimate and label, and each new method changes all three.

**A closed set that you own:** keep the `switch`, over a sealed interface or `enum` with no `default`. The compiler finds every place to update. This is the simplest answer when the cases hold no dependencies.

**An open set, or cases with their own dependencies:** use Strategy with a registry. Adding a method is then a new class and no edits:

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

A dependency injection container can supply the collection. **A Decorator** then adds a concern without touching any method:

```java
public record FreeAbove(ShippingMethod delegate, BigDecimal threshold) implements ShippingMethod {
    @Override
    public String code() {
        return delegate.code();
    }

    @Override
    public BigDecimal price(Parcel parcel) {
        return parcel.value().compareTo(threshold) >= 0 ? BigDecimal.ZERO : delegate.price(parcel);
    }
}
```

## SOLID in Java

- **Single responsibility.** A service that validates, calculates, persists and emails has four reasons to change. Move the calculation into the domain type or a plain class first; it is the part most worth testing alone.
- **Open-closed.** Choose which direction stays open. A sealed type makes new operations cheap and new cases deliberate. An interface does the opposite. Neither is open to both.
- **Liskov substitution.** An override must not demand more or promise less: no stricter validation, no new unchecked exceptions that callers can't expect, no `UnsupportedOperationException`. If `Square extends Rectangle` breaks `setWidth`, they shouldn't be related. Make classes `final` or `sealed` unless they are designed for extension.
- **Interface segregation.** Define the interface for its consumer. A report that only reads takes `OrderReader`, not the whole repository.
- **Dependency inversion.** The domain package owns the interface (`PaymentGateway`), and the infrastructure package implements it. Pass collaborators, including `Clock`, through the constructor. More than about six constructor parameters usually means that the class has several responsibilities.

If the package direction matters to the team, enforce it with ArchUnit rather than with reviews.

## Constants

- `private static final` next to its use is the default. Widen the visibility only when another class needs the same meaning.
- Group related values in the type they describe (`OrderLimits.MAX_LINES`), not in a project-wide `Constants` class, which couples everything. Don't put constants in an interface for classes to implement.
- Use an `enum` for a fixed set of related values, and a typed value such as `Duration.ofSeconds(30)` rather than `30`.
- Two equal values with different reasons to change stay separate:

```java
private static final int MAX_LOGIN_ATTEMPTS = 3;    // security policy
private static final int MAX_UPLOAD_RETRIES = 3;    // tuned to the network
```

- **The compiler copies constants into the classes that use them.** This applies to `static final` primitives and strings set from constant expressions. Changing a public one in a library has no effect on other modules until they are recompiled. Expose a method if the value may change.
