## Knowledge check

1. List the four main steps for solving a problem.
2. Why write an example by hand before coding?
3. What is an edge case? Give two examples.
4. In FizzBuzz, why must the "multiple of 15" check come first?
5. Why does a prime test only need to check divisors up to the square root?
6. What is an off-by-one error?
7. What is the simplest way to see what a program is really doing?

## Answer key

1. Understand, plan, code, test (then improve).
2. It clarifies the input and expected output and gives you a test to check against.
3. An unusual or extreme input, such as zero, an empty string, a single item or a negative number.
4. Otherwise a multiple of 15 would match the "multiple of 3" branch and never print FizzBuzz.
5. If a number has a divisor larger than its square root, it also has a matching smaller one, so checking the smaller range is enough.
6. A loop or index that is wrong by one, for example `<` where `<=` was needed.
7. Print intermediate values with `System.out.println`.
