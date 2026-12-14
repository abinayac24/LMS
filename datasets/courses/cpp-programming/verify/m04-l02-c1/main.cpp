#include <iostream>

int counter() {
    static int calls = 0;     // initialised once, kept between calls
    return ++calls;
}

int main() {
    int x = 10;
    {
        int x = 20;           // shadows the outer x inside this block
        std::cout << "inner x = " << x << '\n';
    }
    std::cout << "outer x = " << x << '\n';
    std::cout << counter() << counter() << counter() << '\n';
}
