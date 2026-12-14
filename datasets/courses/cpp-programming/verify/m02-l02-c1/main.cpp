#include <iostream>

int main() {
    int a = 17;
    int b = 5;
    std::cout << "a + b = " << a + b << '\n';
    std::cout << "a - b = " << a - b << '\n';
    std::cout << "a * b = " << a * b << '\n';
    std::cout << "a / b = " << a / b << '\n';
    std::cout << "a % b = " << a % b << '\n';
    std::cout << "17.0 / 5 = " << 17.0 / 5 << '\n';
    std::cout << "-17 / 5 = " << -17 / 5 << ", -17 % 5 = " << -17 % 5 << '\n';

    int x = 5;
    int y = x++;            // y gets the old value
    std::cout << "after y = x++: x = " << x << ", y = " << y << '\n';
    int z = ++x;            // z gets the new value
    std::cout << "after z = ++x: x = " << x << ", z = " << z << '\n';

    x += 3;  std::cout << "x += 3 -> " << x << '\n';
    x *= 2;  std::cout << "x *= 2 -> " << x << '\n';
    x -= 4;  std::cout << "x -= 4 -> " << x << '\n';
    x /= 3;  std::cout << "x /= 3 -> " << x << '\n';
    x %= 3;  std::cout << "x %= 3 -> " << x << '\n';
}
