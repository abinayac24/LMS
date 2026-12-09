## Learning objectives

By the end of this lesson you will be able to:

- create subclasses with `extends`,
- call superclass constructors and methods with `super`,
- override methods,
- explain and use polymorphism, `instanceof` and casting.

## Inheritance

**Inheritance** lets one class (the **subclass**) reuse and extend another (the **superclass**). Use it for an *is-a* relationship: a `Dog` *is an* `Animal`.

![A superclass Animal with three subclasses Dog, Cat and Bird](../../files/img/inheritance.png)

```java
public class Animal {
    protected String name;

    public Animal(String name) {
        this.name = name;
    }

    public String sound() {
        return "...";
    }

    public void introduce() {
        System.out.println(name + " says " + sound());
    }
}

public class Dog extends Animal {
    public Dog(String name) {
        super(name);                // call the superclass constructor first
    }

    @Override
    public String sound() {
        return "Woof";
    }
}

public class Cat extends Animal {
    public Cat(String name) {
        super(name);
    }

    @Override
    public String sound() {
        return "Meow";
    }
}
```

The subclass gets `name` and `introduce()` for free and replaces `sound()` with its own version. This replacement is called **overriding**. `@Override` is optional but makes the compiler check that you really override something.

`super(...)` calls the superclass constructor and must be the first statement. `super.method()` calls the superclass version of a method.

## Polymorphism

A variable of the superclass type can hold any subclass object. When you call an overridden method, Java runs the version belonging to the **actual object**, decided at run time.

```java
Animal[] pets = { new Dog("Rex"), new Cat("Tom"), new Animal("Thing") };
for (Animal pet : pets) {
    pet.introduce();
}
```

Output:

```text
Rex says Woof
Tom says Meow
Thing says ...
```

The loop code never mentions `Dog` or `Cat`. You can add a `Bird` class later and this loop works unchanged. That is the power of polymorphism: code written against the general type works with every specific type.

## Overriding versus overloading

- **Overriding**: a subclass redefines an inherited method with the *same* signature.
- **Overloading**: the same name with *different* parameters, in the same class.

## `instanceof` and casting

```java
Animal a = new Dog("Rex");
if (a instanceof Dog) {
    Dog d = (Dog) a;               // cast to reach Dog-only members
    System.out.println("It is a dog: " + d.sound());
}
```

Output: `It is a dog: Woof`

A wrong cast throws a `ClassCastException`, so test with `instanceof` first.

## `super.method()` and `toString`

```java
public class LoudDog extends Dog {
    public LoudDog(String name) {
        super(name);
    }

    @Override
    public String sound() {
        return super.sound().toUpperCase() + "!";
    }
}
```

`new LoudDog("Max").introduce()` prints `Max says WOOF!`.

## `final` and the `Object` class

- A `final` class cannot be extended; a `final` method cannot be overridden.
- Every class extends `Object` automatically, which is why every object has `toString()`, `equals()` and `hashCode()`.

## When not to use inheritance

Do not extend a class just to reuse a few methods. If the relationship is not truly *is-a*, hold the other object in a field instead ("has-a"). Deep inheritance trees quickly become hard to change.

## Key points

- `extends` creates a subclass; `super(...)` calls the parent constructor.
- Overriding replaces behaviour; the object's real type decides which method runs.
- Use `instanceof` before casting down.
