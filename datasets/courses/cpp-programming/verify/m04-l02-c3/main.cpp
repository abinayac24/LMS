#include <iostream>
#include <vector>

long long calls_naive = 0;

long long fib_naive(int n) {
    ++calls_naive;
    return n < 2 ? n : fib_naive(n - 1) + fib_naive(n - 2);
}

long long fib_memo(int n, std::vector<long long>& memo) {
    if (n < 2) return n;
    if (memo[n] != -1) return memo[n];
    return memo[n] = fib_memo(n - 1, memo) + fib_memo(n - 2, memo);
}

int main() {
    std::cout << "fib(25) naive = " << fib_naive(25) << " using " << calls_naive << " calls\n";
    std::vector<long long> memo(91, -1);
    std::cout << "fib(90) memo  = " << fib_memo(90, memo) << '\n';
}
