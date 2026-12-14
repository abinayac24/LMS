#include <iostream>

int digits_loop(int n) {
    int count = 1;
    while (n >= 10) {
        n /= 10;
        ++count;
    }
    return count;
}

int digits_rec(int n) { return n < 10 ? 1 : 1 + digits_rec(n / 10); }

bool is_palindrome(int n) {
    int original = n, reversed = 0;
    while (n > 0) {
        reversed = reversed * 10 + n % 10;
        n /= 10;
    }
    return original == reversed;
}

int main() {
    std::cout << digits_loop(90417) << ' ' << digits_rec(90417) << ' ' << digits_rec(7) << '\n';
    for (int n : {121, 1331, 123, 10}) {
        std::cout << n << (is_palindrome(n) ? " palindrome" : " not a palindrome") << '\n';
    }
}
