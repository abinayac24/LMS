## Learning objectives

By the end of this lesson you will be able to:

- explain what classes and objects are,
- define a class with fields and methods,
- create objects and use references,
- explain `null` and the keyword `this`.

## Classes and objects

A **class** is a blueprint: it describes what data something has (**fields**) and what it can do (**methods**). An **object** is one real thing created from that blueprint. A `Student` class describes students in general; `Ana` and `Ravi` are two separate `Student` objects.

```java
public class Student {
    String name;
    int marks;

    void describe() {
        System.out.println(name + " scored " + marks);
    }
}
```

Fields hold the state of each object. Methods work with that state. This class has no `main`; it is a blueprint only.

## Creating and using objects

```java
public class School {
    public static void main(String[] args) {
        Student first = new Student();
        first.name = "Ana";
        first.marks = 82;

        Student second = new Student();
        second.name = "Ravi";
        second.marks = 75;

        first.describe();
        second.describe();
    }
}
```

Output:

```text
Ana scored 82
Ravi scored 75
```

`new Student()` creates an object. The dot (`first.name`) reaches into that object. Each object has its own copy of the fields, so changing `second` does not affect `first`.

## Objects live on the heap, variables hold references

![The variables on the stack hold references to Person objects on the heap](../../files/img/stack-heap.png)

A variable such as `first` does not contain the object. It holds a **reference** (an address) to an object on the heap. This has an important consequence: copying a variable copies the reference, not the object.

```java
Student a = new Student();
a.name = "Ana";
Student b = a;          // b refers to the SAME object
b.name = "Ravi";
System.out.println(a.name);
```

Output: `Ravi`

Both variables point at one object, so a change through `b` is visible through `a`.

## `null`

A reference that points to nothing holds `null`. Calling a method on `null` throws a `NullPointerException`.

```java
Student nobody = null;
System.out.println(nobody == null);
```

Output: `true`

Fields that are not assigned get default values: `0` for numbers, `false` for `boolean`, `null` for references such as `String`.

## Methods that use the object's data

```java
public class Account {
    double balance;

    void deposit(double amount) {
        balance = balance + amount;
    }

    double getBalance() {
        return balance;
    }
}
```

```java
Account account = new Account();
account.deposit(500);
account.deposit(250);
System.out.println(account.getBalance());
```

Output: `750.0`

## The keyword `this`

Inside a method, `this` means "the object this method was called on". It is needed when a parameter has the same name as a field.

```java
void setMarks(int marks) {
    this.marks = marks;     // the field on the left, the parameter on the right
}
```

## `toString`

Printing an object directly shows something like `Student@1b6d3586`, which is not useful. Define a `toString` method to control the text:

```java
@Override
public String toString() {
    return name + " (" + marks + ")";
}
```

After adding it to `Student`, `System.out.println(first)` prints `Ana (82)`.

## Key points

- A class is a blueprint with fields and methods; an object is an instance made with `new`.
- Variables hold references; copying a variable copies the reference.
- `this` refers to the current object; `null` means "no object".
