## Learning objectives

By the end of this lesson you will be able to:

- write constructors and overload them,
- hide fields with `private` and expose them through getters and setters,
- validate data inside setters,
- use `static` members and constants.

## Constructors

A **constructor** runs when an object is created with `new`. It has the same name as the class and no return type. Use it to give a new object a valid starting state.

```java
public class Student {
    private String name;
    private int marks;

    public Student(String name, int marks) {
        this.name = name;
        this.marks = marks;
    }

    public void describe() {
        System.out.println(name + " scored " + marks);
    }

    public static void main(String[] args) {
        Student s = new Student("Ana", 82);
        s.describe();
    }
}
```

Output: `Ana scored 82`

If you write no constructor, Java supplies an empty **default constructor**. As soon as you write your own, the default one is no longer created.

## Overloaded constructors and `this(...)`

A class can have several constructors with different parameters. One constructor can call another with `this(...)` to avoid repeating code.

```java
public Student(String name) {
    this(name, 0);              // calls the two-argument constructor
}
```

`this(...)` must be the first statement in the constructor.

## Encapsulation

**Encapsulation** means keeping an object's data private and controlling access through methods. Mark fields `private` and provide public **getters** and **setters** where outside code really needs them.

```java
public class Account {
    private double balance;

    public double getBalance() {
        return balance;
    }

    public void deposit(double amount) {
        if (amount <= 0) {
            System.out.println("Deposit must be positive");
            return;
        }
        balance += amount;
    }

    public boolean withdraw(double amount) {
        if (amount <= 0 || amount > balance) {
            return false;
        }
        balance -= amount;
        return true;
    }
}
```

```java
Account a = new Account();
a.deposit(100);
System.out.println(a.withdraw(30));
System.out.println(a.withdraw(500));
System.out.println(a.getBalance());
```

Output:

```text
true
false
70.0
```

Because `balance` is private, no code outside the class can set it to a negative number. All changes pass through methods that enforce the rules. This is the main benefit: the class protects its own data.

## Access modifiers

| Modifier | Visible to |
|----------|------------|
| `private` | the same class only |
| (none) | classes in the same package |
| `protected` | same package and subclasses |
| `public` | everywhere |

A good default: fields `private`, methods `public` only when they are part of how others should use the class.

## `static` members

A `static` member belongs to the class, not to any single object. All objects share it.

```java
public class Counter {
    private static int created = 0;
    public static final int MAX = 100;     // a constant
    private final int id;

    public Counter() {
        created++;
        id = created;
    }

    public int getId() {
        return id;
    }

    public static int getCreated() {
        return created;
    }
}
```

```java
new Counter();
new Counter();
Counter third = new Counter();
System.out.println(third.getId());
System.out.println(Counter.getCreated());
```

Output:

```text
3
3
```

`final` means the value can be set once and never changed. Constants are written in `UPPER_CASE`. Call a static method through the class name: `Counter.getCreated()`.

## Key points

- Constructors set up new objects; use `this(...)` to share code between them.
- Keep fields `private` and validate changes in methods.
- `static` belongs to the class; `final` cannot be reassigned.
