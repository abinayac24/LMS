## Learning objectives

By the end of this lesson you will be able to:

- explain local, global and `static` variables and their lifetime,
- write a recursive function with a base case,
- compare recursion and loops,
- recognise the risk of stack overflow.

## Scope and lifetime

**Scope** is where a name can be used; **lifetime** is how long the storage exists.

| Kind | Declared | Scope | Lifetime |
|------|----------|-------|----------|
| Local (automatic) | inside a function or block | that block | until the block ends |
| Parameter | in the function header | the function | until the function returns |
| Global | outside every function | the rest of the file | the whole run |
| `static` local | inside a function with `static` | that function | the whole run |

Prefer local variables. Globals can be changed from anywhere, which makes programs hard to understand and to test.

## static local variables

A `static` local keeps its value between calls.

```c
#include <stdio.h>

int next_ticket(void) {
    static int last = 0;     // initialised once
    last++;
    return last;
}

int main(void) {
    int first = next_ticket();
    int second = next_ticket();
    int third = next_ticket();
    printf("%d %d %d\n", first, second, third);
    return 0;
}
```

```text
1 2 3
```

Each call is stored on its own line on purpose. The order in which the arguments of one `printf` are evaluated is unspecified, so `printf("%d %d", next_ticket(), next_ticket())` could print `2 1`.

## Recursion

A **recursive** function calls itself. It needs a **base case** that stops the recursion and a step that moves towards it.

```c
#include <stdio.h>

unsigned long long factorial(unsigned int n) {
    if (n <= 1) {
        return 1;                       // base case
    }
    return n * factorial(n - 1);        // smaller problem
}

int main(void) {
    printf("5! = %llu\n", factorial(5));
    printf("10! = %llu\n", factorial(10));
    return 0;
}
```

```text
5! = 120
10! = 3628800
```

Tracing `factorial(3)`: it waits for `factorial(2)`, which waits for `factorial(1)`, which returns 1; then 2 * 1 = 2, then 3 * 2 = 6.

Another classic is the greatest common divisor:

```c
#include <stdio.h>

int gcd(int a, int b) {
    if (b == 0) {
        return a;
    }
    return gcd(b, a % b);
}

int main(void) {
    printf("gcd(48, 18) = %d\n", gcd(48, 18));
    return 0;
}
```

```text
gcd(48, 18) = 6
```

## The cost of recursion

Every call uses a **stack frame** for its parameters and locals. A missing base case, or a very deep recursion, uses up the stack and the program crashes with a **stack overflow**. A loop does not have this limit. Use recursion when the problem is naturally recursive (trees, divide and conquer) and a loop when it is a simple repetition.

## Common mistakes

- **No base case**, or one that is never reached (for example `factorial(-1)` with a signed type).
- **Using a global to pass data** that a parameter could carry.
- **Assuming a local variable survives** after its function returns.
- **Returning the address of a local variable**, which dangles (module 12).

## Key points

- Locals live in their block; `static` locals live for the whole run.
- A recursive function needs a base case and progress towards it.
- Deep recursion can overflow the stack; loops cannot.
