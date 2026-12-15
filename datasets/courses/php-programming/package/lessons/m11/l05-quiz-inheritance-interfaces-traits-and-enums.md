## Learning objectives

- Check your understanding of object-oriented design features in PHP 8.
- Justify which construct to choose for a given design problem.

## Questions

**Q1.** *(Multiple choice (one answer))* How many parent classes can a PHP class extend?

- A. One
- B. Two
- C. Any number
- D. None

**Q2.** *(True or false)* An abstract class can be instantiated if all its methods have bodies.

- True
- False

**Q3.** *(Multiple choice (one answer))* Which construct is best for a contract that two unrelated classes must fulfil?

- A. Abstract class
- B. Interface
- C. Trait
- D. Final class

**Q4.** *(Predict the output)* What does this print?

```php
enum E: int { case A = 1; case B = 2; }
echo match (E::from(2)) { E::A => 'A', E::B => 'B' };
```

**Q5.** *(Multiple choice (several answers))* Which statements about traits are true?

- A. They can be combined in one class
- B. They can be instantiated with new
- C. Name conflicts are resolved with insteadof
- D. They can be used with instanceof

**Q6.** *(Fill in the blank)* To convert user input to an enum without exceptions use `Status::___($input)`.

**Q7.** *(Find the bug)* This code fails with an error. Why?

```php
final class P { public function __construct(public readonly int $x) {} }
$p = new P(1);
$p->x = 2;
```

**Q8.** *(Short answer)* What is the benefit of type-hinting an interface instead of a concrete class?

**Q9.** *(True or false)* A `final` method can be overridden by a subclass.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** A (One)  
PHP has single inheritance; interfaces and traits provide the flexibility around it.

**Q2.** False  
A class declared `abstract` can never be instantiated, regardless of its methods.

**Q3.** B (Interface)  
An interface describes the contract without forcing a common parent.

**Q4.** B  
`match` compares strictly and returns the matching arm's value.

**Q5.** A (They can be combined in one class), C (Name conflicts are resolved with insteadof)  
A trait's methods are copied into the using class and conflicts are resolved with `insteadof`/`as`. A trait cannot be instantiated and is not a type for `instanceof`.

**Q6.** tryFrom  
`tryFrom` returns `null` for an unknown value; `from` throws a `ValueError`.

**Q7.** A `readonly` property cannot be modified after it has been initialised.  
Create a new object with the new value instead.

**Q8.** Callers can pass any implementation, which allows replacing and testing the dependency.  
The code depends on the contract, not on one implementation.

**Q9.** False  
`final` forbids overriding (and on a class forbids extending).
