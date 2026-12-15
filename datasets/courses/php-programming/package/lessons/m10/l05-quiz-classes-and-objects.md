## Learning objectives

- Check your understanding of classes, objects, constructors, visibility, static members and value objects.

Answer every question first, then compare with the answer key at the end.

## Questions

**Q1.** *(Multiple choice (one answer))* Which statement creates an object from the class `Invoice`?

- A. Invoice::create;
- B. $i = Invoice();
- C. $i = new Invoice();
- D. $i = clone Invoice;

**Q2.** *(Predict the output)* What does this program print?

```php
<?php
class Box { public int $n = 0; }
$a = new Box();
$b = $a;
$a->n++;
$b->n++;
echo $a->n;
```

**Q3.** *(True or false)* A `private` property of a class can be read by a subclass that extends it.

- True
- False

**Q4.** *(Multiple choice (several answers))* Which statements about `readonly` properties are true?

- A. They must declare a type
- B. They can be given a default value in the declaration
- C. Writing them a second time throws an Error
- D. They can only be private

**Q5.** *(Fill in the blank)* Complete the code so the static counter is incremented inside the constructor: `____::$count++;`

**Q6.** *(Find the bug)* This method should return the product name. What is wrong and how do you fix it?

```php
public function getName(): string
{
    return $this->$name;
}
```

**Q7.** *(Multiple choice (one answer))* What is the difference between `$a == $b` and `$a === $b` for two objects?

- A. There is none
- B. `==` compares property values, `===` checks that both are the same instance
- C. `===` compares property values, `==` checks identity
- D. Objects cannot be compared

**Q8.** *(Predict the output)* What does this print?

```php
<?php
class Address { public function __construct(public string $city) {} }
class Customer { public function __construct(public Address $address) {} }
$a = new Customer(new Address('Pune'));
$b = clone $a;
$b->address = new Address('Delhi');
echo $a->address->city;
```

**Q9.** *(Short answer)* What is a named constructor, and why would you write one?

**Q10.** *(True or false)* Inside a static method you can use `$this`.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** C ($i = new Invoice();)  
`new` followed by the class name (and constructor arguments) creates an instance.

**Q2.** 2  
`$b = $a` copies the object handle, so `$a` and `$b` are the same object and both increments apply to it.

**Q3.** False  
`private` restricts access to the declaring class only; use `protected` for subclass access.

**Q4.** A (They must declare a type), C (Writing them a second time throws an Error)  
A readonly property must be typed and is initialised once from inside the class. It cannot have a default value, and a second write throws an `Error`.

**Q5.** self  
Inside a class, `self::$count` reaches the class's own static property.

**Q6.** `$this->$name` uses the value of an undefined local variable `$name` as the property name. Write `return $this->name;` (no `$` after the arrow).  
After `->`, the property name is written without `$`; a `$` makes the name dynamic.

**Q7.** B (`==` compares property values, `===` checks that both are the same instance)  
`==` compares class and property values; `===` is true only for the same instance.

**Q8.** Pune  
`clone` is shallow, so right after cloning both customers share one `Address`. But the program does not change that shared object: it assigns a brand-new `Address` to the copy's property, so the original still points at Pune. Replacing a property is different from mutating a shared object (`$b->address->city = 'Delhi'` would have changed both).

**Q9.** A public static method that creates and returns an instance (e.g. `Money::fromCents(1999)` or `Temperature::fromFahrenheit(98.6)`).  
It gives object creation a descriptive name and lets one class be built from different input formats, while the real constructor can stay private and validate in one place.

**Q10.** False  
A static method is called on the class, not on an object, so there is no `$this`.
