# Components and Lombok

## Which annotation

All of these register a bean. The difference is what they tell the reader and the framework:

| Annotation | Use for | Extra effect |
|---|---|---|
| `@Component` | A technical helper that is none of the below | None |
| `@Service` | A use case and its transaction boundary | None; it states intent |
| `@Repository` | Data access you write yourself | Translates persistence exceptions. Spring Data interfaces don't need it |
| `@RestController` | HTTP endpoints | Return values become the response body |
| `@Configuration` with `@Bean` | Types you can't annotate, or that need construction logic | Calls between `@Bean` methods return the same bean; `proxyBeanMethods = false` turns that off |
| `@ConfigurationProperties` | Typed settings | Binding and validation |

- **Not everything is a bean.** Entities, records, value objects and pure calculations are created with `new`. Beans are for things with dependencies or a lifecycle.
- **Beans are singletons shared by all threads.** Keep no request state in fields. A prototype bean injected into a singleton is created only once; use `ObjectProvider` if you need a new one each time.
- **Several implementations of one interface:** inject `List<T>` or `Map<String, T>` to use all, or `@Qualifier` to choose one. `@Primary` sets a default.
- **A circular dependency is a design fault.** Move the shared part into a third class, or publish an event. Don't reach for `@Lazy`.
- **"Bean not found":** check that the class is below the application's package, that a profile or condition didn't exclude it, and that a test slice loads it. Starting with `--debug` prints the condition report.
- Libraries should offer auto-configuration with `@ConditionalOnMissingBean` rather than rely on component scanning.

## Lombok

Follow the project: if it uses Lombok, use it consistently; if not, don't introduce it without asking. For new data carriers prefer a `record`, which needs no annotation processor.

| Annotation | Advice |
|---|---|
| `@RequiredArgsConstructor` | Good on beans: constructor injection for `final` fields |
| `@Slf4j` | Good |
| `@Getter`, `@Setter` | Good. On entities put `@Setter` only on fields that may change |
| `@Builder` | Good for many optional fields. It ignores field initialisers unless they have `@Builder.Default` |
| `@Value` | Prefer a record |
| `@Data` | Avoid on entities, and usually elsewhere: it makes everything mutable |
| `@EqualsAndHashCode`, `@ToString` | Not on entities with default settings |
| `@SneakyThrows` | Avoid. It hides a checked exception from callers |

**JPA entities.** `@Data`, or the default `@ToString` and `@EqualsAndHashCode`, include relations. That triggers lazy loading, recurses endlessly on a two-way relation, and changes the hash code when an ID is assigned. Use this shape:

```java
@Entity
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class Invoice {
    @Id
    private UUID id;

    @Setter
    private String note;

    @ManyToOne(fetch = FetchType.LAZY)
    private Customer customer;

    public Invoice(UUID id, Customer customer) {
        this.id = id;
        this.customer = customer;
    }
}
```

**Injection details.** `@RequiredArgsConstructor` doesn't copy `@Qualifier` from the field to the constructor parameter by default, so the wrong bean may be injected or startup fails. Put this in `lombok.config` at the project root:

```
config.stopBubbling = true
lombok.addLombokGeneratedAnnotation = true
lombok.copyableAnnotations += org.springframework.beans.factory.annotation.Qualifier
```

The second line lets coverage tools skip generated code.

**Build.** From JDK 23 the compiler no longer runs annotation processors found only on the classpath, so declare Lombok as one. The symptom otherwise is "cannot find symbol" for every getter.

```xml
<plugin>
  <groupId>org.apache.maven.plugins</groupId>
  <artifactId>maven-compiler-plugin</artifactId>
  <configuration>
    <annotationProcessorPaths>
      <path>
        <groupId>org.projectlombok</groupId>
        <artifactId>lombok</artifactId>
        <version>${lombok.version}</version>
      </path>
    </annotationProcessorPaths>
  </configuration>
</plugin>
```

With MapStruct, list Lombok, `lombok-mapstruct-binding` and the MapStruct processor there. A new JDK release usually needs a new Lombok release, so upgrade Lombok first.
