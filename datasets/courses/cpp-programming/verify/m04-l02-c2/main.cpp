#include <iostream>

long long factorial(int n) {
    if (n <= 1) return 1;                 // base case
    return n * factorial(n - 1);          // recursive step
}

long long power(long long base, int exp) {
    if (exp == 0) return 1;
    long long half = power(base, exp / 2);
    return exp % 2 == 0 ? half * half : half * half * base;
}

int digit_sum(int n) {
    return n < 10 ? n : n % 10 + digit_sum(n / 10);
}

int main() {
    std::cout << "10! = " << factorial(10) << '\n';
    std::cout << "2^30 = " << power(2, 30) << '\n';
    std::cout << "digit_sum(90417) = " << digit_sum(90417) << '\n';
}
