## Exercises

### Exercise 1: abstract vehicle
Create an abstract class `Vehicle` with an abstract method `int wheels()` and a method `describe()` that prints `This vehicle has N wheels`. Add `Car` (4) and `Bike` (2).

### Exercise 2: an interface
Create an interface `Discountable` with `double discountedPrice()`. Implement it in `Book` (price 200, 10 percent off, written with integers or as `180.0`).

### Exercise 3: sorting
Sort an array of strings by length using `Comparator`. Words: `"pear"`, `"fig"`, `"banana"`.

## Worked solutions

**Exercise 1.**

```java
public abstract class Vehicle {
    public abstract int wheels();

    public void describe() {
        System.out.println("This vehicle has " + wheels() + " wheels");
    }
}

public class Car extends Vehicle {
    public int wheels() { return 4; }
}

public class Bike extends Vehicle {
    public int wheels() { return 2; }
}
```

`new Car().describe()` prints `This vehicle has 4 wheels`; `new Bike().describe()` prints `This vehicle has 2 wheels`.

**Exercise 2.**

```java
public interface Discountable {
    double discountedPrice();
}

public class Book implements Discountable {
    private double price = 200;

    public double discountedPrice() {
        return price - price / 10;
    }
}
```

`new Book().discountedPrice()` returns `180.0`.

**Exercise 3.**

```java
import java.util.Arrays;
import java.util.Comparator;

public class SortByLength {
    public static void main(String[] args) {
        String[] words = {"pear", "fig", "banana"};
        Arrays.sort(words, Comparator.comparingInt(String::length));
        System.out.println(Arrays.toString(words));
    }
}
```

Output: `[fig, pear, banana]`

`Comparator.comparingInt(String::length)` builds a comparator that orders strings by their length. The `String::length` form is a method reference, a compact way to name an existing method.
