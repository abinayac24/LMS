## Learning objectives

By the end of this lesson you will be able to:

- break a problem into small steps before writing code,
- apply a repeatable method: understand, plan, code, test,
- solve six classic beginner problems with the tools from modules 1 to 15.

## A method for solving problems

Programmers rarely write the answer straight away. They follow steps:

1. **Understand.** Restate the problem in your own words. What is the input? What is the output? Write one or two examples by hand.
2. **Plan.** Write the steps in plain language (pseudocode) or as comments. Decide which loop, condition or collection you need.
3. **Code.** Turn the plan into a small method. Keep each method to one job.
4. **Test.** Run the examples. Then try the edge cases: zero, one item, an empty string, a negative number.
5. **Improve.** Remove repetition and give things clear names.

If you are stuck, make the problem smaller. Solve it for one item, then for many.

## Problem 1: FizzBuzz

*Print the numbers from 1 to 15. For multiples of 3 print `Fizz`, for multiples of 5 print `Buzz`, and for multiples of both print `FizzBuzz`.*

Plan: loop from 1 to 15; test the "both" case first because it also matches the other two.

```java
public class FizzBuzz {
    public static void main(String[] args) {
        for (int i = 1; i <= 15; i++) {
            if (i % 15 == 0) {
                System.out.println("FizzBuzz");
            } else if (i % 3 == 0) {
                System.out.println("Fizz");
            } else if (i % 5 == 0) {
                System.out.println("Buzz");
            } else {
                System.out.println(i);
            }
        }
    }
}
```

Output (one value per line):

```text
1
2
Fizz
4
Buzz
Fizz
7
8
Fizz
Buzz
11
Fizz
13
14
FizzBuzz
```

## Problem 2: palindrome

*Check whether a word reads the same forwards and backwards, ignoring upper and lower case.*

Plan: lower-case the word, compare characters from both ends moving inwards.

```java
public class PalindromeCheck {
    static boolean isPalindrome(String text) {
        String s = text.toLowerCase();
        int left = 0;
        int right = s.length() - 1;
        while (left < right) {
            if (s.charAt(left) != s.charAt(right)) {
                return false;
            }
            left++;
            right--;
        }
        return true;
    }

    public static void main(String[] args) {
        System.out.println(isPalindrome("Level"));
        System.out.println(isPalindrome("Java"));
        System.out.println(isPalindrome("a"));
    }
}
```

Output:

```text
true
false
true
```

Edge cases: a single letter (and an empty string) is a palindrome; the loop simply does not run.

## Problem 3: prime numbers

*Print all prime numbers up to 20.*

Plan: a number is prime if it is at least 2 and has no divisor from 2 up to its square root. Write a helper method and call it in a loop.

```java
public class Primes {
    static boolean isPrime(int n) {
        if (n < 2) {
            return false;
        }
        for (int i = 2; i * i <= n; i++) {
            if (n % i == 0) {
                return false;
            }
        }
        return true;
    }

    public static void main(String[] args) {
        StringBuilder sb = new StringBuilder();
        for (int n = 1; n <= 20; n++) {
            if (isPrime(n)) {
                sb.append(n).append(' ');
            }
        }
        System.out.println(sb.toString().trim());
    }
}
```

Output: `2 3 5 7 11 13 17 19`

## Problem 4: reverse the words

*Reverse the order of the words in a sentence.*

Plan: split on spaces, walk the array from the end, join with spaces.

```java
public class ReverseWords {
    static String reverseWords(String sentence) {
        String[] words = sentence.trim().split(" ");
        StringBuilder sb = new StringBuilder();
        for (int i = words.length - 1; i >= 0; i--) {
            sb.append(words[i]);
            if (i > 0) {
                sb.append(' ');
            }
        }
        return sb.toString();
    }

    public static void main(String[] args) {
        System.out.println(reverseWords("java is fun"));
    }
}
```

Output: `fun is java`

## Problem 5: sum of digits

*Add the digits of a positive whole number.*

Plan: the last digit is `n % 10`; remove it with `n / 10`; repeat until `n` is 0.

```java
public class DigitSum {
    static int digitSum(int n) {
        int sum = 0;
        while (n > 0) {
            sum += n % 10;
            n /= 10;
        }
        return sum;
    }

    public static void main(String[] args) {
        System.out.println(digitSum(2749));
    }
}
```

Output: `22`

## Problem 6: character frequency

*Count how many times each letter appears in a word.*

Plan: use a map from character to count; a `TreeMap` prints the keys in order.

```java
import java.util.Map;
import java.util.TreeMap;

public class Frequency {
    public static void main(String[] args) {
        String word = "banana";
        Map<Character, Integer> count = new TreeMap<>();
        for (char c : word.toCharArray()) {
            count.put(c, count.getOrDefault(c, 0) + 1);
        }
        System.out.println(count);
    }
}
```

Output: `{a=3, b=1, n=2}`

## Debugging tips

- Print intermediate values with `System.out.println` to see what the program really does.
- Read the compiler message and fix the **first** error; later ones are often side effects.
- Check loop bounds: `<` versus `<=` is the most common off-by-one mistake.
- Test small inputs by hand and compare with the program's output.

## Key points

- Understand, plan, code, test: in that order.
- Small methods with one job are easier to test.
- Always test edge cases, not only the happy path.
